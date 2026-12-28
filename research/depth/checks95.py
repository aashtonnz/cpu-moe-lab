"""Recount public measurements and independently check detector and oracle logic."""
from itertools import combinations
from pathlib import Path
import json
import sys
import unittest
from measure import load,summary,ROOT,select,bounds,generation,DEPTH
from allowance import budget,sensitivity


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full,cls.cut,cls.details=load(folder,tok)
        cls.metrics=summary(cls.full,cls.cut,cls.details)
        cls.steps=[x for r in cls.full.values() for x in r if x['j']]

    def test_stability(self):
        self.assertEqual(bounds([True,False,True,True]),(1,3))
        self.assertEqual(bounds([False,True,False,True]),(2,4))
        self.assertEqual(bounds([False,False,True]),(3,3))
        for s in self.steps:
            self.assertTrue(all(s['hits'][s['stable']-1:]))
            self.assertTrue(s['stable']==1 or not s['hits'][s['stable']-2])
            self.assertTrue(s['hits'][s['first']-1])
            self.assertFalse(any(s['hits'][:s['first']-1]))

    def test_control(self):
        self.assertEqual(self.metrics['max_callback_delta'],0.)
        self.assertLessEqual(self.metrics['max_head_delta'],1.e-4)
        self.assertEqual(sum(len(r)*36 for r in self.full.values()),self.metrics['projections'])
        for s in self.steps:
            self.assertEqual(s['t'],s['p'][-1]['t'])

    def test_policies(self):
        for p in self.metrics['policies']:
            wrong=set()
            checks=0
            errors=0
            for x in self.steps:
                chosen=next((k for k in p['checkpoints'] if x['p'][k-1]['gap']>=p['gap']),DEPTH)
                checks+=1+sum(k<chosen for k in p['checkpoints'])
                if x['p'][chosen-1]['t']!=x['t']:
                    wrong.add(x['i'])
                    errors+=1
            self.assertEqual((errors,len(self.full)-len(wrong),checks),(p['errors'],p['preserved'],p['checks']))

    def test_threshold(self):
        scores=[dict(gap=x) for x in [0,1,4,5]]
        self.assertEqual(select(scores,[1,3,4],4),(3,2))
        self.assertEqual(select(scores,[1,3,4],5),(4,3))
        self.assertEqual(select(scores,[1,3,4],6),(36,4))

    def test_prefixes(self):
        for r in self.details:
            i=r['i']
            a=[x['t'] for x in self.full[i]]
            b=[x['t'] for x in self.cut[i]]
            j=r['matched']
            self.assertEqual(a[:j],b[:j])
            if j<min(len(a),len(b)): self.assertNotEqual(a[j],b[j])
            self.assertEqual(r['identical'],a==b)

    def test_relaxation(self):
        v=[2,17,26,36,36,4,1]
        for n in range(len(v)+1):
            best=min(sum(1 if i in comb else x for i,x in enumerate(v))
                     for comb in combinations(range(len(v)),n))
            self.assertEqual(budget(v,n),best)
        r=sensitivity(self.full,self.cut,self.details)
        self.assertEqual(r,json.loads((ROOT/'allowance.json').read_text()))
        self.assertAlmostEqual(r[0]['uniform_tps'],self.metrics['groups']['all']['optimistic_rate'],delta=.001)

    def test_totals(self):
        x=self.metrics['groups']['all']
        self.assertEqual(len(self.steps),x['steps'])
        self.assertEqual(sum(s['first'] for s in x['layers']),x['steps'])
        self.assertEqual(sum(s['stable'] for s in x['layers']),x['steps'])
        self.assertEqual(x['layers'][-1]['agree'],x['steps'])
        self.assertEqual(self.metrics,json.loads((ROOT/'results.json').read_text()))


if __name__=='__main__':
    folder,tok=map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
