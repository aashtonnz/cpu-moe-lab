import hashlib
import json
from pathlib import Path
from random import Random
import unittest

from grow import BUDGETS, closure, diagram, grow, predict, refine
from logic import build, paths
from study75 import exact, measure, summarize
from transfer import summarize as combined_summary

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / 'stage2-runs/growth'


class Learner(unittest.TestCase):
    def test_all_three_switch_functions(self):
        for code in range(256):
            data = {x:bool(code>>x&1) for x in range(8)}
            mask,bins,_ = refine(data,0)
            model = diagram(bins,mask)
            self.assertEqual([predict(model,x) for x in data], ['NY'[y] for y in data.values()])
            self.assertEqual(mask,sum(b for b in (1,2,4) if any(data[x]!=data[x^b] for x in data)))

    def test_unknown_and_conflict(self):
        for data in ({},{0:False,3:True}):
            mask,bins,events = refine(data,0)
            self.assertFalse(events)
            self.assertEqual(predict(diagram(bins,mask),0),'?')
        mask,bins,events = refine({0:False,1:True,2:True},0)
        self.assertEqual(mask,3)
        self.assertEqual(predict(diagram(bins,mask),3),'?')

    def test_merge_repeated_subtrees(self):
        m,b,_ = refine({x:bool(x.bit_count()%2) for x in range(8)},0)
        model = diagram(b,m)
        self.assertEqual(len(model['nodes']),5)
        self.assertEqual(len(set(model['nodes'])),5)

    def test_measured_paths(self):
        rng = Random(73)
        for i in range(80):
            x = rng.getrandbits(258)
            if i%2:
                x &= ~63
            self.assertEqual(closure(x), paths(build(x),(0,1)))
        self.assertNotEqual(closure(1),1)

    def test_declines(self):
        def forbidden(*_):
            self.fail('Called teacher despite a decline')
        start,trace,models = grow([(1,None)],forbidden,set(range(192)))
        self.assertEqual(len(trace),192)
        self.assertFalse(start)
        self.assertTrue(all(m['root']==2 for m in models.values()))

    def test_penalize_withholding(self):
        result = measure('N?BY','NNYY',[False]*4,'NNYY',False)
        self.assertEqual(result['balanced'],.5)
        self.assertEqual(result['lost'],2)

    def test_exact_requires_unobserved_rows(self):
        m,b,_ = refine({0:False,1:True,2:True},0)
        self.assertFalse(exact(dict(variables=[0,1],bits=[0,1,1,0]),diagram(b,m)))

    def test_study_versions(self):
        for manifest in ['lock.sha256','transfer.sha256']:
            for line in (HERE/manifest).read_text().splitlines():
                digest, path = line.split()
                self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest,path)


@unittest.skipUnless((DATA/'transfer/scores.json').exists(),'Full data archive required')
class Records(unittest.TestCase):
    def test_snapshots(self):
        summary = json.loads((HERE/'scores.json').read_text())
        for folder in ('run','matched','transfer'):
            scores = json.loads((DATA/folder/'scores.json').read_text())
            if folder=='run':
                scores = {g:v['scores']['128'] for g,v in scores.items()}
            self.assertEqual(summary[folder], scores)
        self.assertEqual(summary['short'],json.loads((DATA/'short.json').read_text()))

    def test_witnesses_and_aggregates(self):
        for folder in ('run','transfer'):
            with (DATA/folder/'results.jsonl').open() as f:
                rows = list(map(json.loads,f))
            self.assertEqual(len(set(r['name'] for r in rows)),96)
            for r in rows:
                data = {x:y for x,y in r['evidence'] if y is not None}
                found = set()
                for n,q in enumerate([dict(events=r['start'],answer=None)]+r['trace']):
                    if q['answer'] is not None:
                        data[q['actual']] = q['answer']
                    for e in q['events']:
                        self.assertIs(data[e['no']],False)
                        self.assertIs(data[e['yes']],True)
                        self.assertEqual(int(e['no'],16)^int(e['yes'],16),1<<e['path'])
                        self.assertNotIn(e['path'],found)
                        found.add(e['path'])
                    if n in BUDGETS:
                        model = r['points'][str(n)]['grow']['model']
                        self.assertEqual(sorted(found),model['features'])
                        for x,y in data.items():
                            self.assertIn(predict(model,int(x,16)),('?', 'NY'[y]))
            totals = (summarize if folder=='run' else combined_summary)(rows)
            self.assertEqual(totals,json.loads((DATA/folder/'scores.json').read_text()))


if __name__=='__main__':
    unittest.main()
