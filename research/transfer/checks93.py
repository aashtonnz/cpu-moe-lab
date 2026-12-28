"""Offline replay, data separation and accounting tests."""
import unittest
import sys
from pathlib import Path
import json
import numpy as np
from data93 import HERE,pairs
from launch import jobs
from fit import ridge,TYPES
from routing import frontier
from score93 import paths,grade,gradebook,summarize,LIVE,ALL


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=paths(folder,tok)
        cls.decisions=gradebook(HERE/'decisions.tsv',cls.rows)
        cls.records=grade(cls.rows,cls.decisions)
        cls.stats=summarize(cls.records)

    def test_split(self):
        test=pairs('test')
        self.assertEqual(len(test),24)
        self.assertEqual(len(set(q for q,*_ in test+pairs('train'))),72)
        for i in range(0,24,2):
            self.assertEqual(test[i][1],-test[i+1][1])
            self.assertEqual(test[i][2],test[i+1][2])
        for i,m,q in jobs():
            if i>=0: self.assertEqual(test[i][0],q)

    def test_projection(self):
        state=np.fromfile(folder/'states.bin',dtype=TYPES)
        y=np.array([t for _,t,_ in pairs('train')])
        weights=np.fromfile(folder/'readout.bin',dtype='<f8')
        np.testing.assert_allclose(np.r_[ridge(state['b'],y),ridge(state['s'],y)],weights,atol=1e-10,rtol=1e-8)

    def test_interventions(self):
        for i,r in enumerate(self.records):
            a=r['answers']
            self.assertEqual(a['X']['choice'],self.records[i^1]['answers']['L']['choice'])
            self.assertEqual(a['F']['choice'],a['B']['choice'])
            self.assertEqual(a['C']['choice'],r['truth'])
            for m in 'WSLXFC':
                self.assertEqual(a[m]['key'],self.rows[i,'Y' if a[m]['choice']==1 else 'N']['key'])
                if a[m]['full']: self.assertTrue(a['C']['full'])

    def test_timing(self):
        for row in self.records:
            for m,x in row['answers'].items():
                self.assertEqual('ms' in x,m in LIVE)
                if m in LIVE:
                    self.assertLess(x['prep'],x['ms'])
                    self.assertLessEqual(x['prep'],x['first'])
                    if m=='L': self.assertTrue(0<x['big_ms']<x['prep'])

    def test_invalid_replies(self):
        for row in self.records:
            for m,x in row['answers'].items():
                if x['stop']=='cap' or not x['right'] or not self.decisions[x['key']][0]:
                    self.assertFalse(x['full'])

    def test_hindsight(self):
        report=json.loads((HERE/'routing.json').read_text())
        for arms,options in report.items():
            self.assertEqual(frontier(self.records,arms),options)
            for target,plan in options.items():
                calls=[r['answers'][m] for r,m in zip(self.records,plan['choices'],strict=True)]
                self.assertEqual(sum(c['full'] for c in calls),int(target))
                self.assertEqual(round(sum(c['ms'] for c in calls)/1000,4),plan['seconds'])
            maximum=sum(any(r['answers'][m]['full'] for m in arms) for r in self.records)
            self.assertEqual(max(map(int,options)),maximum)

    def test_recount(self):
        for m in ALL:
            for metric in ['pairs','full','right','lost_reason','cap']:
                self.assertEqual(self.stats['groups']['all'][m][metric],
                                 sum(self.stats['groups'][g][m][metric] for g in ['facts','reason','prose']))
        self.assertEqual(self.stats,json.loads((HERE/'results.json').read_text()))


if __name__=='__main__':
    folder,tok=map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
