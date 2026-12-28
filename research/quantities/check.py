"""Recheck archived evidence independently of full models and recompute the study."""
from score import *
import transfer
import switch
import census
import missing
from sensitivity import recount,credit
from cases import build
from trainset import extract,matches,OPS
import unittest


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=score(d)
        cls.docs=cases()
        cls.train=extract(t)
        cls.fit=json.loads((d/'fit.json').read_text())

    def test_fit(self):
        self.assertEqual(self.fit['counts'],dict(Counter(r['kind'] for r in self.train)))
        self.assertEqual(len(set(r['section'] for r in self.train)),self.fit['sections'])
        items=sorted(self.train,key=lambda r:len(r['doc'])+len(r['q']))
        self.assertEqual([[r['uid'],r['kind'],r['section']] for r in items],json.loads((d/'ids.json').read_text()))
        if (d/'head.safetensors').exists():
            self.assertEqual(self.fit['head'],sha(d/'head.safetensors'))
        self.assertEqual(self.fit['multiple'],sum(len(matches(nums(r['doc']),int(r['gold'])))>1
                                                for r in self.train if r['kind'] in OPS))

    def test_main_cases(self):
        self.assertEqual(self.docs,build(v))
        self.assertEqual(len(self.docs),10)
        self.assertEqual(len({s['section'] for s in self.docs}),10)
        self.assertFalse({r['section'] for r in self.train} & {s['section'] for s in self.docs})
        for s in self.docs:
            turns=s['turns']
            self.assertEqual([r['step'] for r in turns],STEPS)
            self.assertEqual(turns[0]['doc'],turns[1]['doc'])
            self.assertEqual(len(set(t['doc'] for t in turns)),4)
            self.assertEqual(len(set(t['q'] for t in turns)),2)
            self.assertEqual(len(set(t['q'] for t in turns[1:])),1)
            self.assertEqual(turns[4]['answers'],['UNKNOWN'])
            self.assertEqual(turns[3]['values'],turns[1]['values'])
            self.assertNotEqual(turns[2]['answers'],turns[1]['answers'])
            for r in turns[1:4]:
                ns=nums(r['doc'])
                gold=int(r['answers'][0])
                self.assertNotIn(gold,[x[2] for x in ns])
                programs=matches(ns,gold)
                self.assertEqual(len(programs),1)
                a,b,k=programs[0]
                self.assertEqual(OPS[k],r['operation'])
                self.assertEqual(sorted([ns[a][2],ns[b][2]]),sorted(r['values']))

    def test_source(self):
        self.assertEqual(nums('5,400 employees, 9.5 months, 32-yard run.'),[(0,5,5400),(29,31,32)])
        self.assertEqual(nums('35-7'),[(0,2,35),(3,4,7)])

    def test_reproduce(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(recount(self.data),json.loads((ROOT/'sensitivity.json').read_text()))

    def test_totals(self):
        for m in ARMS:
            rs=[r for r in self.data['rows'] if r['m']==m]
            self.assertEqual(len(rs),50)
            g=self.data['groups'][m]
            self.assertEqual(g['all']['passed'],sum(g[k]['passed'] for k in STEPS))
            self.assertAlmostEqual(g['all']['seconds'],sum(r['ms'] for r in rs)/1e3,5)
            self.assertEqual(g['all']['p90_ms'],round(sorted(r['ms'] for r in rs)[44],3))
            self.assertEqual(g['perfect'],10-len({r['i'] for r in rs if not r['pass']}))
            self.assertEqual(g['chains'],10-len({r['i'] for r in rs if r['j'] and not r['pass']}))

    def test_given(self):
        verify_manifest('switch')
        verify_manifest('census')
        pairs=switch.paired(t,v)
        self.assertEqual(census.review(census.inspect(pairs),d),json.loads((ROOT/'census.json').read_text()))
        rows=switch.mainrows()+pairs
        out=switch.report(rows,d)
        self.assertEqual(out,json.loads((ROOT/'switch.json').read_text()))
        self.assertEqual(out['main']['correct'],self.data['extra']['grounded'])
        self.assertEqual(out['main']['action'],self.data['extra']['right_action'])
        self.assertLessEqual(out['pairs']['given_both'],out['pairs']['switched'])

    def test_broad(self):
        rows=transfer.sample(t,v)
        out=transfer.report(rows,d)
        self.assertEqual(out,json.loads((ROOT/'general.json').read_text()))
        g=out['groups']
        for k in ('n','gain','loss','learned','span'):
            self.assertEqual(g['all'][k],sum(g[key][k] for key in ('possible','literal','other')))
        self.assertEqual(g['all']['learned']-g['all']['span'],g['all']['gain']-g['all']['loss'])

    def test_withdrawals(self):
        verify_manifest('missing')
        self.assertEqual(missing.report(missing.inputs(t),d),json.loads((ROOT/'missing.json').read_text()))

    def test_equations(self):
        task=dict(values=[9,3],answers=['6'],operation='gap')
        def ok(x,stop='eog'):
            return credit(task,dict(answer=x,call={'stop':stop}))
        self.assertTrue(ok('9 − 3 = 6.'))
        self.assertFalse(ok('7 - 1 = 6'))
        self.assertFalse(ok('9 - 3 = 6','length'))
        self.assertFalse(ok('9 + 3 = 6'))


if __name__=='__main__':
    t,v,d=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
