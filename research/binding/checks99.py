import json
import sys
import unittest
from pathlib import Path
from audit99 import audit
from sensitivity99 import analyse
from data99 import ROOT,read
from learn99 import align,bind,train,write
from score99 import ARMS,score


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=score(folder,d,ref)
        cls.model=train(read(folder,'train'))

    def test_recount(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(audit(folder),json.loads((ROOT/'coverage.json').read_text()))

    def test_sensitivity(self):
        change=analyse(self.data)
        self.assertEqual(change,json.loads((ROOT/'sensitivity.json').read_text()))
        for m in ARMS:
            expected=self.data['groups'][m]['all']['pass_count']
            self.assertEqual(change['original'][m]['total'],expected)
            extra=sum(r['m']==m and 'same sentence form' in r['note'] for r in self.data['rows'])
            self.assertEqual(change['allow_repetition'][m]['total'],expected+extra)

    def test_cases(self):
        inputs=self.data['inputs']
        self.assertEqual(len(inputs),36)
        for i in range(0,24,2):
            self.assertNotEqual(inputs[i]['facts'],inputs[i+1]['facts'])
            if i<8:
                a,_,b=inputs[i]['facts'][0]
                x,_,y=inputs[i+1]['facts'][0]
                self.assertEqual((a,b),(y,x))
            if 16<=i<24:
                self.assertTrue(any(b is None for a,p,b in inputs[i+1]['facts']))
        cats={r['category'] for r in read(folder,'train')}
        self.assertTrue(all(r['source'].split('/')[1] not in cats for r in inputs[24:]))

    def test_summary(self):
        for m in ARMS:
            group=self.data['groups'][m]
            rows=[r for r in self.data['rows'] if r['m']==m]
            self.assertEqual(len(rows),36)
            bad={r['i']//2 for r in rows if r['i']<24 and not r['passed']}
            self.assertEqual(group['pairs'],12-len(bad))
            self.assertEqual(group['all']['pass_count'],sum(r['passed'] for r in rows))
            self.assertEqual(group['all']['faithful'],sum(r['code'] in ('+','P') for r in rows))
            self.assertEqual(group['all']['n'],sum(group[t]['n'] for t in ('roles','value','missing','public')))

    def test_alignment(self):
        self.assertEqual(align('Yul','Kai','Kai owns Yul.'),'# owns @')
        self.assertIsNone(align('Hill','Hills','Hill borders Hills.'))
        self.assertIsNone(align('Art','Place','Arthur lives in Place.'))
        self.assertEqual(bind('# owns @','A#','label','B@'),'B@ owns A#')

    def test_binding(self):
        for task in self.data['inputs']:
            fs=task['facts']
            text,choices=write(self.model,fs)
            self.assertEqual(sorted(c[0] for c in choices),list(range(len(fs))))
            for a,p,b in fs:
                for s in [a,b or 'unknown']:
                    self.assertIn(s.lower(),text.lower())
        for a in ['New Name','Museum','G3']:
            x,_=write(self.model,[[a,'owner','Cedar']])
            y,_=write(self.model,[['Cedar','owner',a]])
            self.assertNotEqual(x,y)


if __name__=='__main__':
    folder,d,ref=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
