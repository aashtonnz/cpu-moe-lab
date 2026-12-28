"""Offline checks including exact comparisons with the archived predictions."""
import sys
import json
from pathlib import Path
import unittest
from schedule import decide, predict, Reader, Clarify, minutes
from score import grade, validate, methods, summarize

HERE=Path(__file__).resolve().parent
RUN=Path(sys.argv.pop(1)) if len(sys.argv)>1 else Path('stage2-runs/meetings')
MEETING=['set','atlas','today','09:00']


class Calendar(unittest.TestCase):
    def test_edges(self):
        for minute in range(1411):
            t=f'{minute//60:02d}:{minute%60:02d}'
            ref='BUSY' if set(range(minute,minute+30)).intersection(range(540,570)) else 'FREE'
            self.assertEqual(decide([MEETING],['free','today',t])['answer'],ref)

    def test_move(self):
        transcript=[MEETING,['set','atlas','tomorrow','10:00']]
        self.assertEqual(decide(transcript,['when','atlas','today'])['answer'],'UNKNOWN')
        self.assertEqual(decide(transcript,['when','atlas','tomorrow'])['support'],[2])
        self.assertEqual(decide(transcript,['free','today','09:00'])['answer'],'FREE')

    def test_cancel(self):
        transcript=[MEETING,['set','delta','today','09:20']]
        self.assertEqual(decide(transcript,['free','today','09:10'])['support'],[1,2])
        transcript.append(['cancel','atlas'])
        self.assertEqual(decide(transcript,['free','today','09:10'])['support'],[2])
        with self.assertRaises(Clarify):
            decide(transcript+[['cancel','atlas']],['free','today','09:10'])

    def test_time(self):
        for t in ['9:00','23:31','24:00','12:60','01:9','00:05pm']:
            with self.assertRaises(Clarify):
                minutes(t)

    def test_scoring(self):
        r=dict(expected='BUSY',events=[MEETING],query=['free','today','09:15'])
        self.assertTrue(grade(r,dict(answer='FREE'))['false_free'])
        self.assertFalse(grade(r,dict(answer='BUSY'))['verified'])
        self.assertFalse(grade(r,dict(answer='CLARIFY'))['wrong'])

    def test_development(self):
        for net in [None,Reader(RUN/'large-warm'),Reader(RUN/'large-scratch')]:
            for q,answer in [('When is Atlas today?','09:00'),('Am I free at 09:20 today?','BUSY'),
                             ('Am I free today at 09:30?','FREE')]:
                result=predict('Schedule Atlas at 09:00 today.',q,net)
                self.assertEqual(result['answer'],answer)
            for s in ['Schedule Atlas at 09:00 today if approved.',
                      'Schedule Atlas at 09:00 or 10:00 today.',
                      'Do not schedule Atlas at 09:00 today.']:
                self.assertEqual(predict(s,'When is Atlas today?',net)['answer'],'CLARIFY')

    @unittest.skipUnless((RUN/'raw/summary.json').exists(),'Requires archived predictions')
    def test_replay(self):
        cases=json.loads((HERE/'independent.json').read_text())
        validate(cases)
        summary=json.loads((RUN/'raw/summary.json').read_text())
        for name,fn in methods(RUN):
            rows=json.loads((RUN/'raw'/(name+'.json')).read_text())
            for case,r in zip(cases,rows,strict=True):
                self.assertEqual({k:r[k] for k in case},case)
                d=fn(r['rules'],r['question'])
                self.assertEqual(json.loads(json.dumps(d)),r['result'])
                for k,v in grade(case,d).items():
                    self.assertEqual(v,r[k])
                for c in d.get('parsed',[]):
                    for w in c.get('spans',[]):
                        self.assertEqual(c['text'][w['start']:w['end']],w['word'])
            self.assertEqual(summarize(rows),summary[name])


if __name__=='__main__':
    unittest.main()
