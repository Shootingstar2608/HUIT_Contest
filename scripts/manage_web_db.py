"""Initialize schema or make a consistent SQLite backup (including WAL data)."""
from pathlib import Path
import argparse,sqlite3,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['init','backup']);p.add_argument('--database',type=Path,default=ROOT/'.runtime/turnguard.sqlite3');p.add_argument('--output',type=Path);a=p.parse_args()
    if a.action=='init':
        from web.backend.database import Database,InstanceLock
        with InstanceLock(a.database):Database(a.database)
        print('Schema initialized:',a.database)
    else:
        if not a.output:p.error('backup requires --output')
        if not a.database.exists():p.error('Database does not exist')
        if a.output.exists():p.error('Output exists; choose a new backup path')
        a.output.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(f'file:{a.database.resolve()}?mode=ro',uri=True) as src,sqlite3.connect(a.output) as dst:src.backup(dst)
        print('Consistent backup:',a.output)

if __name__=='__main__':main()
