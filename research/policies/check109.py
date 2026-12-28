"""Standard-library tests. Optional Qwen tokenizer validates all saved model tokens."""
import tempfile,unittest,collections
from score109 import *
import large109

class Language(unittest.TestCase):
    def test_boundaries(self):
        for bad in ['', ' ', 'A&&B', 'AB', '!(E','A) | C','A @ B','TRUE','A and B',
                    'A;B','((A)','A->E','A\x00','A||B','A &','A!','a','2','A\nB',
                    '('*25+'A'+')'*25, ' '*240+'A','A#B',None]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                parse(bad)
        for x in ['00010x','02000','?01',10001]:
            with self.assertRaises(ValueError):
                verdict(0,x)
        self.assertEqual(verdict(parse('A | !A'),'?????'),'Y')
        self.assertEqual(verdict(parse('C & !C'),'?????'),'N')
        self.assertEqual(verdict(parse('C & A'),'??1??'),'U')
        self.assertEqual(verdict(None,'?10??'),'INVALID')

    def test_precedence(self):
        forms={'!A&B|C':lambda a,b,c,d,e:(not a and b) or c,
               '!(A & B) | C & !!D & E':lambda a,b,c,d,e:not(a and b) or (c and d and e),
               '!(A | B) & C & (D | !E)':lambda a,b,c,d,e:not (a or b) and c and (d or not e)}
        for text,fn in forms.items():
            table=parse(text)
            for case in SPACE:
                results={fn(*(x=='1' for x in w)) for w in WORLDS if all(c in (v,'?') for c,v in zip(case,w))}
                self.assertEqual(verdict(table,case),'U' if len(results)>1 else 'Y' if True in results else 'N')

    def test_storage(self):
        with tempfile.TemporaryDirectory() as name:
            def get(p):
                return dict(hex='41',stop='end')
            a=Memory(name,'model')
            y,call,k=a.lookup('alpha','10000',get)
            self.assertEqual(y,'Y')
            b=Memory(name,'model')
            self.assertEqual(b.lookup('alpha','00000',self.fail),('N',None,k))
            self.assertNotEqual(b.lookup('beta','00000',get)[2],k)
            self.assertNotEqual(Memory(name,'different').lookup('alpha','00000',get)[2],k)
            self.assertEqual(a.lookup('bad','10000',lambda p:dict(hex='41',stop='cap'))[0],'INVALID')
            self.assertEqual(a.lookup('bad','10000',self.fail)[0],'INVALID')
            self.assertEqual(a.lookup('binary','10000',lambda p:dict(hex='ff',stop='end'))[0],'INVALID')

    def test_design(self):
        for i,d in enumerate(docs()):
            xs=d['cases']
            self.assertEqual(len(set(xs)),8)
            self.assertTrue(any(expected(i,0,x)!=expected(i,1,x) for x in xs))
            self.assertTrue(any(sum(a!=b for a,b in zip(x,y))==1 and '?' not in x+y and
                expected(i,v,x)!=expected(i,v,y) for x in xs for y in xs for v in (0,1)))
            for v in (0,1):
                self.assertIn('U',[expected(i,v,x) for x in xs])
                self.assertTrue(any('?' in x and expected(i,v,x)!='U' for x in xs))

class Experiment(unittest.TestCase):
    def setUp(self):
        self.meta,self.events,self.entries=read(folder)
        self.results=score(folder)
    def test_live(self):
        out=self.results
        self.assertEqual(out,json.loads((folder/'results.json').read_text()))
        for m in METHODS:
            data=[r for (*_,arm),r in self.events.items() if arm==m]
            self.assertEqual(len(data),96)
            self.assertEqual(sum(r['answer']==expected(r['i'],r['v'],r['case']) for r in data),out['overall'][m]['live'][0])
            for k,v in enumerate(out['costs'],1):
                self.assertEqual(v[m],sum(r['ns'] for r in data if r['c']<k)/1e9)
            self.assertEqual(sum(bool(r['call']) for r in data),96 if m=='direct' else 12)
        self.assertEqual(out['fixes']-out['losses'],out['overall']['reuse']['live'][0]-out['overall']['direct']['live'][0])

    def test_worlds(self):
        for item in self.results['versions']:
            key=self.events[item['i'],item['v'],0,'reuse']['key']
            t=self.entries[key]['table']
            missed=[]
            for x in SPACE:
                if t is None:
                    missed.append(x)
                    continue
                bits={bool(t>>k&1) for k,w in enumerate(WORLDS) if all(a==b or b=='?' for a,b in zip(w,x))}
                actual='U' if len(bits)>1 else 'Y' if True in bits else 'N'
                if actual!=expected(item['i'],item['v'],x):
                    missed.append(x)
            self.assertEqual(item['all_errors'],missed)
            self.assertEqual(item['complete_errors'],[x for x in missed if '?' not in x])

    def test_tokenizer(self):
        if not tokenizer:
            self.skipTest('Reference tokenizer omitted')
        from tokenizers import Tokenizer
        self.assertEqual(sha(tokenizer),'aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4')
        tok=Tokenizer.from_file(str(tokenizer))
        items=docs()
        for (i,v,c,m),r in self.events.items():
            a=r['call']
            if not a:
                continue
            policy=intro(items[i],v)
            prompt=direct_prompt(policy,r['case']) if m=='direct' else compile_prompt(policy)
            self.assertEqual(tok.encode(prompt.decode(),add_special_tokens=False).ids,a['ids'])
            self.assertEqual(tok.decode(a['tokens'],skip_special_tokens=True).encode().hex(),a['hex'])

if __name__=='__main__':
    folder=Path(sys.argv[1])
    if json.loads((folder/'meta.json').read_text())['model']==large109.LARGE:
        large109.select()
    tokenizer=Path(sys.argv[2]) if len(sys.argv)>2 else None
    unittest.main(argv=sys.argv[:1],verbosity=2)
