"""Recompute results from per-pass events and check controls."""
import json
import sys
import unittest
from score97 import Path,ROOT,records,measure,MODELS
from decode97 import POLICY,MASK,STOP,run,prompt,Tokenizer
from launch97 import tasks,question
from budget97 import budget


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=measure(d,weights,ref)
        cls.raw=list(records(d))

    def test_replay(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(len(self.raw),48)
        for m in POLICY:
            self.assertEqual({(r['i'],r['v']) for r in self.raw if r['method']==m},
                             {(i,v) for i in range(6) for v in 'ab'})

    def test_identical_prompts(self):
        a,b=[Tokenizer.from_file(str(weights/(name+'.json'))) for name in MODELS]
        for item in tasks():
            for v in 'ab':
                s=prompt(question(item,v))
                self.assertEqual(a.encode(s).ids,b.encode(s).ids)
                self.assertNotIn(MASK,a.encode(s).ids)
            self.assertNotEqual(question(item,'a'),question(item,'b'))

    def test_reference(self):
        for m in MODELS:
            r=json.loads((d/(m+'-validation.json')).read_text())
            self.assertEqual(r['matched'],sum(x['runner']==x['reference'] for x in r['rows']))
            self.assertEqual(r['checked'],len(r['rows']))
            self.assertGreaterEqual(r['matched']/r['checked'],.8)
            self.assertLess(sum(abs(x['reference_p']-x['runner_p']) for x in r['rows'])/r['checked'],.06)
            self.assertIn('ottawa',r['reply'].lower())
            z=r['rows'][r['first']]
            self.assertEqual(z['runner'],z['reference'])

    def test_totals(self):
        for m,g in self.data['groups'].items():
            rows=[x for x in self.data['rows'] if x['method']==m]
            self.assertEqual(6-g['pairs'],len({r['i'] for r in rows if r['grade']!='ok'}))
            self.assertEqual(g['passes'],g['read']+g['fills']+g['cache'] if m!='serial' else
                             sum(len(r['ids'])+(r['stop']=='end') for r in self.raw if r['method']==m))
            self.assertAlmostEqual(g['overall'],1000*g['visible']/sum(r['total_ms'] for r in rows),delta=.006)
            self.assertEqual(g['discarded'],sum(r['frames'][-1][2]-r['native']-(r['stop']=='end') for r in rows))
            self.assertGreaterEqual(g['discarded'],0)
            self.assertLess(g['forward_seconds'],g['seconds'])
            if m=='all':
                self.assertTrue(all(len(r['events'])<=7 for r in self.raw if r['method']==m))

    def test_pass_budget(self):
        x=json.loads((d/'probe.json').read_text())
        for s in ('fill','save'):
            self.assertEqual(10,sum(t['shape']==s for t in x))
        self.assertEqual(budget(x),json.loads((ROOT/'budget.json').read_text()))

    def test_extra_diagnostics(self):
        from extend97 import verify
        from repetition97 import count
        from delivery97 import report
        responses=verify(d)
        self.assertEqual(len(responses),9)
        judgements=dict(line.split('\t')[:2] for line in (ROOT/'extended.tsv').read_text().splitlines())
        self.assertEqual(set(judgements),{r['key'] for r in responses})
        self.assertEqual(sum(v=='ok' for v in judgements.values()),3)
        self.assertEqual(count(d),json.loads((ROOT/'repetition.json').read_text()))
        self.assertEqual(report(d,weights,ref),json.loads((ROOT/'delivery.json').read_text()))

    def test_gap_before_stop(self):
        # The second placeholder proposes STOP first. It must not make the answer
        # complete until the preceding lower-confidence slot has been filled.
        tok=Tokenizer.from_file(str(weights/'block.json'))
        example='The arrival point has changed. Please confirm the new time for our visit.'
        word=tok.encode('OK').ids
        self.assertEqual(len(word),1)
        n=len(tok.encode(prompt(example)).ids)
        self.assertLess(n%32,31)
        def step(off,ids,ask):
            if all(v==1 for v in ask.values()):
                return {31:(word[0],1.,1.)},.1,1
            out={}
            for i in ask:
                j=off+i+1
                out[i]=(STOP if j==n+1 else word[0],.99 if j==n+1 else .05,1.)
            return out,.1,1
        r=run(tok,step,example,'wide')
        self.assertEqual(r['ids'],word)
        self.assertEqual(r['events'][-2]['stable'],0)
        self.assertEqual(r['events'][-2]['put'][0][:2],[n+1,STOP])
        self.assertEqual(r['stop'],'end')


if __name__=='__main__':
    d,weights,ref=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
