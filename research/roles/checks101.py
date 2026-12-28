import unittest
from score101 import *
from audit101 import recount
from shift101 import tally
from run101 import Reader
from synth101 import generate,ROLES,request
from fit101 import N,SEED


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=score(web,d)
        cls.ts=cls.data['inputs']
        cls.fit=json.loads((d/'fit.json').read_text())

    def test_recount(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))

    def test_manifests(self):
        for file in ('fit.sha256','lock.sha256','shift.sha256','transfer.sha256'):
            for line in (ROOT/file).read_text().splitlines():
                expected,name=line.split()
                self.assertEqual(sha(ROOT.parents[1]/name),expected)
        self.assertEqual(self.fit['sha'],sha(d/'adapter.safetensors'))

    def test_separation(self):
        corpus=[generate(N,SEED),generate(144,SEED+1)]
        self.assertEqual(self.fit['corpus'],hashlib.sha256(json.dumps(corpus).encode()).hexdigest())
        seen='\n'.join(t['source'] for block in corpus for t in block)
        for t in self.ts:
            self.assertNotIn(t['source'],seen)
            self.assertTrue(all((r in ROLES)==(t['group']=='familiar') for r in t['roles']))
            self.assertEqual((t['name'],t['roles']),parse(t['request']))
            for v in [t['name'],*t['key']]:
                if v:
                    self.assertIn(v,t['source'])
                    self.assertNotIn(v,seen)

    def test_followups(self):
        self.assertEqual(self.fit,json.loads((ROOT/'training.json').read_text()))
        self.assertEqual(recount(web,d),json.loads((ROOT/'audit.json').read_text()))
        shift=json.loads((ROOT/'shift.json').read_text())
        self.assertEqual(shift['trace'],sha(d/'shift.json'))
        self.assertEqual(shift['groups'],tally(json.loads((d/'shift.json').read_text())))

    def test_design(self):
        self.assertEqual(len(self.ts),32)
        for i in range(0,32,2):
            x,y=self.ts[i:i+2]
            self.assertEqual(x['request'],y['request'])
            self.assertNotEqual(x['source'],y['source'])
            self.assertEqual(x['key']==y['key'],x['kind']=='order')
            if x['kind']=='roles':
                self.assertEqual(x['key'],y['key'][::-1])
                self.assertEqual(sorted(x['key'],key=x['source'].index),sorted(y['key'],key=y['source'].index))
            if x['kind']=='withdrawal':
                self.assertIn(None,y['key'])
        self.assertEqual(sum(None in t['key'] for t in self.ts),4)

    def test_counts(self):
        for m in ARMS:
            s=self.data['groups'][m]['all']
            rows=[r for r in self.data['rows'] if r['m']==m]
            self.assertEqual(len(rows),32)
            self.assertEqual(s['passed'],sum(r['code']=='+' and r.get('stop')!='cap' for r in rows))
            self.assertEqual(s['pairs'],16-len({r['i']//2 for r in rows if not r['passed']}))
            self.assertAlmostEqual(s['seconds'],sum(r['ms'] for r in rows)/1000,places=5)
            if 'values' in rows[0]:
                self.assertEqual(s['fields']+s['false_unknown']+s['false_name']+s['wrong_value'],64)
                self.assertLessEqual(s['strict'],min(s['both'],s['passed']))
            if 'reverse' in rows[0]:
                self.assertEqual(s['stable'],sum(r['values']==r['reverse']==self.ts[r['i']]['key'] for r in rows))

    def test_reader_replay(self):
        if not encoder:
            self.skipTest('Pass the base model directory to rerun both networks')
        reader=Reader(encoder,d,web)
        for rev,file in enumerate(('trace.jsonl','reverse.jsonl')):
            for row in get(d,file):
                t=self.ts[row['i']]
                if row['m']=='q':
                    continue
                q=request(t['name'],t['roles'][::-1]) if rev else t['request']
                result=reader.run(row['m'],q,t['source'],given=t['key'] if row['m']=='given' else None)
                self.assertEqual(result['text'],row['text'])
                self.assertEqual([p['value'] for p in result['picks']],[p['value'] for p in row['picks']])


if __name__=='__main__':
    web,d=map(Path,sys.argv[1:3])
    encoder=Path(sys.argv[3]) if len(sys.argv)==4 else None
    unittest.main(argv=[sys.argv[0],'-v'])
