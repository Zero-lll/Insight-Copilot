"""Serialise public task reservations across workers. Amounts in micro-CNY."""
import os, time, datetime, contextlib, json, uuid, math

RESERVE=130000
DAY=2000000
TOTAL=10000000
class Closed(Exception): pass

@contextlib.contextmanager
def transaction():
    import pymysql
    db=pymysql.connect(host=os.environ['IC_DB_HOST'],port=int(os.getenv('IC_DB_PORT','3306')),
        user=os.environ['IC_DB_USER'],password=os.environ['IC_DB_PASSWORD'],database=os.environ['IC_DB_NAME'],
        connect_timeout=4,read_timeout=5,write_timeout=5,autocommit=False)
    try:
        with db.cursor() as cur:
            cur.execute('SELECT ledger FROM ic_quota WHERE id=1 FOR UPDATE')
            state=json.loads(cur.fetchone()[0])
            yield state
            cur.execute('UPDATE ic_quota SET ledger=%s WHERE id=1',(json.dumps(state),))
        db.commit()
    finally:db.close()

def book(client,network,now=None):
    now=now or time.time()
    day=datetime.datetime.fromtimestamp(now,datetime.timezone(datetime.timedelta(hours=8))).date().isoformat()
    with transaction() as s:
        if s['date']>day:raise Closed()
        if s['date']!=day:s.update(date=day,spent=0,hits={})
        s['busy']={k:v for k,v in s['busy'].items() if v>now}
        if len(s['busy'])>=2 or s['total']+RESERVE>TOTAL or s['spent']+RESERVE>DAY:raise Closed()
        for key in (client,network):
            count,last=s['hits'].get(key,[0,0])
            if count>=5 or now-last<15:raise Closed()
            s['hits'][key]=[count+1,now]
        k=uuid.uuid4().hex
        s['busy'][k]=now+180
        s['total']+=RESERVE
        s['spent']+=RESERVE
        return k,day

def settle(ticket,amount):
    k,day=ticket
    refund=RESERVE-max(1,math.ceil(amount*1000000))
    with transaction() as s:
        if k not in s['busy']:return
        del s['busy'][k]
        s['total']-=refund
        if s['date']==day:s['spent']-=refund
