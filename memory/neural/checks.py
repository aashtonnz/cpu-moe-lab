"""Offline tests for the live reader. Usage: python memory/neural/checks.py MODEL_DIR"""
from pathlib import Path
import json
import numpy as np
import sys
import unittest

from reader import Reader, Clarify, decode, tokens
from evaluate import gold, score, summarize
from diverse import generate

folder = Path(sys.argv.pop(1)) if len(sys.argv)>1 else Path('stage2-runs/neural/v2')


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net = Reader(folder)

    def test_export(self):
        meta = json.loads((folder/'model.json').read_text())
        words, _, _ = next(generate(meta['validation_seed'], meta['validation_examples']))
        roles, op = self.net.logits(words)
        np.testing.assert_allclose(np.concatenate((roles[0],op)),
                                   meta['validation_first_logits'], atol=1e-5, rtol=1e-5)

    def test_second_replay(self):
        here = Path(__file__).resolve().parent
        rows = json.loads((here/'second.json').read_text())
        reference = json.loads((here/'second-summary.json').read_text())['neural']
        for row in rows:
            result = self.net.predict(row['rules'],row['question'])
            row['neural'] = dict(**result, **score(row,result,gold(row)), us=0)
        summary = summarize(rows,'neural')
        for key in reference:
            if not key.endswith('_us'):
                self.assertEqual(summary[key],reference[key],key)

    def test_condition(self):
        for statement in ('Default to Oslo if approved.', 'Use Oslo by default if approved.',
                          'Send books to Oslo when approved.', 'Send books to Oslo unless late.'):
            with self.subTest(statement=statement):
                d=self.net.predict(statement, 'Where should books go today?')
                self.assertEqual(d['answer'],'CLARIFY')

    def test_return_collision(self):
        d=self.net.predict('Use Oslo for returns. Send return to Delft.', 'Where should returns go today?')
        self.assertIn(d['answer'], ('Oslo','CLARIFY'))

    def test_malformed(self):
        for s in ('', '...','A'*5000, 'Send books to Oslo. Do not cancel the rule.',
                  'Send salt to Oslo or Riga.', 'Send salt to Oslo. Cancel it.',
                  'Send it to Oslo.', 'Default to Oslo. Never route salt to Oslo.'):
            with self.subTest(s=s):
                self.assertEqual(self.net.predict(s,'Where should salt go tomorrow?')['answer'],'CLARIFY')

    def test_wrong_type(self):
        d=self.net.predict('Where should salt go today?', 'Send salt to Lima.')
        self.assertEqual(d['answer'],'CLARIFY')

    def test_read(self):
        d=self.net.predict('Send seeds to Luma. Today only, send seeds to Rota.', 'Where should seeds go tomorrow?')
        self.assertEqual(d['answer'],'Luma')
        self.assertEqual(d['support'],(1,))
        self.assertEqual(d['trace'],('selected','outside day'))
        for clause in d['sources']+[d['query']]:
            for w in clause['words']:
                self.assertEqual(clause['text'][w['start']:w['end']],w['word'])

    def test_unresolved_modifiers(self):
        for rule in ('Route books to Oslo this evening.', 'Use Oslo by default on request.',
                     'Use Oslo by default on receipt of permission.',
                     'Use Oslo by default temporarily.',
                     'Send books to Oslo for now.', 'Send books to Oslo as needed.',
                     'Use Oslo by default for one day.'):
            with self.subTest(rule=rule):
                self.assertEqual(self.net.predict(rule, 'Where should books go tomorrow?')['answer'],'CLARIFY')
        history='Default to Riga. Send books to Oslo. Send pens to Rome.'
        for tags in ('the latter','books as well as pens','an item marked books as well as pens'):
            with self.subTest(tags=tags):
                self.assertEqual(self.net.predict(history, f'Where should {tags} go tomorrow?')['answer'],'CLARIFY')
        self.assertEqual(self.net.predict(history, 'Where should books and pens go tomorrow?')['answer'],'UNKNOWN')

    def test_fallback_exception(self):
        d=self.net.predict('If no rule matches use Oslo.', 'Where should books go today?')
        self.assertEqual(d['answer'],'Oslo')

    def test_length(self):
        with self.assertRaises(Clarify):
            tokens('today '*29)

    def test_integrity(self):
        import tempfile,shutil
        with tempfile.TemporaryDirectory() as dst:
            shutil.copy(folder/'model.json',dst)
            (Path(dst)/'reader.npz').write_bytes(b'broken')
            with self.assertRaises(ValueError):
                Reader(dst)

    def test_false_answer(self):
        result=score({'expected':'CLARIFY'}, {'answer':'Lima'}, None)
        self.assertTrue(result['wrong_name'])
        self.assertFalse(result['correct'])


if __name__ == '__main__':
    unittest.main()
