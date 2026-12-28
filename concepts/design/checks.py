"""Offline checks for the design study. Run from the repo or bundle root."""
import hashlib
import os
import json
from pathlib import Path
import unittest
from tempfile import TemporaryDirectory
import shutil

import challenge
import design
import diagnose
import study69
from learn import LONG, RULES, Space

HERE = Path(__file__).parent
RAW = Path(os.environ.get('DESIGN_RUNS', 'stage2-runs/design'))


def read(p):
    return list(map(json.loads,p.read_text().splitlines()))


def load(name):
    return json.loads((HERE/(name+'-scores.json')).read_text())


class Checks(unittest.TestCase):
    def test_hashes(self):
        for name in ('lock','challenge'):
            for line in (HERE/(name+'.sha256')).read_text().splitlines():
                sig,filename = line.split()
                self.assertEqual(hashlib.sha256(Path(filename).read_bytes()).hexdigest(),sig)

    def test_compact_words(self):
        for code in (0,1,1783218,2389232307,(1<<36)-1):
            g = design.small(code)
            expected = sum(1<<i for i,path in enumerate(RULES+LONG) if g.paths(path,(0,1)))
            self.assertEqual(design.paths(code),expected)

    def test_compact_votes(self):
        case = next(study69.subjects((HERE/'lock.sha256').read_bytes()))
        g = study69.neutral(case['train'])
        answer = study69.oracle(case['kind'],case['rules'])
        _,space,_ = study69.prepare(Space(g,True),[],answer)
        for code in (103413347,38723478,(1<<36)-1):
            standard = space.votes(Space(design.small(code),True).yes[0,1])
            for mask in (space.full,space.full & (space.full >> 1)):
                self.assertEqual(design.Active(space,mask).votes(code),standard & mask)

    def test_decline(self):
        case = next(study69.subjects((HERE/'lock.sha256').read_bytes()))
        g = study69.neutral(case['train'])
        log,space,bank = study69.prepare(Space(g,True),[],study69.oracle(case['kind'],case['rules']))
        trace,points = design.run(space,bank,len(log),lambda *args:None,'design')
        self.assertEqual(len({(q['source'],q['pair'],q['code']) for q in trace}),len(trace))
        self.assertTrue(all(mask==space.full for n,mask in points.values()))
        self.assertEqual(points['64'][0],64)

    def test_edit(self):
        case = next(study69.subjects((HERE/'lock.sha256').read_bytes()))
        story = study69.neutral(case['train'])
        _,space,_ = study69.prepare(Space(story,True),[],study69.oracle(case['kind'],case['rules']))
        best,votes,rank,trail,tried = design.propose(space,space.full,set(),1,'design')
        self.assertLessEqual(tried,88)
        for (x,m),(y,n) in zip(trail,trail[1:]):
            self.assertLessEqual((x^y).bit_count(),1)
            self.assertLessEqual(m,n)
        self.assertEqual(rank,min(votes.bit_count(),space.full.bit_count()-votes.bit_count()))
        self.assertEqual(trail[-1][0],best)

    def test_witness(self):
        for rule in [('unless',(1,),(-2,)),('double',(2,-1),(1,2,3),(-3,-1,-1))]:
            small = challenge.construct(rule)
            big = challenge.construct(rule,7000)
            self.assertTrue(small.edges<=big.edges)
            for g in (small,big):
                for path in rule[1:]:
                    self.assertTrue(g.paths(path,(0,1)))
                self.assertFalse(study69.oracle(rule[0],rule[1:])(g,(0,1)))

    def test_regenerate(self):
        for sub,mod,name in [('run',study69,'lock'),('challenge',challenge,'challenge')]:
            cases = list(mod.subjects((HERE/(name+'.sha256')).read_bytes()))
            self.assertEqual(len(cases),72)
            if RAW.exists():
                self.assertEqual(json.loads(json.dumps(cases)),read(RAW/sub/'subjects.jsonl'))
            for case in cases:
                test = study69.neutral(case['test'])
                answer = study69.oracle(case['kind'],case['rules'])
                pos = {(a,b) for a in range(16) for b in range(16) if a!=b and answer(test,(a,b))}
                self.assertEqual(pos,set(case['test']['yes']))

    @unittest.skipUnless(RAW.exists(),'Requires archived or regenerated raw results')
    def test_questions(self):
        rows = read(RAW/'run/results.jsonl')
        for r in rows:
            for method,rec in r['methods'].items():
                for i,q in enumerate(rec['trace'],1):
                    self.assertEqual(q['answer'] is None,method.startswith('declines') and i%4==0)
                    if q['answer'] is None:
                        self.assertEqual(q['before'],q['left'])
                    else:
                        self.assertEqual(q['left'],q['yes_votes'] if q['answer'] else q['before']-q['yes_votes'])
        result = study69.summarize(rows)
        self.assertEqual(result,json.loads((RAW/'run/scores.json').read_text()))
        self.assertEqual({k:{m:v['40'] for m,v in sub.items()} for k,sub in result.items()},load('run'))

    @unittest.skipUnless(RAW.exists(),'Requires archived or regenerated raw results')
    def test_reporting(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            shutil.copytree(RAW/'challenge',folder/'challenge')
            diagnose.run(folder)
            for filename,kind in [('reconciled','challenge'),('scores','diagnosis')]:
                self.assertEqual(json.loads((folder/'diagnosis'/(filename+'.json')).read_text()),load(kind))
            self.assertEqual(load('challenge')['beyond']['decline_count'],12)
            self.assertEqual(load('challenge')['covered']['decline_count'],6)
            for row in read(folder/'diagnosis/results.jsonl'):
                if row['methods']['declines']['require_reply']['unknown']:
                    self.assertEqual(row['methods']['declines']['require_reply']['positive_correct'],0)


if __name__=='__main__':
    unittest.main()
