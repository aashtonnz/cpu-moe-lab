"""Check the original run, including optional full numerical replay from archive."""
import unittest,copy
from score108 import *
from energy108 import selection,compute
from detail108 import details
from restore108 import rebuild


class Tests(unittest.TestCase):
    def test_manifests(self):
        for name in ('fit','design','lock','analysis','review','pace'):
            verify(name)
        before=(ROOT/'initial-analysis.sha256').read_text().splitlines()
        after=(ROOT/'analysis.sha256').read_text().splitlines()
        self.assertEqual([i for i in range(len(before)) if before[i]!=after[i]],[1])

    def test_stream(self):
        raw=records(d)
        self.assertEqual(len(raw),128)
        for i,q in enumerate(questions()):
            self.assertEqual(raw['profile',i]['hex'],raw['dense',i]['hex'])
            self.assertEqual(raw['masked',i]['hex'],raw['p25',i]['hex'])
            for m in ['prompt','current']:
                a,b=raw[m,i],raw['dense',i]
                self.assertEqual(a['events'][0][0],b['events'][0][0])
        bad=copy.deepcopy(raw['dense',0])
        bad['events'][0][2]=bad['end_ns']+1
        with self.assertRaises(AssertionError):
            check(bad,questions()[0])

    def test_mask(self):
        order=np.array(json.loads((d/'fit.json').read_text())['order'])
        for pct in [25,50,75]:
            kept=mask(order,pct).reshape(L,W//G,G)
            self.assertTrue(np.all(kept==kept[:,:,:1]))
            self.assertTrue(np.all(kept.sum((1,2))==W*pct//100))
        np.testing.assert_array_equal(selection(np.array([[0.,1.,2.,1.]]),2),[[False,True,True,False]])

    def test_budget(self):
        fit=json.loads((d/'fit.json').read_text())
        weights=json.loads((d/'weights.json').read_text())
        for pct,m in fit['models'].items():
            self.assertEqual(m['total'],m['ffn']+m['other'])
            self.assertEqual(m['remain'],weights[pct]['bytes_verified'])
            self.assertEqual(m['ffn'],3*16*6912*1536*18//32)
            self.assertEqual(m['remain'],m['other']+m['ffn']*int(pct)//100)

    def test_quality(self):
        data=score(d,ref)
        self.assertEqual(data,json.loads((ROOT/'results.json').read_text()))
        self.assertEqual(details(),json.loads((ROOT/'diagnostic.json').read_text()))
        for m,g in data['groups'].items():
            rs=[r for r in data['rows'] if r['m']==m]
            self.assertEqual(g['accepted'],sum(r['accepted'] for r in rs))
            self.assertEqual(g['p10'],min(r['qualified'] for r in rs if r['write']))
            self.assertTrue(all(r['valid'] for r in rs))
            for r in rs:
                if r['qualified']:
                    self.assertTrue(r['accepted'] and r['smooth'] and r['write'])
        self.assertEqual(len(data['match']['masked']['identical']),16)
        self.assertEqual(len(data['match']['profile']['identical']),16)

    def test_activity(self):
        energy=json.loads((ROOT/'energy.json').read_text())
        for pct,record in energy.items():
            self.assertEqual(record['positions'],len(record['observations']))
            for obs in record['observations']:
                for name in ['prompt','fixed','aligned','previous']:
                    self.assertLessEqual(obs[name],obs['current']+1e-9)
                self.assertGreaterEqual(obs['aligned'],obs['fixed']-1e-9)
        for k in ['fixed','prompt','previous','aligned','current']:
            x=[record['means'][k] for record in energy.values()]
            self.assertEqual(x,sorted(x))

    def test_archive(self):
        if aux is None:
            self.skipTest('Channel trace folder omitted')
        self.assertEqual(compute(d,aux),json.loads((ROOT/'energy.json').read_text()))
        rebuild(d,aux)


if __name__=='__main__':
    d,ref=map(Path,sys.argv[1:3])
    aux=Path(sys.argv[3]) if len(sys.argv)>3 else None
    unittest.main(argv=sys.argv[:1],verbosity=2)
