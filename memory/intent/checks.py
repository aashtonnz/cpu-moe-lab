"""Offline checks for the ledger, key regressions and stored predictions."""
from pathlib import Path
import sys
import json
import unittest
from trial import METHODS, validate_data,grade,summarize
from replicate import Checked,COMPARISONS
from source_trial import Supported
from post_review import Simulator
from source_check import cite
from read import parse,rule
from ledger import project
from analysis import overlaps

RUN=Path(sys.argv.pop(1)) if len(sys.argv)>1 else Path('stage2-runs/intent')
HERE=Path(__file__).resolve().parent


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked=Checked(RUN)
        cls.supported=Supported(RUN)

    def test_projections(self):
        before=['today','09:00']
        for action,target,after in [('move',['tomorrow','10:00'],['tomorrow','10:00']),
                                    ('keep',['tomorrow','10:00'],before),('cancel',None,None)]:
            for intent in ('fact','request','possible'):
                d=project(before,intent,action,target)
                self.assertEqual(d['confirmed'],after if intent=='fact' else before)
                for field,label in [('pending','request'),('hypothetical','possible')]:
                    self.assertEqual(d[field],dict(action=action,after=after) if intent==label else None)
        self.assertEqual(before,['today','09:00'])

    def test_invalid(self):
        for action,target in [('cancel',['today','01:00']),('move',None),('move',['today','25:00'])]:
            with self.assertRaises(ValueError):
                project(['today','16:00'],'request',action,target)

    def test_request(self):
        self.assertEqual(rule(parse('Do not move Atlas to tomorrow at 13:30.','Atlas')),('request','keep'))
        self.assertEqual(rule(parse('Do I move Atlas to tomorrow at 13:30?','Atlas')),('clarify',None))

    def test_no_longer(self):
        self.assertEqual(rule(parse('Atlas is no longer on the calendar.','Atlas')),('fact','cancel'))

    def test_incidental(self):
        c=parse('Management has signed off on the decision to cancel Echofern.','Echofern')
        self.assertEqual(c['cues']['cancel']['text'],'off')
        self.assertEqual(cite(c,'cancel')['text'],'cancel')
        c=parse('Management has signed off on the decision to keep Echofern as planned.','Echofern')
        self.assertIsNone(cite(c,'cancel'))
        self.assertEqual(cite(c,'keep')['text'],'keep')
        c=parse('Petunia is now confirmed for the new time of tomorrow at 20:43.','Petunia')
        self.assertEqual(cite(c,'move')['text'],'new time')

    def test_information(self):
        for s in ['I need a list of reasons to cancel Caspian.','Please explain how to remove Caspian.']:
            d=self.supported.predict(s,'Caspian',['today','13:15'],'separate')
            self.assertEqual(d['intent'],'clarify')
            self.assertEqual(d['state']['confirmed'],['today','13:15'])

    def test_contrast(self):
        for text,intent in [('Cancel Atlas.','request'),('Atlas was cancelled.','fact'),
                            ('I might cancel Atlas.','possible')]:
            d=self.supported.predict(text,'Atlas',['today','10:00'],'separate')
            self.assertEqual((d['intent'],d['action']),(intent,'cancel'))

    def test_report_scope(self):
        net=Simulator(RUN)
        for s in ['The motion to cancel Atlas was defeated.','I was going to cancel Atlas.']:
            self.assertEqual(self.supported.predict(s,'Atlas',['today','10:00'],'separate')['state']['confirmed'],None)
            d=net.predict(s,'Atlas',['today','10:00'],'separate')
            self.assertEqual(d['intent'],'clarify')
            self.assertEqual(d['state']['confirmed'],['today','10:00'])
        d=net.predict('Atlas was cancelled.','Atlas',['today','10:00'],'separate')
        self.assertIsNone(d['state']['confirmed'])

    def test_delivery(self):
        self.replay('delivery','replication.json',Simulator(RUN),['separate'])

    def test_overlap(self):
        self.assertEqual(overlaps(RUN),json.loads((HERE/'overlap.json').read_text()))

    def replay(self,folder,source,reader,modes):
        groups=json.loads((HERE/source).read_text())
        validate_data(groups)
        cases=[(g,r) for g in groups for r in g['items']]
        root=RUN/folder
        summary=json.loads((root/'summary.json').read_text())
        for mode in modes:
            rows=json.loads((root/(mode+'.json')).read_text())
            for row,(g,item) in zip(rows,cases,strict=True):
                for key in ['title','group','original','target']:
                    self.assertEqual(row[key],g[key])
                for key in item:
                    self.assertEqual(row[key],item[key])
                now=reader.predict(item['text'],g['title'],g['original'],mode)
                self.assertEqual(row['result'],now,(folder,mode,item))
                for k,v in grade(g,item,now).items():
                    self.assertEqual(row[k],v)
                for key in ['evidence','commitment']:
                    if key in now:
                        span=now[key]
                        self.assertEqual(now['parsed']['text'][span['start']:span['end']],span['text'])
            self.assertEqual(summarize(rows),summary[mode])

    def test_initial(self):
        self.replay('raw','independent.json',self.checked.reader,METHODS)

    def test_replication(self):
        self.replay('replication','replication.json',self.checked,COMPARISONS)

    def test_additional(self):
        self.replay('source','replication.json',self.supported,['words','separate','agreement'])


if __name__=='__main__':
    unittest.main()
