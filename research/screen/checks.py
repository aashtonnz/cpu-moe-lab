import io
import unittest
from types import SimpleNamespace

from prompts import read, render, subset, write
from score import parse, summarize
from diagnosis import ending_matches
from coverage import coverage


def perfect():
    return [dict(r, correct=True, eligible=True, answer=r['expected'], elapsed_ms=1,
                 peak_kib=1) for r in read('rubric') if r['pair'][0] != 'W']


class Screen(unittest.TestCase):
    def test_record_lengths(self):
        stream = io.BytesIO()
        write(subset(), 'large', stream)
        stream.seek(0)
        for key, turns in [('warm', ['Return only the word READY.']), *subset()]:
            tag, length = stream.readline().decode().split()
            self.assertEqual(tag, key)
            self.assertEqual(stream.read(int(length)).decode(), render(turns, 'large'))
        self.assertEqual(stream.read(), b'')
        self.assertEqual(len(subset()), 60)

    def test_history(self):
        common = ('<|im_start|>user\nhello<|im_end|>\n<|im_start|>assistant\nOK<|im_end|>\n'
                  '<|im_start|>user\nnext<|im_end|>\n<|im_start|>assistant\n')
        self.assertEqual(render(['hello','next'], 'lfm'), '<|startoftext|>' + common)
        self.assertEqual(render(['hello','next'], 'large'), common)
        self.assertEqual(render(['hello','next'], 'small'), common + '<think>\n\n</think>\n\n')

    def test_missing_rule(self):
        rows = perfect()
        rows[1].update(correct=False, answer='17:35')
        result = summarize(rows)
        self.assertEqual(result['pairs'], 29)
        self.assertEqual(result['exact'], 59)
        self.assertEqual(result['identical'], 1)
        self.assertTrue(result['fails_necessary_condition'])

    def test_family_floor(self):
        rows = perfect()
        for row in rows:
            if row['pair'] in ('M1','M2','M3') and row['variant'] == 'a':
                row.update(correct=False)
        self.assertTrue(summarize(rows)['fails_necessary_condition'])

    def test_pair_floor(self):
        rows = perfect()
        for index, pair in enumerate(['C1','C2','R1','M1','M2','I1','I2']):
            for row in rows:
                if row['pair'] == pair and row['variant'] == 'b':
                    row.update(correct=False)
            self.assertEqual(summarize(rows)['fails_necessary_condition'], index == 6)

    def test_ending(self):
        row = dict(eligible=True, correct=False, expected='18')
        for text in ['response\nAnswer: **18**', '18', 'Final answer: `18`']:
            self.assertTrue(ending_matches(dict(row, answer=text)))
        for text in ['118','The final is 18', '18 then 32', '18\nwrong']:
            self.assertFalse(ending_matches(dict(row, answer=text)))
        self.assertFalse(ending_matches(dict(row, answer='18', eligible=False)))

    def test_hindsight(self):
        rows = [dict(r, model=m, correct=r['variant']==m) for m in 'ab' for r in perfect()]
        scores = coverage(rows, ['a', 'b'])
        self.assertEqual(scores['same_model_pairs'], 0)
        self.assertEqual(scores['any_model_pairs'], 30)
        self.assertEqual(scores['exact'], 60)

    def test_duplicate(self):
        rows = perfect()
        with self.assertRaises(ValueError):
            summarize(rows + rows[:1])

    def test_termination(self):
        tok = SimpleNamespace(encode=lambda *a, **k: SimpleNamespace(ids=[1]))
        line = 'a\t7\teog\t20\t9\t3332\t1,\t10,'
        self.assertTrue(parse(line, 'a', tok)['eligible'])
        for change in (line.replace('eog','timeout'), line.replace('3332','ff'),
                       line.replace('20','180001')):
            self.assertFalse(parse(change, 'a', tok)['eligible'])
        for change in (line.replace('10,','25,'), line.replace('10,',''),
                       line.replace('eog','length')):
            with self.assertRaises(ValueError):
                parse(change, 'a', tok)


if __name__ == '__main__':
    unittest.main()
