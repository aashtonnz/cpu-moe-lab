"""Offline regressions for budgets, saved results and calibration features."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from report import masks, timings, ORDER, diagnostics, scores
from run import B, N, SOURCES, SEEDS, MODES, features
from verify import choices


class Tests(unittest.TestCase):
    def test_hard_budget(self):
        for n in (8,64,256):
            for gain in (-1e5,0,1e5):
                actual=choices('budget',np.full(n,gain),.15,.1)
                self.assertTrue(actual[0])
                self.assertEqual(actual.sum(),n//2)
        for bad in ('10111','00001111','11111100','10102X00'):
            with self.assertRaises(ValueError):
                masks('budget',bad)

    def test_causal_selection(self):
        rng=np.random.default_rng(44821)
        gains=rng.normal(size=256)
        for mode in MODES:
            expected=choices(mode,gains,0.,.1)
            for cutoff in [1,2,32,127,220,255]:
                changed=gains.copy()
                changed[cutoff:]*=-1
                np.testing.assert_array_equal(choices(mode,changed,0.,.1)[:cutoff],expected[:cutoff])

    def test_excluded_neural_and_target_features(self):
        z=np.random.default_rng(7).normal(size=(N,33))
        raw=b'a1  '+bytes(N-4)
        x=features(z,raw)
        z[:,21:]=np.nan
        np.testing.assert_array_equal(features(z,raw),x)
        changed=features(z,raw[:B]+b'Z'*(N-B))
        np.testing.assert_array_equal(changed[0],x[0])
        np.testing.assert_array_equal(x[0,21:25],[1/B,2/B,1/B,0])

    def test_timing_keys_and_order(self):
        records=[dict(seed=s,doc=d,mode=MODES[(r+o)%6],round=r,position=j,ns_per_byte=1000)
                 for s in SEEDS for d in SOURCES for r in range(6) for j,o in enumerate(ORDER)]
        self.assertEqual(len(timings(records)),576)
        for rows in (records[:-1],records[:-1]+records[:1],records+[records[0]],
                     records[1:]+[dict(records[0],position=2)],records[1:]+[dict(records[0],ns_per_byte='nan')]):
            with self.assertRaises(ValueError):
                timings(rows)

    def test_sampling_metrics(self):
        d=diagnostics(bytes([0,9,10,13,127,255])+b' '*506)
        self.assertEqual(d['controls'],2/512)
        self.assertEqual(d['invalid_utf8'],1)
        self.assertEqual(d['spaces'],506/512)
        self.assertAlmostEqual(diagnostics(b'A'*512)['repeat'],508/509)
        with self.assertRaises(ValueError):
            diagnostics(b'abc')

    def test_changed_skipped_probability(self):
        with TemporaryDirectory() as folder:
            folder=Path(folder)
            for m in MODES:
                p=np.full(N,.5,np.float32)
                p.tofile(folder/f'17_demo_{m}.prob')
                sel=choices(m,np.zeros(N//B),.1,.1)
                np.savetxt(folder/f'17_demo_{m}.route',
                           np.column_stack((np.arange(N//B),sel,np.zeros(N//B))),delimiter=',')
            scores(folder,17,'demo')
            p[-1]=.25
            p.tofile(folder/'17_demo_early.prob')
            with self.assertRaises(AssertionError):
                scores(folder,17,'demo')


if __name__=='__main__':
    unittest.main()
