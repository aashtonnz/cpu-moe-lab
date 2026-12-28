from pathlib import Path
import unittest
import sys
import json
from read100 import ROOT,sha,spans,parse,decide,verify,choice,direct
from score100 import score,ARMS
from order100 import compare


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=score(web,d)
        cls.flip=compare(d)

    def test_recount(self):
        self.assertEqual(self.data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(self.flip,json.loads((ROOT/'order.json').read_text()))

    def test_manifests(self):
        for name in ('lock.sha256','flip.sha256'):
            for line in (ROOT/name).read_text().splitlines():
                expected,path=line.split()
                self.assertEqual(sha(ROOT.parents[1]/path),expected)

    def test_tasks(self):
        ts=self.data['inputs']
        self.assertEqual(len(ts),32)
        for i in range(0,len(ts),2):
            a,b=ts[i:i+2]
            self.assertEqual(a['request'],b['request'])
            self.assertNotEqual(a['source'],b['source'])
            self.assertNotEqual(a['key'],b['key'])
        for t in ts:
            name,roles=parse(t['request'])
            self.assertIn(name,t['source'])
            self.assertEqual(len(set(roles)),2)
            self.assertTrue(all(v is None or v in t['source'] for v in t['key']))
        self.assertEqual(sum(None in t['key'] for t in ts),4)

    def test_spans(self):
        text='The Palm House in Neven is run by Blue Gum. Blue Gum owns it.'
        opts=spans('Palm House',text)
        self.assertEqual([x['value'] for x in opts],[None,'Neven','Blue Gum'])
        self.assertEqual(len(opts[-1]['offsets']),2)
        self.assertEqual(spans('Rye','Rye is closed.'),[dict(value=None,offsets=[])])
        for x,y in opts[-1]['offsets']:
            self.assertEqual(text[x:y],'Blue Gum')

    def test_selection(self):
        self.assertEqual(verify([[.799],[.8]]),[0,1])
        self.assertEqual(verify([[.9,.85],[.2,.99]]),[0,2])
        self.assertEqual(verify([[],[]]),[0,0])
        self.assertEqual(decide([[1,1,1],[0,3,5]]),[0,2])

    def test_accounting(self):
        for m in ARMS:
            g=self.data['groups'][m]['all']
            rows=[r for r in self.data['rows'] if r['arm']==m]
            self.assertEqual(len(rows),32)
            self.assertEqual(g['passed'],sum(r['code']=='+' and r.get('stop')!='cap' for r in rows))
            self.assertEqual(g['pairs'],16-len({r['i']//2 for r in rows if not r['passed']}))
            self.assertAlmostEqual(g['seconds'],sum(r['ms'] for r in rows)/1000,places=5)
            if 'fields' in g:
                self.assertEqual(g['fields']+g['false_known']+g['false_unknown']+g['wrong_name'],64)
                self.assertEqual(g['both']+len(g['swapped']),sum(
                    set(r['values'])==set(self.data['inputs'][r['i']]['key']) for r in rows))
            if m in ('L','Q'):
                self.assertEqual(g['both'],self.flip['groups'][m]['original'])

    def test_abstention(self):
        for r in self.data['rows']:
            if r['arm']!='judge':
                continue
            for scores,pick in zip(r['scores'],r['picks']):
                s=sorted(scores,reverse=True)
                eligible=bool(s) and s[0]>=.80 and (len(s)<2 or s[0]-s[1]>=.15)
                self.assertEqual(pick>0,eligible)
                if pick:
                    self.assertEqual(scores[pick-1],s[0])


if __name__=='__main__':
    web,d=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
