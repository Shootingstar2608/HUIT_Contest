"""SQLite persistence, optimistic revisions and atomic stale-result handling."""
from contextlib import contextmanager
from datetime import datetime,timezone
import json,sqlite3,uuid
from pathlib import Path


def now():return datetime.now(timezone.utc).isoformat()
def uid():return uuid.uuid4().hex

class Missing(Exception):pass
class Conflict(Exception):pass

class Database:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute('PRAGMA journal_mode=WAL')
            version=db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0,1):raise RuntimeError('Phiên bản database chưa được hỗ trợ')
            db.executescript('''
              CREATE TABLE IF NOT EXISTS conversations(id TEXT PRIMARY KEY,title TEXT NOT NULL,revision INTEGER NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,position INTEGER NOT NULL,speaker TEXT NOT NULL CHECK(speaker IN ('user','other')),text TEXT NOT NULL,UNIQUE(conversation_id,position));
              CREATE TABLE IF NOT EXISTS facts(id TEXT PRIMARY KEY,conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,available_at_turn INTEGER NOT NULL,sender_account TEXT NOT NULL,source TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS analyses(id TEXT PRIMARY KEY,conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,input_revision INTEGER NOT NULL,status TEXT NOT NULL,snapshot TEXT NOT NULL,result TEXT,error TEXT,created_at TEXT NOT NULL,finished_at TEXT);
              CREATE INDEX IF NOT EXISTS analysis_by_conversation ON analyses(conversation_id,created_at);
              PRAGMA user_version=1;
            ''')
            # An interrupted process cannot leave jobs looking active forever.
            db.execute("UPDATE analyses SET status='failed',error='Phiên xử lý bị gián đoạn. Bạn có thể phân tích lại.',finished_at=? WHERE status IN ('queued','running')",(now(),))

    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=10);db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA busy_timeout=10000')
        try:yield db;db.commit()
        except BaseException:db.rollback();raise
        finally:db.close()

    def _get(self,db,cid):
        row=db.execute('SELECT * FROM conversations WHERE id=?',(cid,)).fetchone()
        if row is None:raise Missing('Không tìm thấy hội thoại')
        result=dict(row)
        result['messages']=[dict(r) for r in db.execute('SELECT id,position AS turn_id,speaker,text FROM messages WHERE conversation_id=? ORDER BY position',(cid,))]
        result['transaction_events']=[dict(r) for r in db.execute('SELECT id,available_at_turn,sender_account,source FROM facts WHERE conversation_id=? ORDER BY available_at_turn,rowid',(cid,))]
        return result

    def get(self,cid):
        with self.connect() as db:
            result=self._get(db,cid)
            result['analyses']=[self._analysis(row) for row in db.execute('SELECT * FROM analyses WHERE conversation_id=? ORDER BY created_at DESC',(cid,))]
            return result

    def list(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT c.*,(SELECT count(*) FROM messages m WHERE m.conversation_id=c.id) AS message_count FROM conversations c ORDER BY updated_at DESC')]

    def _write_content(self,db,cid,payload):
        db.execute('DELETE FROM messages WHERE conversation_id=?',(cid,));db.execute('DELETE FROM facts WHERE conversation_id=?',(cid,))
        db.executemany('INSERT INTO messages VALUES(?,?,?,?,?)',[(uid(),cid,i,m.speaker,m.text) for i,m in enumerate(payload.messages,1)])
        db.executemany('INSERT INTO facts VALUES(?,?,?,?,?)',[(uid(),cid,f.available_at_turn,f.sender_account,f.source) for f in payload.transaction_events])

    def create(self,payload):
        cid=uid();stamp=now()
        with self.connect() as db:
            db.execute('INSERT INTO conversations VALUES(?,?,?,?,?)',(cid,payload.title,1,stamp,stamp));self._write_content(db,cid,payload)
        return self.get(cid)

    def update(self,cid,revision,transform):
        from .contracts import ConversationInput
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE');current=self._get(db,cid)
            if current['revision']!=revision:raise Conflict('Hội thoại đã thay đổi ở cửa sổ khác. Hãy tải lại trước khi lưu.')
            data=dict(title=current['title'],messages=[{k:m[k] for k in ('speaker','text')} for m in current['messages']],transaction_events=[{k:f[k] for k in ('available_at_turn','sender_account','source')} for f in current['transaction_events']])
            transform(data)
            payload=ConversationInput.model_validate(data)
            self._write_content(db,cid,payload)
            db.execute('UPDATE conversations SET title=?,revision=revision+1,updated_at=? WHERE id=?',(payload.title,now(),cid))
            db.execute("UPDATE analyses SET status='superseded',finished_at=COALESCE(finished_at,?) WHERE conversation_id=? AND status IN ('queued','running','succeeded')",(now(),cid))
        return self.get(cid)

    def delete(self,cid):
        with self.connect() as db:
            if not db.execute('DELETE FROM conversations WHERE id=?',(cid,)).rowcount:raise Missing('Không tìm thấy hội thoại')

    def _analysis(self,row):
        result=dict(row);result['snapshot']=json.loads(result['snapshot'])
        result['result']=json.loads(result['result']) if result['result'] else None
        return result

    def enqueue(self,cid,revision):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE');c=self._get(db,cid)
            if c['revision']!=revision:raise Conflict('Hội thoại đã thay đổi. Hãy phân tích phiên bản mới nhất.')
            if not c['messages']:raise ValueError('Thêm ít nhất một tin nhắn trước khi phân tích')
            prior=db.execute("SELECT * FROM analyses WHERE conversation_id=? AND input_revision=? AND status IN ('queued','running')",(cid,revision)).fetchone()
            if prior:return self._analysis(prior),False
            aid=uid();db.execute('INSERT INTO analyses VALUES(?,?,?,?,?,?,?,?,?)',(aid,cid,revision,'queued',json.dumps(c,ensure_ascii=False),None,None,now(),None))
            return self._analysis(db.execute('SELECT * FROM analyses WHERE id=?',(aid,)).fetchone()),True

    def analysis(self,aid):
        with self.connect() as db:
            row=db.execute('SELECT * FROM analyses WHERE id=?',(aid,)).fetchone()
            if not row:raise Missing('Không tìm thấy lần phân tích')
            return self._analysis(row)

    def start(self,aid):
        with self.connect() as db:
            return bool(db.execute("UPDATE analyses SET status='running' WHERE id=? AND status='queued' AND input_revision=(SELECT revision FROM conversations WHERE id=analyses.conversation_id)",(aid,)).rowcount)

    def finish(self,aid,result=None,error=None):
        with self.connect() as db:
            db.execute('''UPDATE analyses SET status=CASE WHEN input_revision != (SELECT revision FROM conversations WHERE id=analyses.conversation_id) OR status='superseded' THEN 'superseded' ELSE ? END,result=?,error=?,finished_at=? WHERE id=?''',('failed' if error else 'succeeded',json.dumps(result,ensure_ascii=False) if result is not None else None,error,now(),aid))


class InstanceLock:
    """One application process owns a database's queue/recovery lifecycle."""
    def __init__(self,path):self.path=Path(str(path)+'.lock');self.file=None
    def __enter__(self):
        self.path.parent.mkdir(parents=True,exist_ok=True);self.file=self.path.open('a+b')
        try:
            import os
            if os.name=='nt':
                import msvcrt
                self.file.seek(0);self.file.write(b'0');self.file.flush();self.file.seek(0);msvcrt.locking(self.file.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except (OSError,BlockingIOError) as e:
            self.file.close();raise RuntimeError('Database đang được một tiến trình web khác sử dụng. Dừng bản cũ hoặc chọn database khác.') from e
        return self
    def __exit__(self,*args):
        if self.file:self.file.close()
