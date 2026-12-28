import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from collections import Counter

from handoff_score import ARMS,comparison,decode,load,outcome,stats,summary
from measure import candidates,dataset,jobs,prompts,route,supplied
from stress_run import probe
from challenge import test_traps


class Checks(unittest.TestCase):
    def test_no_generated_program(self):
        for t in ['What does mean([3, 6]) return?', 'What does mean([3, 6]) return in Python?']:
            self.assertEqual(route(t),('P','4.5'))
            for op in ('A','C','mean([1, 2])','P.','p','P\nC',''):
                self.assertEqual(route(t,op),(None,None))
        for t in ['mean([sum([2])])','user(2)','mean([2]*10)','x.y(2)','mean([1]) + mean([2])']:
            self.assertNotIn('P',candidates('What does '+t+' return?'))

    def test_input_binding(self):
        self.assertEqual(route('In Python, average [1, 5, 6]','A'),('A','4'))
        self.assertEqual(route('In Python, average [1, 5, 9]','A'),('A','5'))
        self.assertEqual(route('In Python, average [1, 5, 9] and [4, 6, 9]','A'),(None,None))
        self.assertEqual(route('Book Lake today at 16:00. Is 16:30 today free?'),('C','FREE'))
        self.assertEqual(route('Book Lake today at 16:00. Is 16:29 today free?'),('C','BUSY'))
        self.assertEqual(route('Do not book Lake today at 16:00. Is 16:29 today free?'),(None,None))

    def test_accounting(self):
        t=dict(text='In Python, average [1, 5, 6]',op='mean([1, 5, 6])',answers=['4'],group='python')
        fallback=dict(text='4',stop='length',first=2,ms=15)
        r=outcome(t,None,None,1,fallback,dict(ms=5))
        self.assertEqual((r['ms'],r['first'],r['invalid'],r['ok']),(21,8,True,False))
        s=outcome(t,'A','4',1,fallback,dict(ms=5))
        self.assertEqual((s['ms'],s['first'],s['ok']),(6,6,True))
        self.assertTrue(outcome(t,'M','5',1,fallback,None)['mismatch'])
        self.assertTrue(outcome(dict(t,op=None),'A','4',1,fallback,None)['unsupported'])

    def test_bad_log(self):
        with TemporaryDirectory() as d:
            path=Path(d)/'bad.tsv'
            path.write_text('fake\t2\teog\t5\t10\t41\t1,\t1,\n')
            with self.assertRaises(AssertionError):
                decode(path,['hello'])
            path.write_text('')
            with self.assertRaises(ValueError):
                decode(path,['hello'])

    def test_fixture(self):
        rows=dataset(SRC)
        self.assertEqual(Counter(r['group'] for r in rows),dict.fromkeys(['reading','python','calendar','math'],50))
        self.assertEqual(len(set(r['pair'] for r in rows)),100)
        self.assertEqual(len(jobs([r['text'] for r in rows])),289)
        self.assertEqual(sum(bool(r['op']) for r in rows),90)
        for r in rows:
            if r['op'] is not None:
                self.assertIn(supplied(r['op']),r['answers'])
            self.assertNotIn('>>>',r['text'])
        for a,b in zip(rows[50:100:2],rows[51:100:2]):
            self.assertNotEqual(a['text'],b['text'])
        self.assertEqual([int(r['answers'][0]) for r in rows[51:100:2]],
            [34+50,20*2//5,10+7,16-12+5,9*2+8*3,100+25,320*3//2,(26+8)//2,650,200*95//100,
             (30-5)*2,(34-4)*2//3,11*2+3,144//4,2*3*45,14*15,8+8-3,(22-10)*2,7*7,6+3,
             4*60*2,3*7*8//12,2*13-5,5*25+20-70,(5+2)*4+7*2])

    def test_recount(self):
        rows=load(SRC,RUN)
        counts=summary(rows)
        self.assertEqual(counts,json.loads((HERE/'results.json').read_text()))
        for a in ARMS:
            s=counts['groups']['all'][a]
            flags=[r['methods'][a]['ok'] for r in rows]
            self.assertEqual(s['pairs'],sum(all(flags[i:i+2]) for i in range(0,200,2)))
            self.assertEqual(s['ok']+s['wrong']+s['invalid']+s['abstain']-s['correct_unknown'],200)
            self.assertEqual(s['net'],s['pairs']-counts['groups']['all']['model']['pairs'])
            self.assertEqual(sum(counts['groups'][g][a]['ok'] for g in ['math','calendar','reading','python']),s['ok'])
        self.assertEqual(json.loads((HERE/'stress.json').read_text()),probe(RUN))


if __name__=='__main__':
    SRC,RUN=map(Path,sys.argv[1:3])
    HERE=Path(__file__).parent
    unittest.main(argv=sys.argv[:1]+['-v'])
