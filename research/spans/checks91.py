from pathlib import Path
from functools import lru_cache
from tempfile import TemporaryDirectory
from collections import Counter
import json
import random
import sys
import unittest

from launch import HERE,METHODS,stream,jobs
from cases91 import cases
from inspect91 import expand,decode,identify
from score91 import delivery,overlap,grade,summary
from bounds import diagnose,matches,minimum
from tokenizers import Tokenizer


class Checks(unittest.TestCase):
    def test_pairs(self):
        rows=cases()
        self.assertEqual(Counter(x['kind'] for x in rows),dict(relay=8,combine=8,explain=8))
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual(a['question'],b['question'])
            self.assertEqual(sum(x!=y for x,y in zip(a['notes'],b['notes'])),1)
        jobs_list=list(jobs())
        self.assertEqual(len({tag for tag,*_ in jobs_list}),49)
        self.assertEqual(len({(i,m) for _,i,m,_,_ in jobs_list}),49)
        for _,i,m,notes,msg in jobs_list[1:]:
            self.assertIn(rows[i]['question'],msg)
            self.assertNotIn(rows[i]['rubric'],msg)
            for s in notes:
                self.assertEqual(msg.count(s),1)
            self.assertEqual('@B' in msg,m=='plan')

    def test_renderer(self):
        notes=['Keep @B.','Delete nothing.','π','Last.']
        self.assertEqual(expand(b'@A @B',notes),b'Keep @B. Delete nothing.')
        self.assertEqual(expand(b'@X @@C @',notes),'@X @π @'.encode())
        raw=b'@A'
        shown=b'Keep @B.'
        row=f'key\t11\teog\t30\t50\t{raw.hex()}\t{shown.hex()}\t10:1:0:10,11:2:8:20,'
        r=decode(0,'plan',notes,row,'key')
        self.assertEqual(r['text'],'Keep @B.')
        with self.assertRaises(AssertionError):
            decode(0,'plan',notes,row.replace(':1:0:',':1:1:'),'key')
        with self.assertRaises(AssertionError):
            decode(0,'direct',notes,row,'key')
        with self.assertRaises(AssertionError):
            decode(0,'plan',notes,row,'other')
        self.assertNotEqual(identify(1,r['text']),identify(2,r['text']))

    def test_reference_timing(self):
        tok=Tokenizer.from_file(str(TOKEN))
        a=delivery(dict(text=' one two three',events=[(1,0,100),(2,8,200),(3,14,300)],ms=320),tok)
        self.assertEqual((a['first'],a['visible'],a['largest'],a['smooth']),(200,3,2,True))
        b=delivery(dict(text='abc café',events=[(1,3,1),(2,9,402)],ms=416),tok)
        self.assertFalse(b['smooth'])
        c=delivery(dict(text='Hello world. '*6,events=[(2,78,50)],ms=53),tok)
        self.assertGreater(c['largest'],8)
        self.assertEqual(c['rate'],0)
        self.assertEqual(overlap('One two THREE four five six.', ['one two three four five six.'])['overlap'],6)

    def test_hindsight(self):
        self.assertEqual(matches('abcde',['abc','de']),[3,2,1,2,1])
        self.assertEqual(minimum([3,2,1,2,1]),2)
        rng=random.Random(91)
        for _ in range(100):
            target=''.join(rng.choices('abc',k=10))
            sources=[''.join(rng.choices('abc',k=8)) for _ in range(3)]
            for cost in (1,2):
                @lru_cache(None)
                def brute(i):
                    if i==len(target):
                        return 0
                    return min([1+brute(i+1)]+[cost+brute(j) for j in range(i+2,min(i+5,len(target)+1))
                        if any(target[i:j] in s for s in sources)])
                self.assertEqual(brute(0),minimum(matches(target,sources),4,cost))

    def test_recount(self):
        rows=grade(FOLDER,TOKEN)
        s=summary(rows)
        self.assertEqual(s,json.loads((HERE/'results.json').read_text()))
        self.assertEqual(diagnose(rows,TOKEN),json.loads((HERE/'limits.json').read_text()))
        for m in METHODS:
            a=s['groups']['all'][m]
            self.assertEqual(a['n'],24)
            self.assertEqual(a['accepted'],sum(r['results'][m]['accepted'] for r in rows))
            good=Counter(r['name'] for r in rows if r['results'][m]['accepted'])
            self.assertEqual(a['pairs'],sum(v==2 for v in good.values()))
            self.assertEqual(a['native'],sum(r['results'][m]['native'] for r in rows))
            self.assertLessEqual(a['expanded'],a['words'])
            self.assertLessEqual(a['overlap'],a['words'])
            self.assertLessEqual(a['accepted_visible'],a['visible'])


if __name__=='__main__':
    FOLDER,TOKEN=map(Path,sys.argv[1:3])
    unittest.main(argv=[sys.argv[0],'-v',*sys.argv[3:]])
