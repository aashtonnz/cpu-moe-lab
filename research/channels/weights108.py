"""Independent packed array check using llama.cpp's Python GGUF reader."""
from fit108 import *
sys.path.insert(0,'build-stage2/_deps/llama_cpp-src/gguf-py')
import gguf,re

def verify_files(model,d):
    assert sha(model)==SMALL
    fit=json.loads((d/'fit.json').read_text())
    base=gguf.GGUFReader(str(model))
    tensors={t.name:t for t in base.tensors}
    order,n=rank(d/'energy.bin')
    assert fit['order']==order.tolist() and fit['positions']==n
    report={}
    for pct in (25,75):
        meta=fit['models'][str(pct)]
        keep=mask(order,pct).astype(bool)
        f=d/f'{pct}.gguf'
        assert sha(f)==meta['model'] and (d/f'{pct}.mask').read_bytes()==keep.tobytes()
        short=gguf.GGUFReader(str(f))
        assert len(short.tensors)==len(tensors)
        same=changed=total=0
        for v in short.tensors:
            t=tensors[v.name]
            assert t.tensor_type==v.tensor_type
            match=re.fullmatch(r'blk\.(\d+)\.ffn_(up|gate|down)\.weight',v.name)
            if match:
                j=int(match[1])
                assert t.tensor_type==gguf.GGMLQuantizationType.Q4_0
                if match[2]=='down':
                    assert v.shape.tolist()==[meta['width'],1536]
                    want=t.data.reshape(1536,W//G,18)[:,keep[j,::G],:]
                else:
                    assert v.shape.tolist()==[1536,meta['width']]
                    want=t.data.reshape(W,-1)[keep[j]]
                changed+=1
            else:
                assert np.array_equal(t.shape,v.shape)
                want=t.data
                same+=1
            assert np.array_equal(want.reshape(-1),v.data.reshape(-1)),t.name
            total+=v.n_bytes
        assert changed==3*L and total==meta['remain']
        report[str(pct)]=dict(changed=changed,same=same,bytes_verified=total)
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    verify_files(*map(Path,sys.argv[1:]))
