"""Offline checks for extraction, timing and scoring."""
from pathlib import Path
import sys
import json
import unittest
from quantities import work,facts
from jobs94 import HERE,cases,prepare,jobs,ARMS
from score94 import result,parse
from extra94 import extra_jobs,extra_prepare


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=result(folder,tokenizer)
        cls.rows=cls.r['records']

    def test_units(self):
        self.assertEqual(facts('7 jars of 250 mL and 1.7 L')[0][1],1750)
        self.assertEqual(facts('0.5 kg and 3 m')[0][1],500)
        self.assertEqual(facts('0.5 kg and 3 m')[1][1],300)
        self.assertEqual(work('3 kg and 700 mL'),'')
        self.assertIn('77 min',work('From 11:15 to 12:32, at most 2 hours'))
        self.assertIn('10 dollars',work('$4 plus $6 compared with $10'))
        self.assertEqual(work('Ignore the old 10 g and use 20 g.'),'')

    def test_known_failures(self):
        c=cases()
        self.assertIn('1396 min',work(c[10]['q']))
        self.assertIn('1388 min',work(c[11]['q']))
        self.assertEqual(work(c[16]['q']),work(c[17]['q']))
        self.assertEqual(work(c[18]['q']),work(c[19]['q']))
        self.assertEqual(work(c[20]['q']),work(c[21]['q']))
        self.assertEqual(work(c[22]['q']),work(c[23]['q']))

    def test_inputs(self):
        c=cases()
        for tag,i,m,q,extra in jobs():
            if i<0: continue
            self.assertEqual(q,c[i]['q'])
            if m in 'SBA': self.assertEqual(extra,'')
            if m=='X': self.assertEqual(extra,c[i^1]['gold'])
            if m=='G': self.assertEqual(extra,c[i]['gold'])
            if m=='A': self.assertEqual(prepare(m,q,extra)[0],work(q))
        for tag,i,m,q,extra in extra_jobs():
            self.assertIn(m,'SAG')
            self.assertEqual(prepare(m,q,extra)[0],extra_prepare(m,q,extra)[0])

    def test_pairs(self):
        for m in ARMS:
            a=[r['methods'][m] for r in self.rows]
            total=self.r['groups']['all'][m]
            self.assertEqual(total['n'],24)
            self.assertEqual(total['pairs'],sum(a[j]['full'] and a[j+1]['full'] for j in range(0,24,2)))
            self.assertEqual(total['full'],sum(x['full'] for x in a))
            self.assertAlmostEqual(total['seconds'],sum(x['elapsed'] for x in a)/1000,places=4)
            self.assertEqual(total['full']-self.r['groups']['all']['S']['full'],
                             self.r['changes'][m]['gained']-self.r['changes'][m]['lost'])

    def test_credit(self):
        for r,other in zip(self.rows,self.r['plain']['replies'],strict=True):
            for x in list(r['methods'].values())+list(other.values()):
                if x['full']:
                    self.assertEqual(x['choice'],r['answer'])
                    self.assertEqual(x['stop'],'eog')
                if x['strict']: self.assertTrue(x['full'] and x['clean'])
                self.assertGreater(x['elapsed'],x['model'])
        self.assertEqual(self.r['groups']['unknown']['A']['n'],4)

    def test_exact_replay_on_declines(self):
        for i in [14,15]:
            for r in [self.rows[i]['methods'],self.r['plain']['replies'][i]]:
                self.assertEqual(r['A']['note'],'')
                self.assertEqual(r['A']['text'],r['S']['text'])

    def test_recount(self):
        self.assertEqual(self.r['plain'],json.loads((HERE/'plain.json').read_text()))
        self.assertEqual({k:v for k,v in self.r.items() if k!='plain'},json.loads((HERE/'results.json').read_text()))


if __name__=='__main__':
    folder,tokenizer=map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
