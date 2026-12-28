"""Losslessly reconstruct the original diagnostic stream, sharing common records."""
from audit108 import *
FMT=[('i','<i4'),('j','<i4'),('x','<f4',(L,W))]

def index(f):
    records_=np.fromfile(f,dtype=FMT)
    assert len(records_)*records_.itemsize==f.stat().st_size
    out={(int(r['i']),int(r['j'])):r.tobytes() for r in records_}
    assert len(out)==len(records_)
    return out

def rebuild(d,aux,split=False):
    meta=json.loads((d/'paired.json').read_text())
    assert sha(aux/'pairs.bin')==meta['pairs']
    pairs=index(aux/'pairs.bin')
    if split:
        sample=index(aux/'sample.bin')
        with (aux/'remaining.bin').open('wb') as f:
            for k,b in sample.items():
                if k not in pairs:
                    f.write(b)
    extra=index(aux/'remaining.bin')
    assert not set(extra)&set(pairs)
    b=bytearray()
    common=[]
    for r in meta['checks']:
        for j in range(r['steps']):
            if j and (j&(j-1)) and ((j-1)&(j-2)):
                continue
            k=r['i'],j
            if k in pairs:
                common.append(k)
                b.extend(pairs[k])
            else:
                b.extend(extra.pop(k))
    assert not extra and sorted(common)==list(map(tuple,meta['matched']))
    assert sorted(set(pairs)-set(common))==list(map(tuple,meta['added']))
    assert hashlib.sha256(b).hexdigest()==meta['original']
    print('Original stream verified,',len(common),'shared records')

if __name__=='__main__':
    rebuild(Path(sys.argv[1]),Path(sys.argv[2]),len(sys.argv)>3 and sys.argv[3]=='split')
