"""Local operator opt-in. Never packaged for public deployment."""
import os,sqlite3,time,datetime,uuid
from contextlib import closing
from pathlib import Path
from .deepseek42 import Meter

class LocalPlanner:
    def __init__(self,path,ledger=None):
        self.path=path
        Meter(path) # validate config without contacting the provider
        self.ledger=ledger or Path(os.getenv('LOCALAPPDATA',Path.home()))/'InsightCopilot'/'local43.sqlite'
        self.ledger.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.ledger)) as db:
            db.execute('create table if not exists requests(id text primary key,day text,booked real,tokens_in int,tokens_out int,ms int,status text)')
    def session(self):
        meter=Meter(self.path)
        def chat(messages,usage,tools):
            # Reserve 0.05 CNY per attempted call, including failed or interrupted calls.
            # Meter also bounds payload size, output tokens and requests per task.
            today=datetime.date.today().isoformat()
            key=uuid.uuid4().hex
            with closing(sqlite3.connect(self.ledger)) as db,db:
                db.execute('begin immediate')
                total,daily=db.execute('select count(*),sum(day=?) from requests',(today,)).fetchone()
                if total>=60 or (daily or 0)>=40:raise RuntimeError('local limit')
                db.execute('insert into requests(id,day,booked,status) values (?,?,?,?)',(key,today,.05,'reserved'))
            before=usage[:];start=time.monotonic();state='error'
            try:
                result=meter(messages,usage,tools)
                state='returned'
                return result
            finally:
                with closing(sqlite3.connect(self.ledger)) as db,db:
                    db.execute('update requests set tokens_in=?,tokens_out=?,ms=?,status=? where id=?',
                        (usage[0]-before[0],usage[1]-before[1],round(1000*(time.monotonic()-start)),state,key))
        return chat
