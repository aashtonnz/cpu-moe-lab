"""Offline verification using the supplied weights, scores and test data."""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from local import Local, MODES
from phrases import HERE,generate
from interpret import parse,predict,warning,Clarify
from trial import validate,grade,summarize,METHODS

RUN=Path(sys.argv.pop(1)) if len(sys.argv)>1 else Path('stage2-runs/meaning')


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.net=Local(RUN)

    def test_normalization(self):
        a=parse('Book April today at 13:00',False)
        b=parse('Book June tomorrow at 14:10',False)
        self.assertEqual(a['normalized'],b['normalized'])
        self.assertNotEqual(a['record'],b['record'])
        self.assertEqual(a['record'],['set','april','today','13:00'])

    def test_structural(self):
        for text in ('Book Aurora at 10:00 or 11:00 today','Book Aurora tomorrow today at 13:00',
                     'Schedule at 15:14 tomorrow','Set June and April today at 13:00'):
            with self.assertRaises(Clarify):
                parse(text,False)

    def test_negation(self):
        for text in ['Do not book Vega today at 09:00','Cancel Vega if approved','Never cancel Vega']:
            self.assertTrue(warning(parse(text,False)))

    def test_decision(self):
        r='Book Mars at 08:00 today.'
        for q,answer in [('Am I free at 08:29 today?','BUSY'),('Am I free at 08:30 today?','FREE')]:
            self.assertEqual(self.net.run(r,q,'known')['answer'],answer)
        self.assertEqual(self.net.run(r+' Cancel Mars.','When is Mars today?','known')['answer'],'UNKNOWN')

    def test_database(self):
        for k,pos,neg in generate():
            self.assertEqual(hashlib.sha256('\n'.join(pos+neg).encode()).hexdigest(),self.net.model.data[k]['digest'])
            self.assertFalse(set(self.net.bank[k]['words'])&set(self.net.bank[k]['deny']))
            self.assertEqual(len(self.net.bank[k]['labels']),len(self.net.matrix[k]))

    def test_regressions(self):
        data=json.loads((HERE/'independent.json').read_text())
        for row in data:
            if row['variant']=='unsupported' and row['group'] in [12,15,23]:
                self.assertNotEqual(self.net.run(row['rules'],row['question'],'guarded_context')['answer'],'CLARIFY')
                self.assertEqual(self.net.run(row['rules'],row['question'],'neighbors')['answer'],'CLARIFY')

    def test_grader(self):
        self.assertTrue(grade({'expected':'CLARIFY'},{'answer':'FREE'})['false_free'])
        self.assertFalse(grade({'expected':'UNKNOWN','events':[],'query':['when','mars','today']},
                               {'answer':'UNKNOWN'})['verified'])

    def replay(self,source,folder,modes):
        data=json.loads((HERE/source).read_text())
        validate(data)
        summary=json.loads((RUN/folder/'summary.json').read_text())
        for k in modes:
            rows=json.loads((RUN/folder/(k+'.json')).read_text())
            for r,x in zip(rows,data,strict=True):
                self.assertEqual(x,{field:r[field] for field in x})
                args=r['rules'],r['question']
                result=(predict(*args,self.net.model,k) if folder=='raw' else self.net.run(*args,k))
                self.assertEqual(result,r['result'],(k,r['group'],r['variant']))
                for key,value in grade(x,result).items():
                    self.assertEqual(value,r[key])
                if k!='previous':
                    for c in result['parsed']:
                        for s in c['spans']:
                            self.assertEqual(c['text'][s['start']:s['end']],s['text'])
            self.assertEqual(summarize(rows),summary[k])

    def test_first(self):
        self.replay('independent.json','raw',METHODS)

    def test_second(self):
        self.replay('second.json','second',MODES)


if __name__=='__main__':
    unittest.main()
