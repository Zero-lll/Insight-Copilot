"""Build once, before retrieval runs. The test set is not used for tuning."""
import json,hashlib,datetime
from pathlib import Path
from backend.engine import excerpt
from sources21 import dbpath,read
import sqlite3
P=Path(__file__).parent
def digest(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def write(name,obj):
    with (P/name).open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
def main():
    db=read(dbpath('v2'));db.row_factory=sqlite3.Row
    products=[x[0] for x in db.execute('select distinct product from l1 order by 1')]
    tasks=[];seen=set()
    for i,line in enumerate((P/'refs.psv').read_text(encoding='utf8').splitlines()):
        cat,p,ids,q=line.split('|');p=products[int(p)]
        refs=[]
        for n in ids.split(','):
            r=db.execute("select * from l1 where product=? and number=? and disposition='eligible'",(p,int(n))).fetchone()
            ref=excerpt(r,r['title'],None,'retrieval')
            assert ref and ref['issue_id'] not in seen
            refs.append(ref);seen.add(ref['issue_id'])
        scope=dict(products=[p],sources=[r['repo']],version='v2',keyword='',topics=[],layer='L1',**{'from':'2022-08-18','to':'2026-12-17'})
        assert all(scope['from']<=ref['created_at'][:10]<=scope['to'] for ref in refs)
        tasks.append(dict(task=('D' if i<20 else 'H')+str(i%20+1).zfill(2),category=cat,scope=scope,query=q,refs=refs))
    assert len(tasks)==40
    write('development.json',tasks[:20]);write('independent.json',tasks[20:])
    write('freeze.json',dict(timestamp=datetime.datetime.now().astimezone().isoformat(),data=digest(dbpath('v2')),hashes={x:digest(P/x) for x in ('development.json','independent.json','refs.psv')},
          provenance='Codex 从六个产品 eligible 主帖标题中定向选例，人工风格问题由 AI 改写，产品和仓库固定。含明确错误、关键词、中文跨语、语义改述及假设诉求。非人工标注，生成者与实现者相同，题目可见但留出组运行前不可调优。仅核实已知出处，并非穷尽同类反馈。',
          protocol='每组同一 20 题，取产品、来源、版本、日期及合规范围内前五个不同主帖。Hit 为至少一条命中；Recall 与 Precision 分别为命中数除以本题出处数及固定分母五；MRR 为首命中排名倒数。未命中或异常各项计零，宏平均。P95 取第十九个有序耗时；预热模型后单进程交错四组，不共享查询结果；含范围过滤和引用回查，不含装载、验证及评分。耗时仅作本机参考。召回与精确率均仅对不完整参考集估计。开发组只允许依据真实失败进行一轮修改。优先 MRR，其次 Hit@5、Recall，再看延迟，超过每题平均三秒不得作为默认路径。冻结策略后独立集仅执行一次。R0 原始词项 FTS5，R1 本地向量，R2 RRF 融合，R3 融合后用文档匹配信号重排。无外部模型。'))
if __name__=='__main__':main()

