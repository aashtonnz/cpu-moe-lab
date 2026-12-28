"""Offline tests for the CPU reader and its scoring."""
import numpy as np
import unittest
from pathlib import Path
import tempfile
from questions import probes,retrieve,rank,prompt
from metrics import measure
from extractor import features,decode
from report import schedule,score,generated


class Tests(unittest.TestCase):
    def test_best_reference(self):
        self.assertEqual(measure('The Red Sea.', ['A blue sea','red sea']),(1,1))
        self.assertEqual(measure('7',['seven']),(0,0))
        self.assertEqual(measure('ice ice',['ice']),(0,2/3))
        self.assertEqual(measure('', ['answer']),(0,0))

    def test_diagnostics(self):
        rows=probes()
        self.assertEqual(len(rows),24)
        for a,b,c in zip(rows[::3],rows[1::3],rows[2::3]):
            self.assertEqual(a['q'],b['q'])
            self.assertEqual(a['q'],c['q'])
            self.assertNotEqual(a['refs'],b['refs'])
            self.assertTrue(all(r['refs'][0] in r['text'] for r in (a,b)))
            self.assertEqual(c['refs'],['UNKNOWN'])
            self.assertNotIn(a['refs'][0],c['text'])
            self.assertNotIn(b['refs'][0],c['text'])

    def test_selected_span(self):
        from report import retained
        r=dict(text='A southern city. It is south.',idx=[0],refs=['south'],starts=[23])
        self.assertFalse(retained(r))
        r['idx']=[1]
        self.assertTrue(retained(r))

    def test_copy_source(self):
        r=dict(text='A ferry. It leaves at noon.',short='A ferry.',refs=['noon'])
        self.assertFalse(score(r,'noon',True,'short')['copy'])

    def test_context_order(self):
        s='Amber was chosen. Red is popular. The Jade party chose Silver.'
        text,ids=retrieve(s,'Was Amber or Silver chosen for the Jade party?')
        self.assertEqual(ids,[0,2])
        self.assertEqual(text,'Amber was chosen. The Jade party chose Silver.')
        self.assertNotIn('Red',text)

    def test_span(self):
        s='Birch Office opened in 1951. Park Office opened in 1995.'
        x,spans=features(s,'When did Park Office open?')
        a,_=decode(s,spans,np.array([1 if s[i:j]=='1995' else -1 for i,j,_ in spans]),0)
        self.assertEqual(a,'1995')
        self.assertEqual(len(x),len(spans))

    def test_format(self):
        r=dict(text='The tour left at noon.',refs=['noon'])
        self.assertEqual(score(r,'noon',True)['copy'],1)
        self.assertEqual(score(r,'noon',False)['copy'],0)
        self.assertEqual(score(r,'The tour',True)['exact'],0)
        self.assertEqual(score(r,'Noon.',True)['copy'],0)
        self.assertEqual(score(r,'Noon.',True)['exact'],1)

    def test_no_reference_in_routing(self):
        direct=[dict(confidence=-i) for i in range(96)]
        self.assertEqual(schedule(direct),set(range(48,96)))
        self.assertEqual(schedule([dict(confidence=0)]*96),set(range(48)))

    def test_bad_run(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'answers.tsv'
            parts=['warmup','0_full','0_short']
            data=[k+'\t45\t1\t1\t100\t15\t30\t31\t16,\n' for k in parts]
            path.write_text(''.join(data))
            self.assertEqual(generated(Path(d),[{}])['0_short']['answer'],'1')
            for malformed in [data[:-1],data[:2]+data[1:2],data+[data[1]],
                              [s.replace('100','nan') for s in data]]:
                path.write_text(''.join(malformed))
                with self.assertRaises(ValueError):
                    generated(Path(d),[{}])


if __name__=='__main__':
    unittest.main()
