"""Run against the archived trace and the public reference tokenizer."""
import json
import sys
import unittest
from pathlib import Path
from tokenizers import Tokenizer
from launch96 import ARCHIVE,CASES,ROOT,question
from score96 import compute,measure


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=compute(folder,tokenizer)
        cls.rows=cls.data['rows']
        cls.tok=Tokenizer.from_file(str(tokenizer))

    def test_reproduction(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))

    def test_variants(self):
        self.assertEqual(len(CASES),6)
        for i in range(12):
            a,b=question(i,0),question(i,1)
            self.assertEqual(b.replace(ARCHIVE,''),a)
            self.assertEqual(b.count(ARCHIVE),1)
            self.assertNotEqual(a,question(i^1,0))
            self.assertFalse('\n\n' in b)
        self.assertEqual(len(self.rows),60)
        for m in 'rq':
            k={(x['i'],x['long']):x['prompt'] for x in self.rows if x['model']==m}
            self.assertEqual(len(k),24)
            self.assertTrue(all(k[i,1]-k[i,0]>=800 for i in range(12)))

    def test_paired_counts(self):
        for group,g in self.data['groups'].items():
            sub=[x for x in self.rows if x['model']+str(x['long'])==group]
            self.assertEqual(len(sub),12)
            fails={x['i']//2 for x in sub if x['grade']!='ok'}
            self.assertEqual(g['pairs'],6-len(fails))
            self.assertEqual(g['stale'],sum(x['grade']=='stale' for x in sub))
            self.assertTrue(all(x['i']%2 or x['grade']!='stale' for x in sub))

    def test_costs(self):
        for group,g in self.data['groups'].items():
            sub=[x for x in self.rows if x['model']+str(x['long'])==group]
            total=0
            write=0
            for x in sub:
                self.assertGreater(x['first'],0)
                self.assertGreater(x['total'],x['first'])
                self.assertGreater(x['visible'],x['later'])
                total+=x['total']
                write+=x['total']-x['first']
            self.assertEqual(g['overall'],round(1000*sum(len(self.tok.encode(x['text']).ids) for x in sub)/total,2))
            self.assertEqual(g['writing'],round(1000*sum(x['later'] for x in sub)/write,2))

    def test_first_piece_and_whitespace(self):
        raw=b'  First word here\n\n'
        row=measure(dict(raw=raw,text=raw.decode().strip(),steps=[(0,2,3),(1,12,9),(2,len(raw),15)]),self.tok)
        self.assertEqual((row['first'],row['later'],row['visible']),(9,1,3))
        row=measure(dict(raw=b'',text='',steps=[]),self.tok)
        self.assertEqual((row['first'],row['later'],row['visible']),(None,0,0))


if __name__=='__main__':
    folder,tokenizer=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
