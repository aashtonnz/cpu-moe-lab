"""Test representation and replay the second experiment from raw scores."""
from pathlib import Path
import sys
import json
import unittest

import numpy as np
from samples import CLOCK
from clock_score import methods,direct
from score import grade,validate,summarize
from schedule import Reader,predict

HERE=Path(__file__).resolve().parent
RUN=Path(sys.argv.pop(1)) if len(sys.argv)>1 else Path('stage2-runs/meetings')


class Clock(unittest.TestCase):
    def test_pairing(self):
        for seed in [42,43,44]:
            a,b=[json.loads((RUN/(kind+str(seed))/'model.json').read_text()) for kind in ('plain','typed')]
            for k in ['training_seed','seed','epochs','examples','parameters','warm']:
                self.assertEqual(a[k],b[k],k)
            self.assertTrue(b['warm'])
            self.assertEqual(a['vocab'].pop('zzunused'),b['vocab'].pop(CLOCK.lower()))
            self.assertEqual(a['vocab'],b['vocab'])

    def test_distinct(self):
        a,b=[Reader(RUN/(kind+'42')) for kind in ('plain','typed')]
        def out(net,s):
            return np.concatenate([x.ravel() for x in net.logits([s])])
        self.assertTrue(np.array_equal(out(a,CLOCK),out(a,'Vega')))
        self.assertFalse(np.array_equal(out(b,CLOCK),out(b,'Vega')))

    def test_direct(self):
        s='Book Vega at 11:00 today.'
        self.assertEqual(direct(s,'Am I free today at 11:29?')['answer'],'BUSY')
        self.assertEqual(direct(s,'Am I free today at 11:30?')['answer'],'FREE')
        self.assertEqual(direct(s+' Cancel Vega.','When is Vega today?')['answer'],'UNKNOWN')
        self.assertEqual(direct('Do not book Vega at 11:00 today.','When is Vega today?')['answer'],'CLARIFY')

    @unittest.skipUnless((RUN/'second/summary.json').exists(),'Requires archived predictions')
    def test_replay(self):
        cases=json.loads((HERE/'second.json').read_text())
        validate(cases)
        summary=json.loads((RUN/'second/summary.json').read_text())
        for name,fn in methods(RUN):
            rows=json.loads((RUN/'second'/(name+'.json')).read_text())
            for case,r in zip(cases,rows,strict=True):
                self.assertEqual({k:r[k] for k in case},case)
                d=fn(r['rules'],r['question'])
                self.assertEqual(d,r['result'])
                for k,v in grade(case,d).items():
                    self.assertEqual(v,r[k])
                for c in d.get('parsed',[]):
                    for w in c.get('spans',[]):
                        self.assertEqual(c['text'][w['start']:w['end']],w['word'])
            self.assertEqual(summarize(rows),summary[name])


if __name__=='__main__':
    unittest.main()
