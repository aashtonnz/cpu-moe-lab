"""Run from repository or bundle root with PYTHONPATH=concepts."""
import hashlib
import json
import unittest
from pathlib import Path
from itertools import combinations

import density
import generate
import learn
import study
import variety
from reason import Graph, RULES, indices

ROOT = Path(__file__).parent
OLD = list(generate.generate((ROOT/'lock.sha256').read_bytes()))
NEW = list(variety.cases((ROOT/'followup.sha256').read_bytes()))


class Revision(unittest.TestCase):
    def test_manifests(self):
        for manifest in ('lock.sha256','followup.sha256'):
            for line in (ROOT/manifest).read_text().splitlines():
                digest, name = line.split()
                self.assertEqual(hashlib.sha256(Path(name).read_bytes()).hexdigest(), digest)

    def test_neutral(self):
        for r in OLD + NEW:
            g = variety.neutral(r['train'])
            self.assertEqual(g.nodes, tuple(map(str,range(15))))
            ys = set(r['train']['yes'])
            reply = variety.teacher({'rules':r['rules'],'kind':r['kind']},[g])
            for a in range(15):
                for b in range(15):
                    if a!=b:
                        self.assertEqual(reply(0,(a,b)), (a,b) in ys)

    def test_truth(self):
        for r in NEW:
            g = variety.neutral(r['test'])
            exc = set(r['test']['exceptions'])
            for p in r['test']['yes'][:3] + r['test']['exceptions']:
                base,*rest = [bool(g.paths(path,p)) for path in r['rules']]
                truth = {'negated':not base, 'either':base or any(rest)}.get(
                    r['kind'],base and not (bool(rest) and all(rest)))
                self.assertEqual(truth,p not in exc)

    def test_long_and_negated(self):
        g = variety.neutral(OLD[12]['train'])
        lib = learn.Space(g, True)
        for p in list(lib.yes)[::72]:
            for i in range(learn.BASE,learn.EXCEPT):
                kind, rule = learn.expression(i)
                self.assertEqual(bool(lib.yes[p] >> i & 1),
                                 bool(g.paths(rule,p)) != (kind=='negated'))

    def test_repair(self):
        case = OLD[26]
        g = variety.neutral(case['train'])
        trace, states = learn.fit(g,set(case['train']['yes']).__contains__,'repair')
        self.assertEqual([i for i,q in enumerate(trace,1) if q['grew']],[28])
        self.assertEqual(len(set(q['pair'] for q in trace)),len(trace))
        full = learn.Space(g,True)
        for k,(n,mask) in states.items():
            self.assertLessEqual(n,k)
            expected = full.learn((q['pair'],q['yes']) for q in trace[:n])
            if k<28:
                expected &= (1<<learn.BASE)-1
            self.assertEqual(mask,expected)
        self.assertEqual(states[32][1].bit_count(),1)

    def test_nested(self):
        row = NEW[41]
        g = variety.neutral(row['train'])
        reply = variety.teacher(row,[g])
        log = variety.prefix(g,reply)
        train = learn.Space(g,True)
        lib = variety.Candidates(train,log,True)
        root,q,r = (RULES.index(p) for p in row['rules'])
        q,r = sorted([q,r])
        offset, allowed = lib.blocks[root][q]
        self.assertTrue(allowed >> r & 1)
        for p in list(train.yes)[::13]:
            target = lib.votes(train.yes[p])
            self.assertEqual(bool(target >> (offset+r) & 1),reply(0,p))
        for _,p,y in log:
            self.assertEqual(lib.votes(train.yes[p]),lib.full if y else 0)

    def test_nested_pruning(self):
        row = NEW[39]
        g = variety.neutral(row['train'])
        train = learn.Space(g,True)
        log = variety.prefix(g,variety.teacher(row,[g]))
        lib = variety.Candidates(train,log,True)
        p = RULES.index(row['rules'][0])
        direct = [(train.yes[pair] & learn.ONES,y) for _,pair,y in log]
        for q,r in combinations([i for i in range(learn.N) if i!=p],2):
            actual = bool(lib.blocks[p].get(q,(0,0))[1] >> r & 1)
            pred = all((bool(x>>p & 1) and not (x>>q & x>>r & 1))==y for x,y in direct)
            self.assertEqual(actual,pred)

    def test_paired(self):
        for i in range(4):
            self.assertLess(density.graph(i,9).edges,density.graph(i,15).edges)
            self.assertEqual(density.graph(i,9 if i<2 else 15),variety.extra(i))

    def test_stored(self):
        root = Path('stage2-runs/revision')
        if not root.exists():
            self.skipTest('Optional raw run folder absent')
        for m,d,k in [(study,'run',48),(variety,'variety',60),(density,'density',60)]:
            rows = [json.loads(s) for s in (root/d/'results.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows),k)
            if m==density:
                scores = density.summary(rows)
            else:
                scores = m.summarize(rows)
            self.assertEqual(scores,json.loads((root/d/'scores.json').read_text()))


if __name__=='__main__':
    unittest.main()
