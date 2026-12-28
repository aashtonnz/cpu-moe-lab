"""Rebuild both inputs and recompute the recorded comparisons."""
from score104 import *
from cases104 import authored,public,exclude
from index104 import compile_query
from removal import results,masks
from bench104 import report
import unittest


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts=cases()
        cls.data=score(d)
        cls.rs=cls.data['rows']

    def test_cases(self):
        self.assertEqual(self.ts,authored()+public(val,base))
        self.assertEqual(len(self.ts),70)
        for s in self.ts[:8]:
            xs=s['turns']
            self.assertEqual([t['step'] for t in xs],STEPS)
            self.assertEqual(xs[0]['doc'],xs[1]['doc'])
            self.assertEqual(xs[0]['doc'],xs[5]['doc'])
            self.assertEqual(xs[0]['values'],xs[3]['values'])
            self.assertEqual(xs[0]['gold'],xs[3]['gold'])
            self.assertNotEqual(xs[0]['gold'],xs[2]['gold'])
            self.assertNotEqual(xs[0]['gold'],xs[1]['gold'])
            self.assertEqual(xs[4]['gold'],'UNKNOWN')
            self.assertNotIn(xs[0]['values'][1],[n[2] for n in nums(xs[4]['doc'])])
            self.assertEqual(sorted(n[2] for n in nums(xs[0]['doc'])),sorted(n[2] for n in nums(xs[2]['doc'])))
            self.assertIn(xs[5]['gold'],xs[5]['doc'])
        pub=[s['turns'][0] for s in self.ts[8:]]
        self.assertEqual(len({x['uid'] for x in pub}),62)
        self.assertEqual(len({x['section'] for x in pub}),37)
        self.assertFalse(exclude()&{x['section'] for x in pub})
        self.assertEqual(len({x['section'] for x in pub if x['direct']}),6)

    def test_scores(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(len(self.rs),494)
        for m in ARMS:
            g=self.data['groups'][m]
            main=[r for r in self.rs if r['i']<8 and r['m']==m]
            self.assertEqual(len(main),48)
            self.assertEqual(g['main']['passed'],sum(g[k]['passed'] for k in STEPS))
            self.assertEqual(g['main']['p90_ms'],round(sorted(r['ms'] for r in main)[43],5))
            self.assertAlmostEqual(g['main']['seconds'],sum(r['ms'] for r in main)*.001,6)
            self.assertEqual(g['chains'],8-len({r['i'] for r in main if r['j']<5 and not r['pass']}))
            self.assertEqual(g['all_six'],8-len({r['i'] for r in main if not r['pass']}))

    def test_copy(self):
        # All three non-neural arithmetic rules use MiniLM for ordinary lookups.
        for r in self.rs:
            if r['m'] in ('index','forced','rebuild'):
                self.assertEqual(r['plan']['op']=='copy',r['step']=='lookup')
                if r['m']=='rebuild':
                    self.assertEqual(r['hits'],0)

    def test_equation(self):
        t=dict(values=[12,9],op='gap',gold='3')
        self.assertTrue(equation(t,'12 − 9 = 3'))
        for s in ['8 - 5 = 3','9 - 12 = 3','12 + 9 = 3','12 - 9 = 3 more','12 - 9 = 2']:
            self.assertFalse(equation(t,s))

    def test_source_positions_and_replacement(self):
        m=Memory()
        q='How many cups did Rose and Finn fill altogether?'
        a='Rose filled 11 cups. Finn filled 9 cups.'
        self.assertEqual(query(m,a,q,None)['answer'],'20')
        self.assertEqual(query(m,'Rose filled 24 cups. Finn filled 9 cups.',q,None)['answer'],'33')
        self.assertEqual(query(m,'Finn filled 9 cups.',q,None)['answer'],'UNKNOWN')
        self.assertTrue('rose' not in m.index)
        self.assertEqual(len(m.rows),1)
        self.assertEqual(m.rows[0]['start'],12)
        self.assertEqual(query(m,a+' Finn filled 8 cups.',q,None)['answer'],'UNKNOWN')

    def test_live(self):
        raw=subprocess.check_output([sys.executable,ROOT/'live104.py'],input=(ROOT/'example.jsonl').read_bytes())
        a,b=map(json.loads,raw.splitlines())
        self.assertEqual([a['answer'],b['answer']],['55','UNKNOWN'])
        self.assertEqual([x['value'] for x in b['evidence']],[34,12])

    def test_removal(self):
        verify('removal')
        x=results(self.ts)
        self.assertEqual(x,json.loads((ROOT/'removal.json').read_text()))
        for s in self.ts[8:]:
            a,b,c=masks(s['turns'][0])
            self.assertNotEqual(b,c)
            self.assertTrue(all(z.count('[blank]')==1 for z in (b,c)))
        for m in ('index','forced'):
            g=self.data['groups'][m]
            self.assertEqual(x[m]['public']['original'],g['public']['grounded'])
            self.assertEqual(x[m]['authored']['complete'],g['chains'])

    def test_cost(self):
        verify('bench')
        self.assertEqual(report(d),json.loads((ROOT/'bench.json').read_text()))


if __name__=='__main__':
    val,base,d=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
