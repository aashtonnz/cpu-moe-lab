"""Independently audit the follow-up with integer sets and counts."""
import unittest
from adapt109 import *

class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((ROOT/'feedback.json').read_text())
        cls.docs=json.loads((ROOT/'policies.json').read_text())
        cls.base=family()

    def test_candidates(self):
        self.assertEqual(self.base,{ALL^v for v in self.base})
        self.assertEqual(len(self.base),self.data['size'])
        for fact in VAR.values():
            self.assertIn(fact,self.base)
        self.assertEqual(len(expressions(3)),8)
        self.assertIn(parse('A & B & (C | D) & !E'),self.base)
        self.assertNotIn(parse('A & !B | !A & B'),self.base)
        for k in range(1,32):
            for t in expressions(k):
                for j,a in enumerate(ABC):
                    flip=1<<(4-j)
                    active=any(((t>>w)^(t>>(w^flip)))&1 for w in range(32))
                    self.assertEqual(active,bool(k&(1<<j)))

    def test_questions(self):
        for trace in self.data['traces']:
            i,v=trace['i'],trace['v']
            eligible=set(WORLDS)-set(self.docs[i]['cases'])
            self.assertEqual(len(eligible),27)
            for x,y in trace['questions']:
                self.assertIn(x,eligible)
                self.assertEqual(y,expected(i,v,x))
                eligible.remove(x)
            for step in trace['steps']:
                self.assertEqual(step['n'],min(step['budget'],len(trace['questions'])))
                if step['table'] is not None:
                    for x,y in trace['questions'][:step['n']]:
                        self.assertEqual(verdict(step['table'],x),y)
            if trace['representable']:
                self.assertTrue(trace['steps'][-1]['remaining'])

    def test_vote(self):
        # Evaluate every trace independently at the specified four-question checkpoint.
        for t in self.data['traces']:
            proposal=t['proposal']
            candidates=self.base if proposal is None else self.base|{proposal}
            query=t['questions'][:4]
            survivors={f for f in candidates if all(((f>>int(x,2))&1)==(y=='Y') for x,y in query)}
            step=t['steps'][BUDGETS.index(4)]
            self.assertEqual(len(survivors),step['remaining'])
            if not survivors:
                self.assertIsNone(step['table'])
                continue
            wt={f:1 if proposal is None else 2**(32-(f^proposal).bit_count()) for f in survivors}
            tiebreak=sum(wt.values())
            for w in range(32):
                yes=sum(n for f,n in wt.items() if (f>>w)&1)
                self.assertEqual((step['table']>>w)&1,2*yes>tiebreak)

    def test_counts(self):
        self.assertEqual(self.data,analyze(ROOT/'recorded'))
        for m,info in self.data['summary'].items():
            rows=[t for t in self.data['traces'] if t['m']==m]
            for j,s in enumerate(info['points']):
                self.assertEqual(s['correct'],info['points'][0]['correct']+s['fixed']-s['lost'])
                self.assertLessEqual(s['asked'],12*s['budget'])
                self.assertEqual(s['correct'],sum(a==b for t in rows for a,b in zip(t['gold'],t['steps'][j]['pred'],strict=True)))
                self.assertLessEqual(s['exact'],12)

if __name__=='__main__':
    unittest.main(verbosity=2)
