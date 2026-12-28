"""Independent integrity checks for the distributed package and time accounting."""
from pathlib import Path
import json
import sys
import unittest
from score98 import ROOT,ARMS,records,measure,tasks,stream,Tokenizer,ends,sha


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=measure(folder,path)
        cls.rows=cls.data['rows']
        cls.tok=Tokenizer.from_file(str(path))

    def test_reproduction(self):
        self.assertEqual(json.loads((ROOT/'results.json').read_text()),self.data)
        self.assertEqual(len(self.rows),42)
        self.assertEqual(len({(r['i'],r['method']) for r in self.rows}),42)

    def test_live_plans(self):
        pairs=list(records(folder))
        self.assertEqual(sum(r['plan'] is not None for r in pairs),12)
        for r in pairs:
            m,i=r['method'],r['i']
            if r['plan'] is not None:
                self.assertTrue(m.endswith('+live'))
                self.assertLess(r['plan']['end_ns'],r['response']['events'][0][2])
            elif m.endswith('+given'):
                self.assertNotEqual(tasks()[i]['given'],tasks()[i^1]['given'])
        self.assertTrue(all(r['plan']['ms']<r['first_ms'] for r in self.rows if r['plan']))

    def test_exact_bytes(self):
        for text in ['  ready\n','Café at 9–10 am.','A 📍 on the map','三只猫。']:
            bounds=list(ends(text,self.tok))
            self.assertEqual(bounds[-1],len(text.encode()))
            self.assertEqual(len(bounds),len(self.tok.encode(text).ids))
        for r in records(folder):
            o=r['response']
            x=stream(o,self.tok)
            self.assertGreater(x['first_ms'],0)
            self.assertEqual(x['first_count']+x['later'],x['visible'])
            self.assertAlmostEqual(x['raw']*(x['end_ms']-x['first_ms'])/1000,x['later'],places=5)

    def test_wait_and_stall(self):
        def generated(events,finish):
            return stream(dict(hex=b'  Hello again'.hex(),events=events,end_ns=finish,stop='eog'),self.tok)
        x=generated([[1,2,1000000],[2,7,5000000],[3,13,10000000]],15000000)
        self.assertEqual(x['first_ms'],5)
        self.assertEqual(x['later'],1)
        self.assertEqual(x['raw'],100)
        self.assertTrue(x['smooth'])
        self.assertFalse(generated([[1,7,5000000],[2,13,10000000]],270000000)['smooth'])
        self.assertFalse(generated([[1,13,5000000]],6000000)['smooth'])

    def test_credit(self):
        for r in self.rows:
            valid=(r['grade']=='ok' and r['stop']=='eog' and r['visible']>=128 and 100<=r['words']<=160)
            self.assertEqual(valid,r['full'])
            self.assertEqual(r['credit'],r['raw'] if valid and r['smooth'] else 0.)

    def test_totals(self):
        for m in ARMS:
            g=self.data['groups'][m]
            rows=[r for r in self.rows if r['method']==m]
            self.assertEqual(g['pairs'],3-len({r['i']//2 for r in rows if not r['full']}))
            self.assertEqual(g['accepted'],sum(r['full'] for r in rows))
            self.assertEqual(g['p10_credit'],round(sorted(r['credit'] for r in rows)[0],2))
            self.assertEqual(g['joint'],sum(r['credit']>=100 and r['first_ms']<=2000 for r in rows))
            total=sum(r['end_ms'] for r in rows)
            self.assertEqual(g['overall'],round(sum(r['visible'] for r in rows)*1000/total,2))
            self.assertEqual(g['plan_seconds']>0,m.endswith('+live'))


if __name__=='__main__':
    folder,path=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
