"""Bounded local jobs; queued snapshots and results keep their own revision."""
from concurrent.futures import ThreadPoolExecutor
from threading import RLock,BoundedSemaphore
from pathlib import Path
import json,time
from turnguard.schema import ROOT
from turnguard.model_b_service import ModelBService

class ModelUnavailable(Exception):pass
class QueueFull(Exception):pass

class Jobs:
    def __init__(self,db,factory=None,capacity=8):
        self.db=db;self.factory=factory or self._load;self.executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='turnguard')
        self.slots=BoundedSemaphore(capacity);self.lock=RLock();self.model=None;self.state='loading';self.error=None;self.closed=False
        self.executor.submit(self._initialize)

    def _load(self):
        manifest=json.loads((ROOT/'models/turnguard_b_manifest.json').read_text())
        model=ModelBService(expected_sha256=manifest['bundle']['sha256']);model.warmup();return model

    def _initialize(self):
        try:
            model=self.factory()
            with self.lock:self.model=model;self.state='ready';self.error=None
        except Exception:
            with self.lock:self.state='failed';self.error='Chưa thể khởi tạo AI. Kiểm tra gói mô hình rồi thử lại.'

    def retry(self):
        with self.lock:
            if self.state!='failed':return self.status()
            self.state='loading';self.error=None;self.executor.submit(self._initialize)
        return self.status()

    def status(self):
        with self.lock:
            return {'state':self.state,'error':self.error,'model':self.model.status() if self.model else None}

    def submit(self,cid,revision):
        with self.lock:
            if self.state!='ready':raise ModelUnavailable(self.error or 'AI đang khởi động. Bạn có thể tiếp tục nhập hội thoại.')
            if self.closed:raise ModelUnavailable('Dịch vụ đang đóng')
            if not self.slots.acquire(blocking=False):raise QueueFull('Đang có nhiều yêu cầu. Hãy thử lại sau ít giây.')
            try:
                job,created=self.db.enqueue(cid,revision)
                if created:self.executor.submit(self._work,job)
                else:self.slots.release()
                return job
            except BaseException:self.slots.release();raise

    def _work(self,job):
        try:
            if not self.db.start(job['id']):return
            c=job['snapshot'];messages=c['messages'];events=c['transaction_events'];samples=[]
            begin=time.perf_counter()
            for turn in range(1,len(messages)+1):
                samples.append({'history':[{k:m[k] for k in ('turn_id','speaker','text')} for m in messages[:turn]],'transaction_events':[{k:e[k] for k in ('available_at_turn','sender_account','source')} for e in events if e['available_at_turn']<=turn]})
            outputs=[]
            for start in range(0,len(samples),64):outputs.extend(self.model.predict_many(samples[start:start+64]))
            timeline=[{'turn':i,'label':r['label'],'probabilities':r['probabilities'],'evidence_turn_ids':sorted({e['turn_id'] for e in r['evidence']})} for i,r in enumerate(outputs,1)]
            final=outputs[-1]
            result={'current':final,'timeline':timeline,'first_alert_turn':next((t['turn'] for t in timeline if t['label']=='HIGH_RISK'),None),'elapsed_ms':(time.perf_counter()-begin)*1000,'model_version':final['model_version'],'model_sha256':final['model_sha256'],'threshold_version':f"{final['model_version']}:{final['threshold']}",'input_revision':job['input_revision']}
            self.db.finish(job['id'],result=result)
        except Exception:self.db.finish(job['id'],error='Phân tích chưa thành công. Nội dung đã được giữ lại; bạn có thể thử lại.')
        finally:self.slots.release()

    def predict_demo(self,samples):
        # Use the same bounded, serial executor as workspace inference.
        with self.lock:
            if self.state!='ready' or self.closed:raise ModelUnavailable('AI chưa sẵn sàng. Hãy thử lại sau.')
            if not self.slots.acquire(blocking=False):raise QueueFull('Đang có nhiều yêu cầu. Hãy thử lại sau ít giây.')
            try:future=self.executor.submit(self._demo_work,samples)
            except BaseException:self.slots.release();raise
        try:return future.result()
        finally:self.slots.release()

    def _demo_work(self,samples):
        outputs=[]
        for start in range(0,len(samples),64):
            outputs.extend(self.model.predict_many(samples[start:start+64]))
        return outputs

    def shutdown(self):
        with self.lock:self.closed=True
        self.executor.shutdown(wait=True,cancel_futures=False)
