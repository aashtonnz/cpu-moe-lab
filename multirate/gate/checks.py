"""Offline tests. Seeded probes use artificial symbols, apart from the corpus runs."""
import unittest
import tempfile
from pathlib import Path
import numpy as np
from report import timing
from run import MODES, SEEDS, TEST, fit
from recall import trials


class Checks(unittest.TestCase):
    def test_known_shortcut(self):
        for sample in trials():
            self.assertEqual(sample[sample.index(b'=')+1],sample[-1])

    def test_competing_keys(self):
        rows=list(trials(True))
        self.assertEqual(len(rows),256)
        for start in range(0,len(rows),4):
            group=rows[start:start+4]
            self.assertEqual(len({x[:313] for x in group}),1)
            self.assertEqual(len({x[313] for x in group}),4)
            self.assertEqual(len({x[314:320] for x in group}),1)
            self.assertEqual(len({x[320] for x in group}),4)
            for x in group:
                self.assertEqual(len(x),321)
                self.assertEqual(x[:313].count(b'='),4)
                self.assertIn(x[313:],x[:57])

    def test_memory_gate_excludes_neural_columns(self):
        data=np.random.default_rng(2).uniform(.01,.8,(60,33))
        data[:,0]=1
        a=fit(data,'memory')
        data[:,21:25]=np.nan
        data[:,32]=np.nan
        np.testing.assert_array_equal(a,fit(data,'memory'))
        self.assertFalse(np.any(a[:,21:]) or np.any(a[-1]))

    def test_altered_filler(self):
        import report
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'competing.sample'
            raw=bytearray(b''.join(trials(True)))
            p.write_bytes(raw)
            report.check_sample(p, True)
            raw[0]^=1
            p.write_bytes(raw)
            with self.assertRaises(ValueError):
                report.check_sample(p, True)

    def test_schedule(self):
        rows=[dict(seed=s,doc=d,round=r,position=j,mode=MODES[(r+i)%6],ns_per_byte=1.)
              for d in TEST for s in SEEDS for r in range(6)
              for j,i in enumerate((0,1,5,2,4,3))]
        self.assertEqual(len(timing(rows)),432)
        for invalid in (rows[:-1],rows[1:]+[rows[1]],rows[1:]+[dict(rows[0],position=1)],
                        rows[1:]+[dict(rows[0],ns_per_byte=float('nan'))]):
            with self.assertRaises(ValueError):
                timing(invalid)


if __name__=='__main__':
    unittest.main()
