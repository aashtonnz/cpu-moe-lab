import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import unittest

from logic import ALL
from scope import contrast, isolate, local, predict, strategy
from snapshot import snapshot
from study82 import deliveries

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class LocalTests(unittest.TestCase):
    def test_all_complete_small_rules(self):
        for a,b in product((0,4,8,16),repeat=2):
            data = {x:bool((x&1 and not x&a) or (x&2 and not x&b)) for x in range(32)}
            # The real solver knows 258 facts. Exclude blockers outside
            # the small truth table by including them in solo successes.
            data[(ALL & ~31)|1] = data[(ALL & ~31)|2] = True
            model = local(data,3)
            self.assertEqual(model['options'],[[a],[b]])
            self.assertEqual([predict(model,x) for x in data],['NY'[int(y)] for y in data.values()])

    def test_no_unwarranted_decisions(self):
        # Known successful singletons, and an explicit success with every
        # outside fact on each route, except two unresolved candidate facts.
        start = {1:True,2:True,(ALL ^ 14):True,(ALL ^ 13):True}
        query = [5,6,9,10,7,11,13,14]
        for a,b in product((0,4,8),repeat=2):
            def label(x):
                return bool((x&1 and not x&a) or (x&2 and not x&b))
            for subset in combinations(query,3):
                data = dict(start)
                data.update((x,label(x)) for x in subset)
                model = local(data,3)
                for x in range(16):
                    self.assertIn(predict(model,x),('?', 'NY'[int(label(x))]))

    def test_joint_consistency(self):
        # Each route must be blocked by one of three facts. To meet all three
        # overlapping successes below would require three routes.
        data = {1:True,2:True,29:False,30:False,15:True,23:True,27:True}
        self.assertIsNone(local(data,3))

    def test_reject_contradictory_solo(self):
        self.assertIsNone(local({1:True,2:False},3))
        self.assertIsNone(local({1:True,2:True,4:True},3))

    def test_undecided_and_bypass(self):
        m = dict(routes=[1,2],options=[[4,8],[16]])
        self.assertEqual(predict(m,5),'?')
        self.assertEqual(predict(m,7),'Y')
        self.assertEqual(predict(m,31),'N')

    def test_split_reduces_candidates(self):
        m = dict(routes=[64,128],options=[[256,512],[1024]])
        q,reason = isolate({64:True,128:True},m,2)
        self.assertEqual(reason,'isolate-blocker')
        self.assertIn(q,(320,576))

    def test_matched_comparison(self):
        data = {64:True,128:True,320:False,640:False}
        q = contrast(data,192,0)
        self.assertIn(q & ~192,(256,512))
        self.assertIn(q,(384,448,576,704))
        self.assertIsNone(contrast(data,192,4))

    def test_exact_exception_definitions(self):
        self.assertEqual(deliveries('open',7),[False,True])
        self.assertEqual(deliveries('three_local',63),[False,False,False])
        self.assertEqual(deliveries('local',7),[False,True])
        self.assertEqual(deliveries('compound',15),[False,True])
        self.assertEqual(deliveries('compound',63),[False,False])

    def test_refusal_cost(self):
        def denied(*args):
            self.fail('Teacher called on a refusal')
        rec,models = strategy([(64,True),(128,True)],denied,set(range(48)),True)
        self.assertEqual(len(rec['trace']),48)
        self.assertIsNone(rec['first'])
        self.assertTrue(all(m[0]!='local' for m in models.values()))

    def test_locked_files(self):
        for name in ('growth/lock','questions/lock','questions/probe','switch/lock','switch/branch','scope/lock','scope/early'):
            for row in (HERE.parent/(name+'.sha256')).read_text().splitlines():
                digest,filename = row.split()
                self.assertEqual(hashlib.sha256((ROOT/filename).read_bytes()).hexdigest(),digest,filename)

    @unittest.skipUnless((ROOT/'stage2-runs/scope/repeat/scores.json').exists(),'Bundled results required')
    def test_snapshot(self):
        self.assertEqual(json.loads((HERE/'scores.json').read_text()),snapshot(ROOT/'stage2-runs/scope'))


if __name__=='__main__':
    unittest.main()
