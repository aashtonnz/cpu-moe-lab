import unittest
from score102 import *
from data102 import build
from memory102 import report
from paired102 import pairs
from reset102 import report as resets
from sensitivity102 import recount


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts=sessions()
        cls.data=score(d)
        cls.rows=cls.data['rows']

    def test_reproduction(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(pairs(self.data),json.loads((ROOT/'paired.json').read_text()))
        self.assertEqual(report(d),json.loads((ROOT/'memory.json').read_text()))
        self.assertEqual(resets(d),json.loads((ROOT/'reset.json').read_text()))
        self.assertEqual(recount(self.data),json.loads((ROOT/'sensitivity.json').read_text()))
        for name in ('memory','reset'):
            expected,file=(ROOT/(name+'.sha256')).read_text().split()
            self.assertEqual(sha(ROOT.parents[1]/file),expected)

    def test_source(self):
        self.assertEqual(self.ts,build(src))
        self.assertEqual(len({s['section'] for s in self.ts}),8)
        self.assertEqual(len({t['source_id'] for s in self.ts for t in s['turns']}),24)
        for s in self.ts:
            turns=s['turns']
            self.assertEqual([t['step'] for t in turns],STEPS)
            self.assertEqual(len({t['doc'] for t in turns[:3]}),1)
            self.assertEqual(len({t['question'] for t in turns[2:]}),1)
            self.assertEqual(len({t['doc'] for t in turns[2:]}),3)
            self.assertEqual(turns[-1]['answers'],['UNKNOWN'])
            for j in (2,3):
                x=turns[j]['answers'][0]
                self.assertIn(x,turns[j]['doc'])
                self.assertNotIn(x,turns[4]['doc'])

    def test_gate(self):
        yes=dict(answer='A',gap=2)
        no=dict(answer='UNKNOWN',gap=3)
        self.assertEqual(gate('who?',yes,[yes,no]),'accept')
        self.assertEqual(gate('who?',yes,[no]),'no local support')
        self.assertEqual(gate('who?',no,[no,yes]),'local conflict')
        self.assertEqual(gate('who?',no,[no,no]),'accept')
        self.assertEqual(gate('who?',dict(yes,gap=1.9),[yes]),'narrow margin')
        self.assertEqual(gate('How many more?',yes,[yes]),'reasoning cue')

    def test_stale(self):
        for r in self.rows:
            if r['m']=='select' and r['j']<=2:
                self.assertFalse(any(r['hits']))
            if r['m']=='select' and r['j']>2:
                self.assertTrue(any(r['hits']))
            if r['j']<3 or r['pass']:
                self.assertFalse(r['stale'])

    def test_normal(self):
        self.assertEqual(normal('The 246,000.'),'246000')
        self.assertEqual(normal(' 4.5% '),'4.5')
        self.assertNotEqual(normal('Answer: 2010'),normal('2010'))
        self.assertNotEqual(normal('37-16'),normal('21'))

    def test_totals(self):
        for m in ARMS:
            rs=[r for r in self.rows if r['m']==m]
            g=self.data['groups'][m]
            self.assertEqual(len(rs),40)
            self.assertEqual(g['all']['passed'],sum(x['passed'] for x in g['sessions']))
            self.assertEqual(g['all']['passed'],sum(g[step]['passed'] for step in STEPS))
            self.assertEqual(g['all']['p90_ms'],round(sorted(r['ms'] for r in rs)[35],3))
            self.assertAlmostEqual(g['all']['seconds'],sum(r['ms'] for r in rs)/1000,5)
            self.assertEqual(g['perfect'],8-len({r['i'] for r in rs if not r['pass']}))
        self.assertEqual(self.data['comparison']['accepted']+self.data['groups']['select']['all']['calls'],40)

    def test_matched_calls(self):
        totals=pairs(self.data)['totals']
        g=self.data['groups']
        self.assertEqual(totals['fixed']-totals['spoiled'],g['select']['all']['passed']-g['fast']['all']['passed'])
        self.assertEqual(sum(totals.get(s,0) for s in ('fast','qwen','neither','both')),40)


if __name__=='__main__':
    d,src=map(Path,sys.argv[1:3])
    unittest.main(argv=[sys.argv[0],'-v'])
