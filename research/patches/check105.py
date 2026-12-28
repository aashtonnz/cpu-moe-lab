from score105 import *
from bound105 import path,project
import unittest


def compile_parts(parts):
    out=bytearray()
    e=Editor(['Alpha.','Bravo.','Charlie.','Delta.'],out.extend)
    for part in parts:
        e.feed(part)
    return out,e.finish()


class Tests(unittest.TestCase):
    def test_renderer(self):
        # finish appends the tail before the tuple is inspected.
        for parts in ([b'2|Start here.\n3|-'],[b'2',b'|Start',b' here.\n3|-']):
            out,r=compile_parts(parts)
            self.assertEqual(out,b'Alpha. Start here. Delta.')
            self.assertEqual(r['kept'],[1,4])
            self.assertFalse(r['error'])
        self.assertEqual(compile_parts([b'0|New.'])[0],b'New.')
        self.assertEqual(compile_parts([b'1|a\n4|z'])[0],b'a Bravo. Charlie. z')
        raw='1|Café.\n3|A day.'.encode()
        for i in range(len(raw)):
            self.assertEqual(compile_parts([raw[:i],raw[i:]])[0],'Café. Bravo. A day. Delta.'.encode())

    def test_invalid(self):
        for r in [b'',b'0|-',b'1|',b'bad',b'2|a\n1|b',b'1|a\n1|a',b'2|a|b',b'5|x',
                  b'2|a\n0|z',b'0|x\n1|y',b'1|\xff',b'1|-\n2|-\n3|-\n4|-']:
            self.assertTrue(compile_parts([r])[1]['error'],r)
        self.assertEqual(compile_parts([b'2|A.\ninvalid'])[0],b'Alpha. A.')

    def test_overlap(self):
        source=[words('A b c d e.'),words('f g h i.')]
        self.assertEqual(overlap(words('a b C d e f g'),source,4),[True]*5+[False]*2)
        self.assertTrue(ordered(words('X. First one and second one.'),[words('first one'),words('second one')]))
        self.assertFalse(ordered(words('X. First one and second one.'),[words('second one'),words('first one')]))

    def test_oracle(self):
        self.assertEqual(len(path([1,2,3,4,5],[[1,2,3],[3,4,5]])),2)
        self.assertEqual(len(path([1,2,3,4,5],[[1,2,3],[3,4,5]],2)),3)
        self.assertEqual(len(path([1,2,1,2],[],reuse=True)),3)
        self.assertEqual(len(path([1,2,3,4,5],[[1,2,3],[3,4,5]],1)),5)

    def test_recount(self):
        verify('analysis')
        verify('review')
        results=score(d,ref)
        self.assertEqual(results,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(project(d,ref),json.loads((ROOT/'bound.json').read_text()))
        self.assertEqual(len(results['rows']),40)
        for m in ARMS:
            subset=[r for r in results['rows'] if r['m']==m]
            g=results['groups'][m]['all']
            self.assertEqual(len(subset),8)
            self.assertAlmostEqual(g['seconds'],sum(r['end_ms'] for r in subset)/1000)
            self.assertEqual(g['p10_qualified'],min(r['qualified'] for r in subset))
            self.assertEqual(g['p95_first_s'],max(r['first_ms'] for r in subset)/1000)
            self.assertEqual(g['accepted'],sum(r['accepted'] for r in subset))
            for r in subset:
                if r['qualified']:
                    self.assertTrue(r['accepted'] and r['largest']<=8 and r['gap_ms']<=250 and r['later']>0)
                self.assertTrue(r['overlap']['8']<=r['overlap']['4']<=r['overlap']['2']<=r['lexical'])

    def test_keys(self):
        self.assertEqual(len(requests()),8)
        self.assertTrue(all(set(c)=={'brief','update','draft'} for c in requests()))
        for i,c in enumerate(requests()):
            for mode in ('patch','direct'):
                p=body(c,mode)
                self.assertTrue(all(s in p for s in c['draft']+[c['update'],c['brief']]))
                self.assertNotIn(items()[i//2]['keys'][i%2],p)


if __name__=='__main__':
    d,ref=map(Path,sys.argv[1:])
    unittest.main(argv=[sys.argv[0],'-v'])
