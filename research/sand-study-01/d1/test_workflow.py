"""Controller checks. These miniature inputs are not performance evidence."""
import copy
import json
import unittest
from pathlib import Path

from analyze import delta, summarize, PHASES, COSTS
from probe import baseline, HERE, EXPECTED, digest
from variants import variant
from workflow import validate, schedule

PLAN=json.loads((HERE/'plan.json').read_text())

class WorkflowTests(unittest.TestCase):
    def test_variants_do_not_stack(self):
        s=baseline()
        self.assertEqual(digest(s.encode()),EXPECTED)
        self.assertEqual(variant(s,{'method':'baseline'}),s)
        for case in PLAN['cases']:
            v=variant(s,case)
            self.assertEqual('uniform int activeTiles' in v,case['method']=='cull')
            self.assertEqual('const int samples=52;' in v,case['method']!='samples')
            self.assertEqual('const scale=Math.min(1.48,' in v,case['method']!='scale')
            self.assertIn('const w=2048,',v)
            self.assertIn('let seed=83704216;',v)

    def test_queue(self):
        plan=copy.deepcopy(PLAN)
        plan['cases']=[dict(name='lite',method='samples',value=12,target='focus_median')]
        queue=list(schedule(list(validate(plan)),2))
        self.assertEqual(queue,[(1,'baseline'),(1,'lite'),(2,'lite'),(2,'baseline')])
        self.assertIn('const int samples=12;',variant(baseline(),plan['cases'][0]))
        plan['cases']*=2
        with self.assertRaises(ValueError):
            validate(plan)

    def test_bad_inputs(self):
        for method,value in [('samples',0),('samples',53),('samples',1.5),('scale',2),('other',4)]:
            with self.assertRaises(ValueError):
                variant(baseline(),dict(method=method,value=value))
        with self.assertRaises(ValueError):
            variant('wrong',{'method':'cull'})
        with self.assertRaises(ValueError):
            delta(0,11)
        self.assertEqual(delta(100,120),-20)

    def test_no_false_promotion(self):
        plan={'cases':[{'name':'one','target':'initial'}],'rounds':3,'minimum_cpu_gain_pct':5}
        rows=[]
        for n in ('baseline','one'):
            for i in range(1,4):
                g=10 if n=='one' else 0
                rows.append({'round':i,'name':n,'images':{'initial':dict(changed_pixels=0,mae=0,rmse=0,max_error=0)},
                  'gain':{p:{k:g for k in COSTS} for p in PHASES},**{p:{k:100-g for k in COSTS} for p in PHASES}})
        self.assertEqual(summarize(rows,plan)['one']['signal'],'lower CPU')
        rows[-1]['images']['initial'].update(changed_pixels=1,mae=.0001,max_error=1)
        self.assertEqual(summarize(rows,plan)['one']['output'],'changed')
        rows[-1]['gain']['initial']['cpu_ms']=-1
        self.assertEqual(summarize(rows,plan)['one']['signal'],'inconclusive')
        with self.assertRaises(ValueError):
            summarize(rows[:-1],plan)

if __name__=='__main__':
    unittest.main()
