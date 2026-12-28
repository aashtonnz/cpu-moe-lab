from pathlib import Path
from random import Random
from itertools import combinations
import hashlib
import unittest
import json

from logic import ALL, build, compact, paths
from questions import candidates, fit, routes, run, vote, closure
from probe import guard, learn, probe
from summary import summary
from verify import walks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class Questions(unittest.TestCase):
    def test_locked_inputs(self):
        for f in (HERE/'lock.sha256',HERE/'probe.sha256',HERE.parent/'growth/lock.sha256'):
            for line in f.read_text().splitlines():
                digest,name = line.split()
                self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest)

    def test_necessary_route(self):
        roots,pending,banned,_ = routes({3:True,2:False,6:False})
        self.assertEqual((roots,pending,banned),(1,[],2))

    def test_contradiction(self):
        self.assertEqual(fit({0:True,3:False})['kind'],'diagram')
        self.assertEqual(fit({1:True,2:True,3:False})['kind'],'diagram')

    def test_every_small_structured_rule(self):
        # Every nonempty route subset of four facts with every antichain
        # of nonempty obstacles over the remaining facts, including none.
        for roots in range(1,16):
            allowed = [x for x in range(1,16) if not x & roots]
            for i in range(len(allowed)+1):
                for groups in combinations(allowed,i):
                    if len(compact(groups))!=i:
                        continue
                    data = {x:bool(x & roots) and not any(x & g == g for g in groups) for x in range(16)}
                    model = fit(data)
                    self.assertEqual(model['roots'],roots)
                    self.assertEqual(set(model['blocks']),set(groups))
                    self.assertFalse(model['tentative'])
                    self.assertTrue(all(vote(model,x)=='NY'[y] for x,y in data.items()))

    def test_minimal_sets(self):
        rng = Random(18)
        for _ in range(50):
            needs = compact([rng.randint(1,1023) for _ in range(12)])
            for g in candidates(needs,rng):
                self.assertTrue(all(g & c for c in needs))
                for i in range(10):
                    if g>>i & 1:
                        self.assertFalse(all((g^(1<<i)) & c for c in needs))

    def test_actual_graph(self):
        rng = Random(5)
        self.assertNotEqual(closure(1),1)
        for _ in range(24):
            request = rng.getrandbits(258)
            g = build(request)
            self.assertEqual(walks(g.edges,0,1),paths(g,(0,1)))
            self.assertEqual(closure(request),paths(g,(0,1)))

    def test_intervention_strips_routes(self):
        data = {64:True,128:False}
        self.assertEqual(probe(data,False),ALL ^ 192)
        self.assertIsNone(probe(data,True))
        self.assertIsNone(probe({192:True},False))

    def test_guard_uses_training_only(self):
        data = {64:True,128:True,256:True}
        self.assertEqual(guard(data,fit(data))[0],'new')
        data.pop(64)
        self.assertEqual(guard(data,fit(data))[0],'fixed')

    def test_teacher_cost_and_refusal(self):
        for method in ('lottery','split','one','random','checked'):
            called = []
            def teacher(g,pair):
                called.append(g)
                return bool(paths(g,pair) & 64)
            declines = set(range(0,48,4))
            if method=='checked':
                log,_,_ = learn([(64,True)],teacher,declines)
                self.assertLessEqual(sum(q['purpose']=='probe' and q['answer'] is not None for q in log),1)
            else:
                log,_ = run([(64,True)],teacher,declines,method)
            self.assertEqual(len(called),36)
            self.assertEqual(len(log),48)
            self.assertEqual({i for i,q in enumerate(log) if q['answer'] is None},declines)

    @unittest.skipUnless((ROOT/'stage2-runs/questions/probe/scores.json').exists(),'Archive only')
    def test_saved_scores(self):
        data = json.loads((HERE/'scores.json').read_text())
        for name in ('run','probe'):
            self.assertEqual(data[name],summary(ROOT/'stage2-runs/questions'/name))


if __name__=='__main__':
    unittest.main()
