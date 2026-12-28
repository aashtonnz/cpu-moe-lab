from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import json
import unittest
from statistics import mean,median,mode
from score89 import (ARMS,BASE,HERE,MIX,load,make,decide,read_trace,selection,summary)
from grade89 import final,grade,right
from audit89 import audit


class ReaderChecks(unittest.TestCase):
    def test_scoring(self):
        r=dict(group='notice',answers=['Picton'],op=None)
        for s in ['Picton','  PICTON.  ','A ferry moved.\nFinal answer: Picton','answer=**Picton**']:
            self.assertTrue(right(r,s))
        for s in ['Picton!','The answer is Picton','Picton\nNelson','','unknown']:
            self.assertFalse(right(r,s))
        self.assertTrue(grade(r,dict(stop='length',text='Picton'),False)['invalid'])
        self.assertTrue(grade(r,dict(stop='eog',text='UNKNOWN'),False)['unnecessary'])
        self.assertFalse(grade(r,dict(stop='helper',text='Picton',op='fake'),True)['ok'])
        self.assertFalse(grade(dict(r,op='mean'),dict(stop='helper',text='Picton',op='median'),True)['ok'])
        q=dict(group='math',answers=['300'])
        for s in ['300','300.00','5*6*10\n300']:
            self.assertTrue(right(q,s))
        for s in ['300 apples','3,00','30','300 or 200','$300']:
            self.assertFalse(right(q,s))

    def test_decision(self):
        for a in ['lfm-short','qwen-room']:
            self.assertEqual(selection(a,'dummy'),a)
        for a,b in [('compact','long'),('long','compact')]:
            self.assertNotEqual(selection(a,'x'*200),selection(b,'x'*200))
            self.assertNotEqual(selection(a,'x'*201),selection(a,'x'*200))
        self.assertEqual(decide('A quote was $42. How much was paid?')['value'],None)
        self.assertEqual(decide('Book Peach today at 13:00. Is 13:30 today free?')['value'],'FREE')
        self.assertEqual(decide('In Python what is the median of [9, 8, 1]?')['value'],'8')

    def test_distinct_operations(self):
        rows=make(SRC)
        import ast
        for r in rows[48:56]:
            nums=ast.literal_eval(r['text'].split('of ')[1].rstrip('?'))
            self.assertEqual(len({mean(nums),median(nums),mode(nums)}),3)
            self.assertEqual(r['answers'],[str(dict(mean=mean,median=median,mode=mode)[r['source'][5:]](nums))])
        for r in rows[48:64]:
            d=decide(r['text'])
            self.assertEqual((d['op'],d['value']),(r['op'],r['answers'][0]))
        for r in rows[65:72:2]:
            self.assertIsNone(r['op'])
            self.assertIsNotNone(decide(r['text'])['value'])

    def test_fixture(self):
        rows=make(SRC)
        self.assertEqual([int(r['answers'][0]) for r in rows[32:48]],[
            12*5//10,16*5//10,100+60,100+75,5*6*10,5*9*10,3*31,5*31,
            (110+30)//2,(140+30)//2,3*25*8,3*30*8,60-10,60-15,30-6-10,40-8-10])
        self.assertEqual(sum(x['answers']==['UNKNOWN'] for x in rows[:48]),12)
        self.assertEqual(len({x['pair'] for x in rows}),36)
        self.assertTrue(all(decide(r['text'])['key'] is None for r in rows[:48]))

    def test_bad_trace(self):
        with TemporaryDirectory() as tmp:
            file=Path(tmp)/'run.tsv'
            file.write_text('unknown\t11\teog\t100\t5\t41\t1,\t1,\n')
            with self.assertRaises(AssertionError):
                read_trace(file,BASE,[1])
            file.write_text('')
            with self.assertRaises(ValueError):
                read_trace(file,BASE,[1])

    def test_rebuild(self):
        rows=load(SRC,FOLDER)
        s=summary(rows)
        self.assertEqual(s,json.loads((HERE/'results.json').read_text()))
        self.assertEqual(audit(SRC,FOLDER,s),json.loads((HERE/'audit.json').read_text()))
        for a in ARMS+MIX:
            x=s['groups']['all'][a]
            self.assertEqual(x['wrong_op'],4)
            self.assertEqual(x['unsupported'],4)
            self.assertEqual(x['pairs'],8+s['groups']['fallback'][a]['pairs'])
            self.assertEqual(x['ok'],20+s['groups']['fallback'][a]['ok'])
            self.assertEqual(x['correct_given']+x['correct_unknown'],x['ok'])
            self.assertEqual(x['unknown'],x['unnecessary']+x['correct_unknown'])
            self.assertEqual(x['helper'],24)
            if a!=BASE:
                self.assertEqual(s['comparison'][a]['net'],x['pairs']-s['groups']['all'][BASE]['pairs'])


if __name__=='__main__':
    SRC,FOLDER=map(Path,sys.argv[1:3])
    unittest.main(argv=[sys.argv[0],'-v',*sys.argv[3:]])
