import hashlib
from itertools import combinations
import json
from pathlib import Path
import unittest

import audit84
import complete
import decide
from changes import changes
from explorer import snapshot
from grow import diagram, refine
from logic import ALL

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT/'stage2-runs/select'


class TestChoice(unittest.TestCase):
    def test_local_exclusion(self):
        # The bridge can lose here yet still be a route in clear weather.
        data = {1:True,2:True,5:False,7:True,10:False,11:True}
        roots,winners,proof = decide.winners(data)
        self.assertEqual(roots,3)
        self.assertEqual(winners[7],2)
        self.assertEqual(winners[11],1)
        self.assertEqual(decide.explain(data)['kind'],'separate')

    def test_certificate(self):
        for data in [{0:True},{1:False,2:False,3:True},{1:True,2:True,3:False}]:
            m = decide.explain(data)
            self.assertEqual(m['why'],'no-winner')
            self.assertTrue(audit84.verify_witness(data,m['proof']))

    def test_shared_conjunction(self):
        data = {1:True,2:True,5:True,9:True,13:False,14:False}
        m = decide.explain(data)
        self.assertEqual(m['kind'],'shared')
        self.assertEqual(m['parts'][0]['required'],12)
        for x in range(16):
            self.assertEqual(decide.predict(m,x),'Y' if x & 3 and x & 12!=12 else 'N')

    def test_two_closures(self):
        self.assertEqual(decide.explain({1:True,3:False,5:False})['kind'],'multiple')

    def test_partial_information(self):
        # Under a correct one-conjunction hypothesis and known roots,
        # any definite answer must hold on every compatible completion.
        for block in range(1,16):
            truth = {x*2+1:x & block!=block for x in range(16)}
            for examples in combinations(range(3,32,2),2):
                data = {1:True,**{x:truth[x] for x in examples}}
                m = decide.explain(data)
                self.assertEqual(m['kind'],'shared')
                for x,y in truth.items():
                    self.assertIn(decide.predict(m,x),('?', 'NY'[y]))

    def test_separate_compound(self):
        for left,right in [(4,8),(4,24),(12,48),(12,0)]:
            def outcome(x):
                return bool(x&1 and x&left!=left or x&2 and (not right or x&right!=right))
            data = {x:outcome(x) for x in range(64)}
            data[ALL^1] = outcome(ALL^1)
            m = decide.explain(data)
            self.assertEqual(m['kind'],'separate')
            for x in range(64):
                self.assertEqual(decide.predict(m,x),'NY'[outcome(x)])

    def test_complete_diagram(self):
        model = dict(kind='search',roots=1)
        def prefer(data):
            support,bins,_ = refine(data,0)
            return complete.prefer(model,diagram(bins,support))
        self.assertFalse(prefer({0:False,2:True}))
        self.assertFalse(prefer({0:False,1:True,2:True}))
        self.assertTrue(prefer({0:False,1:True,2:True,3:True}))
        self.assertFalse(prefer({0:False,1:True,2:True,3:True,13:False}))

    def test_hidden_hazard(self):
        # A complete diagram can still miss a condition.
        data = {0:False,1:True,2:True,3:True}
        support,bins,_ = refine(data,0)
        d = diagram(bins,support)
        self.assertTrue(complete.prefer(dict(kind='search',roots=3),d))
        self.assertEqual(audit84.read(dict(kind='diagram',model=d),[],14),'Y')
        data[14] = False
        support,bins,_ = refine(data,0)
        self.assertFalse(complete.prefer(dict(kind='search',roots=3),diagram(bins,support)))

    def test_required_ingredient(self):
        m = dict(kind='shared',roots=1,parts=[dict(required=2)])
        self.assertFalse(complete.prefer(m,dict(features=[0],root=3,nodes=[(0,0,1)])))

    def test_all_declined(self):
        def teacher(*a):
            self.fail('refused question reached teacher')
        rec,models,replay = decide.strategy([(1,True),(2,True)],teacher,set(range(48)))
        self.assertEqual(len(rec['trace']),48)
        self.assertTrue(all(q['answer'] is None for q in rec['trace']))
        self.assertEqual(models[0],models[48])

    def test_locks(self):
        for k in ('growth/lock','questions/lock','questions/probe','switch/lock','switch/branch',
                  'scope/lock','scope/early','select/lock','select/trial'):
            for line in (HERE.parent/(k+'.sha256')).read_text().splitlines():
                digest,name = line.split()
                self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)

    @unittest.skipUnless((RUN/'trial/scores.json').exists(),'Archive required')
    def test_exhibits(self):
        self.assertEqual(snapshot(RUN),json.loads((HERE/'scores.json').read_text()))
        c = changes(RUN)
        self.assertEqual(c['48'],{'selected':62,'withheld_to_right':83})
        self.assertEqual(c['24']['right_to_wrong']+c['24']['withheld_to_wrong'],90)


if __name__=='__main__':
    unittest.main()
