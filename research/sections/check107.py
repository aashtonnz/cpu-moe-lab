"""Replay the evidence, including tests for the case of silent or slow sections."""
import copy,unittest
from score107 import *


class Tests(unittest.TestCase):
    def test_order(self):
        client=Ordered(3,4)
        self.assertEqual(client.add([(0,1,b'A'),(1,2,b'B'),(2,3,b'C')]),1)
        self.assertEqual(client.add([(0,4,b'!'),(1,-1,b''),(2,5,b'!')]),1)
        self.assertEqual(client.visible,b'A!')
        self.assertEqual(client.add([(0,-1,b''),(2,-1,b'')]),7)
        self.assertEqual(client.visible,b'A!\n\nB\n\nC!')
        self.assertEqual(client.front,3)

    def test_empty(self):
        c=Ordered(3,2)
        self.assertFalse(c.add([(0,-1,b''),(1,1,b''),(2,3,b'C')]))
        self.assertEqual(c.add([(1,-1,b''),(2,4,b'D')]),2)
        self.assertEqual(c.status,['eog','eog','cap'])
        self.assertEqual(c.visible,b'CD')
        with self.assertRaises(AssertionError):
            c.add([(2,5,b'E')])

    def test_bound(self):
        ms=1_000_000
        self.assertEqual(delivery_bound([10*ms,15*ms,80*ms],81*ms),(60,61))
        self.assertEqual(delivery_bound([50*ms]*5,52*ms),(50,50))
        self.assertEqual(delivery_bound([],52*ms),(None,None))

    def test_controls(self):
        control=json.loads((d/'control.json').read_text())
        tok=Tokenizer.from_file(str(ref))
        self.assertEqual(len(calibration(d,tok)),5)
        bad=copy.deepcopy(control[1])
        bad['events'][-1][1]+=1
        with self.assertRaises(AssertionError):
            check(bad,tok)
        bad=copy.deepcopy(control[1])
        bad['rounds'][0][1]=bad['rounds'][0][1].replace('0:','1:',1)
        with self.assertRaises(AssertionError):
            check(bad,tok)

    def test_inputs(self):
        for i,q in enumerate(requests()):
            p=prompts(q,'batch')
            self.assertEqual(p,prompts(q,'serial'))
            self.assertEqual(len(set(p)),4)
            self.assertTrue(all(q.encode() in v for v in p))
            for m in ARMS:
                for text in prompts(q,m):
                    self.assertNotIn(' '.join(items()[i//2]['answers'][i%2]).encode(),text)

    def test_fixed_history(self):
        from compare107 import summarize
        rows=summarize(d,ref,d/'replay.json')
        self.assertEqual(rows,json.loads((ROOT/'comparison.json').read_text()))
        stats=json.loads((ROOT/'results.json').read_text())
        for a,b in zip(rows,stats['comparison'],strict=True):
            self.assertEqual(a['i'],b['i'])
            self.assertEqual([v['lane'] for v in a['changes']],[j for j,match in enumerate(b['tokens']) if not match])
            self.assertEqual(a['serial_different'],0)
            for x in a['changes']:
                self.assertTrue(x['reproduced'])
                self.assertGreaterEqual(x['serial_margin'],0)
                self.assertLessEqual(x['batch_margin'],0)

    def test_recount(self):
        for name in ('analysis','review'):
            verify(name)
        result=score(d,ref)
        self.assertEqual(result,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(len(result['rows']),24)
        for m,g in result['groups'].items():
            rows=[r for r in result['rows'] if r['m']==m]
            self.assertEqual(len(rows),6)
            self.assertEqual(g['accepted'],sum(r['accepted'] for r in rows))
            self.assertEqual(g['p10'],min(r['qualified'] for r in rows))
            self.assertEqual(g['seconds'],sum(r['end_ms'] for r in rows)/1000)
            self.assertEqual(g['whole'],g['visible']/g['seconds'])
            for r in rows:
                self.assertLessEqual(r['backlog'],r['held'])
                self.assertLessEqual(r['held'],r['native'])
                if m!='batch':
                    self.assertEqual(r['held'],0)
                if r['qualified']:
                    self.assertTrue(r['accepted'] and r['smooth'] and r['largest']<=8 and r['gap_ms']<=250)


if __name__=='__main__':
    d,ref=map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
