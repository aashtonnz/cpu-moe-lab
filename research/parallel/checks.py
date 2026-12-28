"""Deterministic replay tests. No model execution or access to a network."""
from pathlib import Path
import json
import sys
import unittest
import numpy as np
from score import ROOT,load,report,cases,read
from limits92 import audit,fewest


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=load(folder,tokenizer)
        cls.vocab=set(np.fromfile(folder/'heads.bin','<i4',384))

    def test_recount(self):
        self.assertEqual(report(self.rows),json.loads((ROOT/'results.json').read_text()))

    def test_outcomes(self):
        for i in range(len(cases())):
            base=self.rows[i,'S']
            for m in 'RLAB':
                r=self.rows[i,m]
                self.assertEqual((r['ids'],r['stop']),(base['ids'],base['stop']))
                self.assertEqual(r['text'],base['text'])

    def test_first_error(self):
        for i in range(15):
            r=self.rows[i,'L']
            used=[]
            for b,offers,h,t in r['rounds']:
                for k,guess in enumerate(offers,1):
                    if b+k>=len(r['ids']) or r['ids'][b+k]!=guess:
                        self.assertEqual(k-1,h)
                        break
                    used.append(b+k)
                else:
                    self.assertEqual(h,len(offers))
            self.assertEqual(used,r['accepted'])

    def test_privileged_only(self):
        for i in range(15):
            for m in 'AB':
                for b,offers,h,t in self.rows[i,m]['rounds']:
                    self.assertEqual(offers,self.rows[i,'R']['ids'][b+1:b+1+len(offers)])
                    self.assertEqual(h,len(offers))
            self.assertFalse(any(e[1] for e in self.rows[i,'S']['rounds']))

    def test_training(self):
        r=read(folder/'hidden.bin')
        self.assertEqual(len(r),5895)
        self.assertTrue(np.isfinite(r['x']).all())
        self.assertEqual(len(self.vocab),384)
        self.assertTrue(self.vocab.issubset(set(r['t'])))
        self.assertEqual(int((r['q'][:-3]==r['q'][3:]).sum()),5751)

    def test_coverage(self):
        rows=audit(self.rows,self.vocab)
        self.assertEqual(rows,json.loads((ROOT/'coverage.json').read_text()))
        for a in rows.values():
            self.assertLessEqual(a['best_any'],a['best_vocab'])
            self.assertLessEqual(a['best_vocab'],a['learned'])
            self.assertLessEqual(a['learned'],a['serial'])
        self.assertEqual(fewest([0,1,2,3,4],False,{2,3,4}),1)
        self.assertEqual(fewest([0,1,2,3,4],False,{2,4}),2)
        self.assertEqual(fewest([0,1,2,3,4],True,set()),3)


if __name__=='__main__':
    folder,tokenizer=map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
