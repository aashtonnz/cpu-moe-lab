"""Replay checks. The full numerical check needs the three archive tensors."""
import unittest,copy
from cycles106 import *
from probe106 import compute


class Audit(unittest.TestCase):
    def test_records(self):
        for name in ['analysis','review']:
            verify(name)
        rows,tok,k=records(d,ref)
        self.assertEqual(len(rows),40)
        meta=json.loads((d/'meta.json').read_text())
        self.assertEqual(meta['files']['anchors.json'],sha(d/'anchors.json'))
        self.assertEqual(k,16)
        for i in range(8):
            self.assertEqual(len({r['prompt'] for r in rows if r['i']==i}),1)
        for r in rows:
            self.assertEqual(r['text'].encode().hex(),r['hex'])
            self.assertTrue(0<r['calls'][0][1]<=256)
        bad=copy.deepcopy(next(r for r in rows if r['m']=='guided'))
        bad['calls'][1][2]+=1
        with self.assertRaises(AssertionError):
            validate(bad,'',tok,k)

    def test_scores(self):
        stats=score(d,ref,h)
        self.assertEqual(stats,json.loads((d/'results.json').read_text()))
        self.assertEqual(cycles(d,ref),json.loads((d/'cycles.json').read_text()))
        for m,g in stats['groups'].items():
            rs=[r for r in stats['rows'] if r['m']==m]
            self.assertEqual(len(rs),8)
            self.assertAlmostEqual(sum(r['end_ms'] for r in rs)/1000,g['seconds'])
            self.assertEqual(g['qualified'],min(r['qualified'] for r in rs))
            self.assertEqual(g['passes'],sum(r['accepted'] for r in rs))
            for r in rs:
                self.assertLessEqual(r['outside']+max(r['training'],r['request']),r['lexical'])
                if r['qualified']:
                    self.assertTrue(r['accepted'] and r['smooth'] and r['stop']=='eog')

    def test_probe(self):
        assert sha(d/'prefix.npy')==json.loads((d/'meta.json').read_text())['files']['prefix.npy']
        p=compute(d,h)
        self.assertEqual(p,json.loads((d/'probe.json').read_text()))
        for segment in ('test','fit'):
            r=p[segment]
            for m in ['guided','zero','wrong']:
                a,b=[r['results'][m+'_'+f] for f in ('prefix','feedback')]
                self.assertEqual(a['by_offset'][0],b['by_offset'][0])
                self.assertEqual(a['complete'],b['complete'])
                self.assertEqual(a['late']['n'],r['windows']*(r['k']//2))
                self.assertEqual(a['all']['hits'],sum(x['hits'] for x in a['by_offset']))

    def test_no_lookahead(self):
        net,k=load(d)
        tok=Tokenizer.from_file(str(ref))
        bank=read(h)['x'].copy()
        # A mock guide only accepts the prompt or the exact preceding block.
        for method in NAMES:
            b=interval(method,k)
            seen=[]
            def fake(text,send):
                self.assertEqual(send,method!='direct')
                seen.append(text)
                return 32,bank[0],b if len(seen)>1 else 7,7+(len(seen)-1)*b,1
            r=write(fake,net,tok,bank,k,0,'source',method,2*b+1)
            ids=[e[0] for e in r['events']]
            self.assertEqual(seen,['source',ids[:b],ids[b:2*b]])

    def test_control(self):
        net,k=load(d)
        x=torch.from_numpy(read(h)['x'][:8].copy())
        self.assertTrue(torch.equal(net.begin(x,0.),net.begin(x.flip(0),0.)))
        self.assertFalse(torch.equal(net.begin(x,1.),net.begin(x.flip(0),1.)))
        self.assertTrue(torch.equal(net.begin(x,1.),net.begin(x.clone(),1.)))

    def test_overlap(self):
        g=set(windows(words('Green blue yellow white red')))
        self.assertEqual(covered(words('blue yellow white'),g),0)
        self.assertEqual(covered(words('green blue yellow white red grey'),g),5)
        self.assertEqual(covered(words('green blue yellow white twice green blue yellow white'),g),8)


if __name__=='__main__':
    d,ref,h=map(Path,sys.argv[1:])
    unittest.main(argv=sys.argv[:1],verbosity=2)
