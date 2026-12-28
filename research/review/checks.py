from pathlib import Path
import io
import json
import unittest
import sys

from analyze import right, read_outputs
from compare import tool,Store,prepare,order,inputs
from work import RULES,ROOT,digest,build,python_examples
from hashlib import sha256
from tempfile import TemporaryDirectory


class ReviewChecks(unittest.TestCase):
    def test_plain_calculation(self):
        self.assertEqual(tool(['Python\n>>> median([1, 4, 6])']),'4')
        self.assertEqual(tool(['Python\n>>> Fraction(5, 10)']),'Fraction(1, 2)')
        self.assertEqual(tool(['Python\n>>> mean([3.5, -1.0])']),'1.25')

    def test_refuse_other_syntax(self):
        for expr in ['a.b()', 'f(1)', 'mean([1]*1000)', 'mean([some_call()])', 'Fraction(10,0)',
                     'median([[3,2]])', 'Decimal("1e100000")','mode([])','print("x")','1+1']:
            self.assertIsNone(tool(['test\n>>> '+expr]))
        self.assertIsNone(tool(['When will I arrive at 03:15?']))

    def test_frozen_calendar(self):
        req=['Calendar\n\nSchedule Aurora for today at 08:20.','When does Aurora start today?']
        self.assertEqual(tool(req),'08:20')
        req[0]=req[0].replace('Schedule Aurora','Maybe schedule Aurora')
        self.assertIsNone(tool(req))

    def test_memory(self):
        s=Store()
        s.teach(['x\n\nThe train leaves at 09:10.'],'09:10')
        s.teach(['x\n\nHow are you?'],'UNKNOWN')
        s.teach(['z\n\nThe train leaves at 11:00.'],'wrong')
        q=['x\n\nThe train leaves at 11:00.']
        self.assertEqual(s.find(q),0)
        self.assertEqual(s.transfer(0,q),'11:00')
        self.assertIsNone(s.transfer(0,['x\n\n11:00 12:30']))
        self.assertEqual(s.transfer(1,q),'UNKNOWN')

    def test_grades(self):
        q=dict(group='math',answers=['1,123'])
        self.assertTrue(right(' 1123.0 ',q))
        for bad in ('1,12,3','1123 metres','1123.01','','1.123e3','Infinity'):
            self.assertFalse(right(bad,q))
        a=dict(group='reading',answers=['red','red kite'])
        for good in ('red',' red kite\n'):
            self.assertTrue(right(good,a))
        self.assertFalse(right('Red kite',a))
        self.assertFalse(right(None,a))

    def test_prompt_isolation(self):
        support=[dict(turns=['format\n\nFirst'],answers=['yes'],key='secret')]
        questions=[['format\n\nSecond']]
        rows,_=prepare(support,questions)
        raw=inputs('lfm25',support,questions,rows)
        self.assertNotIn(b'secret',raw)
        self.assertEqual(raw.count(b'Second'),3)
        self.assertEqual(raw.count(b'First'),2)
        self.assertEqual(raw.count(b'yes'),2)
        self.assertEqual(raw.count(b'<|startoftext|>'),4)

    def test_record_validation(self):
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'row.tsv'
            row='\t1\teog\t19\t200\t6162\t0,\t10,\n'
            f.write_text('bad'+row)
            with self.assertRaises(AssertionError):
                read_outputs(f,'lfm07',[1])
            f.write_text(digest('-1/warm')[:16]+row+digest('0/direct')[:16]+row)
            self.assertEqual(read_outputs(f,'lfm07',[1])[0,'small']['text'],'ab')
            f.write_text(f.read_text().replace('10,','21,'))
            with self.assertRaises(AssertionError):
                read_outputs(f,'lfm07',[1])

    def test_design(self):
        self.assertEqual(len(set(order('lfm25',96))),288)
        self.assertEqual(len(set(order('lfm07',96))),96)
        self.assertGreaterEqual(len(python_examples()),40)
        for line in Path(__file__).with_name('lock.sha256').read_text().splitlines():
            check,filename=line.split()
            self.assertEqual(sha256((ROOT/filename).read_bytes()).hexdigest(),check,filename)


if __name__=='__main__':
    unittest.main()
