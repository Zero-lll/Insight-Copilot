"""Paired initial/final evidence diagnostic for V3.8; no extra model calls."""
from pathlib import Path
import sys,json
w=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text('utf8'))
ref=read(Path(__file__).with_name('reference.json'))
for i,(_,docs,_,_,pool) in read(w/'pack.json').items():
    raw=read(w/'runs'/(i+'v38.json'))
    if not raw.get('answer'):
        print(i,'no report')
        continue
    before=raw['base']['refs']
    after=raw['answer']['refs']
    def correct(rows):
        return sum(label=='S' and line in ref[i].get(str(doc),[]) for doc,line,label in rows)
    print(i,raw['state'],'extra',raw['supplement'],'before',correct(before),len(before),'after',correct(after),len(after),'missing',raw.get('unjudged',[]),'issues',raw['issues'])
