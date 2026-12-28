"""Exact small-world comparison, replay and regression checks."""
import hashlib
from itertools import permutations
import json
import os
from pathlib import Path
import random
import unittest

import audit
import logic
from logic import Family, infer, predict, paths, build
import recover
import resume
from reason import RULES, Table, indices

HERE = Path(__file__).parent
RAW = Path(os.getenv('REPAIR_RUNS','stage2-runs/repair'))


def load(kind):
    return json.loads((HERE/(kind+'-scores.json')).read_text())


def read(p):
    return list(map(json.loads,p.read_text().splitlines()))


def truth(r,b,x):
    return bool(x&r) and bool(b&~x)


class Repair(unittest.TestCase):
    @unittest.skipUnless((RAW/'audit/results.jsonl').exists(),'Requires audit output')
    def test_audits(self):
        rows = read(RAW/'audit/results.jsonl')
        self.assertEqual(audit.summary(rows),load('audit'))
        cases = read(RAW/'run/subjects.jsonl')
        for c,r in zip(cases,rows,strict=True):
            self.assertEqual(c['name'],r['name'])
            reply = recover.teacher(c['roots'],c['vetoes'])
            for trace in r['methods'].values():
                self.assertLessEqual(len(trace),16)
                for i,q in enumerate(trace):
                    g = build(int(q['request'],16))
                    self.assertEqual(paths(g,(0,1)),int(q['actual'],16))
                    y = None if i in r['declines'] else reply(g,(0,1))
                    self.assertEqual(q['answer'],y)
                    if y is not None and y!=q['guess']:
                        self.assertEqual(i+1,len(trace))

    def test_manifest(self):
        for name in ('lock','resume'):
            for line in (HERE/(name+'.sha256')).read_text().splitlines():
                h,p = line.split()
                self.assertEqual(hashlib.sha256(Path(p).read_bytes()).hexdigest(),h)

    def test_logical_bounds(self):
        # Exhaust all possible sets of restrictions on three possible blockers.
        for history in range(256):
            f = Family(8,7,(7,))
            valid = list(range(1,8))
            for bits in range(8):
                if history >> bits & 1:
                    valid = [v for v in valid if v & ~bits]
                    f = f.update(8|bits,True) if f else None
            self.assertEqual(bool(f),bool(valid))
            if not valid:
                continue
            for x in range(16):
                values = {truth(8,b,x) for b in valid}
                self.assertEqual(f.vote(x),'?' if len(values)==2 else 'Y' if True in values else 'N')
                for y in (True,False):
                    allowed = [b for b in valid if truth(8,b,x)==y]
                    updated = f.update(x,y)
                    self.assertEqual(bool(allowed),bool(updated))
                    if updated:
                        self.assertEqual([b for b in range(1,8) if not b & ~updated.possible
                                          and all(b&c for c in updated.needs)],allowed)

    def test_brute_force(self):
        # All nonempty blocker subsets, one or two alternatives, five features.
        rules = [(r,b) for r in range(1,32) if r.bit_count()<=2
                 for b in range(1,32) if not r&b]
        rng = random.Random(725)
        for _ in range(120):
            r,b = rng.choice(rules)
            data = [(x,truth(r,b,x)) for x in rng.sample(range(32),12)]
            feasible = [(u,v) for u,v in rules if all(truth(u,v,x)==y for x,y in data)]
            families = []
            for u in sorted({u for u,v in rules}):
                f = Family(u,31^u,(31^u,))
                for x,y in data:
                    if f:
                        f = f.update(x,y)
                if f:
                    families.append(f)
            self.assertEqual(bool(logic.unique(families)),len(feasible)==1)
            for x in range(32):
                votes = {truth(u,v,x) for u,v in feasible}
                self.assertEqual(predict(families,x),'?' if len(votes)==2 else 'Y' if True in votes else 'N')

    def test_feature_graph(self):
        rng = random.Random(723)
        for n in (0,1,3,20,110,250,258):
            mask = sum(1<<i for i in rng.sample(range(258),n))
            g = build(mask)
            actual = paths(g,(0,1))
            self.assertEqual(actual&mask,mask)
            self.assertEqual(actual,Table(g).yes[0,1])
            self.assertEqual(actual,sum(1<<i for i,p in enumerate(RULES) if g.paths(p,(0,1))))

    def test_alternative_and_missing(self):
        fs = infer([(1,True),(2,True),(4,None),(5,False),(3,None)])
        self.assertEqual(logic.unique(fs),[[0,1],[2]])
        self.assertEqual([predict(fs,i) for i in range(8)],list('NYYYNNNN'))
        self.assertEqual(predict(infer([(1,True),(1,False)]),1),'B')

    def test_no_disagreement(self):
        bit = 1<<RULES.index((1,-1,1))
        family = Family(1,bit|2,(bit|2,))
        # A fully specified artificial example of an exhausted batch.
        from unittest.mock import patch
        with patch.object(logic,'proposals',return_value=[0]*48),patch.object(resume,'proposals',return_value=[0]*48):
            self.assertIsNone(logic.choose([family],set(),0,'pool'))
            log,states = resume.learn([family],lambda g,p:False,'pool',{1,2,3})
            self.assertEqual(len(log),48)
            self.assertTrue(all(q['audit'] for q in log))
            self.assertEqual(states['32'][0],32)
            self.assertEqual(sum(q['answer'] is None for q in log),3)

    def test_regenerate(self):
        data = list(recover.subjects((HERE/'lock.sha256').read_bytes()))
        self.assertEqual(len(data),72)
        if RAW.exists():
            self.assertEqual(json.loads(json.dumps(data)),read(RAW/'run/subjects.jsonl'))
        for case in data:
            reply = recover.teacher(case['roots'],case['vetoes'])
            for part in ('train','test'):
                g = recover.neutral(case[part])
                labels = set(case[part]['yes'])
                self.assertEqual(labels,{(a,b) for a,b in permutations(range(len(g.nodes)),2)
                                         if reply(g,(a,b))})

    @unittest.skipUnless(RAW.exists(),'Requires archive or raw results')
    def test_archived(self):
        for folder in ['run','corrected']:
            records = read(RAW/folder/'results.jsonl')
            self.assertEqual(len(records),72)
            result = recover.summarize(records)
            self.assertEqual(result,json.loads((RAW/folder/'scores.json').read_text()))
            snapshot = load(folder)
            for key,v in result.items():
                self.assertEqual(v['reference'],snapshot[key]['reference'])
                for method,stats in snapshot[key]['methods'].items():
                    self.assertEqual(v['methods'][method]['32'],stats)
            for r in records:
                for m,t in r['methods'].items():
                    for i,q in enumerate(t['trace']):
                        if q['answer'] is None:
                            self.assertEqual(q['before'],q['after'])
                    for k,p in t['points'].items():
                        self.assertEqual(sum(p[f] for f in ['tp','tn','fp','fn','unknown','blocked']),240)
                        if folder=='corrected' and p['families'] and not p['unique']:
                            self.assertEqual(p['attempts'],int(k))


if __name__=='__main__':
    unittest.main()
