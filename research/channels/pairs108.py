"""Regenerate only missing profile observations. Require matching choices and overlapping activations."""
import fit108
from audit108 import *
def collect(d,model,aux):
    assert sha(model)==SMALL
    rows=records(d)
    fit108.EXE=Path('build-stage2/out/pairs108')
    qs=questions()
    checks=[]
    with server(model,'profile',aux/'pairs.bin',aux/'pairs.log') as p:
        ask(p,-1,'Name a tree that grows in Europe.',10)
        for i in jobs()[1]:
            r=rows['profile',i]
            s=ask(p,i,qs[i],r['cap'])
            for name in ['prompt','digest','steps','hex','stop']:
                assert r[name]==s[name]
            assert [v[:2] for v in r['events']]==[v[:2] for v in s['events']]
            checks.append(dict(i=i,steps=s['steps'],ids=[v[0] for v in s['events']]))
    fmt=[('i','<i4'),('j','<i4'),('x','<f4',(L,W))]
    def read(p):
        return {(int(r['i']),int(r['j'])):r['x'] for r in np.fromfile(aux/p,dtype=fmt)}
    assert sha(aux/'sample.bin')==json.loads((d/'meta.json').read_text())['files']['sample.bin']
    old,new=read('sample.bin'),read('pairs.bin')
    overlap=sorted(old.keys()&new.keys())
    for key in overlap:
        assert np.array_equal(old[key],new[key]),key
    data=dict(binary=sha(fit108.EXE),pairs=sha(aux/'pairs.bin'),original=sha(aux/'sample.bin'),
              matched=overlap,added=sorted(new.keys()-old.keys()),checks=checks)
    (aux/'paired.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(len(overlap),len(new),len(checks))

if __name__=='__main__':
    collect(*map(Path,sys.argv[1:]))
