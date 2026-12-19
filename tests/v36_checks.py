"""Unit invariants only. Fixtures excluded from all reported research comparisons."""
import sys,unittest,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from v3.analysis36 import compare,periods,time_intent,check_profile,contract
from v3.export_skills import export

class Checks(unittest.TestCase):
    def test_order(self):
        data={'A':dict(searchable=100,topics={'t':1}),'B':dict(searchable=2,topics={'t':1})}
        self.assertEqual(compare(['A','B'],data)[0][1][-1],-49)
        self.assertEqual(compare(['B','A'],data)[0][1][-1],49)
    def test_missing(self):
        data={'A':dict(searchable=0,topics={}), 'B':dict(searchable=1,topics={'t':1})}
        self.assertFalse(compare(['A','B'],data)[0])
        data['A'].update(searchable=10,topics={'x':1})
        self.assertFalse(compare(['A','B'],data)[0])
    def test_denominator(self):
        series={'A':[dict(month=str(m),den=100 if m%2 else 10,n=1,full=True) for m in range(12)]}
        self.assertEqual(periods(['A'],series)[0][0][4],1.82)
        series['A'][0].update(den=0,n=None)
        self.assertIsNone(periods(['A'],series)[0][1][-1])
        series['A'][0]['full']=False
        self.assertFalse(periods(['A'],series)[0])
    def test_scope(self):
        self.assertNotIn('对比',time_intent('对比上下半年'))
        self.assertEqual(time_intent('对比两款产品'),'对比两款产品')
        r=dict(scope={'products':['A']},audit={'rows':[['A',2,2,2]]},profile={'A':{}},counts={'A':2})
        with self.assertRaises(ValueError):check_profile(r,{'A':(1,[])})
        with self.assertRaises(ValueError):check_profile(r,{'B':(1,[])})
    def test_skills(self):
        with self.assertRaises(KeyError):contract('../')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'pack'
            export(p)
            self.assertEqual(len(list(p.glob('*/SKILL.md'))),10)
            for k in p.glob('*/contract.json'):
                self.assertTrue(json.loads(k.read_text('utf8'))['version'])

if __name__=='__main__':unittest.main()
