"""Inspect only structural and reference-level errors after scoring."""
import sys,json
from pathlib import Path
w=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
pack=read(w/'pack.json')
for f in sorted((w/'runs').glob('N*.json')):
    x=read(f)
    summary=[]
    for l in x['logs']:
        prompt=json.loads(l['messages'][1]['content'])
        if '问题' in prompt:continue
        try:
            rows=json.loads(l['raw'])['rows']
            summary.append([len(prompt['文档']),len(rows),len(set(r[0] for r in rows))])
        except (KeyError,ValueError,TypeError):summary.append('invalid')
    print(f.stem,summary,x.get('error','ok'),x.get('answer',{}).get('refs'))
