"""Post-freeze guard replay. No synthesis, API use or score changes."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from v3.evidence37 import adjudicate,decode
w=Path(sys.argv[1])
for f in sorted((w/'runs').glob('N*new.json')):
    item=json.loads(f.read_text())
    if not item.get('error'):continue
    for log in item['logs']:
        q=json.loads(log['messages'][1]['content'])
        if '问题' in q:continue
        docs=[dict(lines=d[2]) for d in q['文档']]
        try:
            values,gaps=adjudicate(decode(log['raw'])['rows'],docs)
            print(f.stem,'received',len(values)-len(gaps),'unconfirmed',len(gaps))
        except (KeyError,ValueError):print(f.stem,'invalid envelope')
