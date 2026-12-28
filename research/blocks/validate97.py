"""Independent dense NumPy pass with a full square attention mask, no cache."""
import json
import sys

import gguf
import numpy as np
from decode97 import Path,backend,prompt,MASK,run

EXAMPLE=('Our tour group is visiting Canada for the first time. What is the capital of Canada? '
         'Answer with the city name only.')


def softmax(x):
    e=np.exp(x-x.max(-1,keepdims=True))
    return e/e.sum(-1,keepdims=True)


def reference(path,ids,block):
    src=gguf.GGUFReader(path)
    w={t.name:t for t in src.tensors}
    def get(name):
        t=w[name]
        return gguf.quants.dequantize(t.data,t.tensor_type)
    n=len(ids)
    idx=np.arange(n)
    order=idx//32 if block else idx
    mask=order[:,None]>=order[None,:]
    freq=1e6**(-np.arange(64,dtype=np.float32)/64)
    angles=idx[:,None].astype(np.float32)*freq
    c,s=np.cos(angles),np.sin(angles)
    def norm(x):
        return x/np.sqrt(np.mean(x*x,axis=-1,keepdims=True)+1e-6)
    def rotary(x):
        a,b=np.split(x,2,axis=-1)
        return np.concatenate((a*c-b*s,a*s+b*c),axis=-1)
    emb=w['token_embd.weight']
    x=gguf.quants.dequantize(emb.data[ids],emb.tensor_type)
    for l in range(28):
        def weight(k):
            return get(f'blk.{l}.'+k+'.weight')
        def head(k):
            a=h@weight('attn_'+k).T+get(f'blk.{l}.attn_{k}.bias')
            return a.reshape(n,-1,128).transpose(1,0,2)
        h=norm(x)*weight('attn_norm')
        q=rotary(head('q'))
        k=rotary(head('k')).repeat(6,axis=0)
        v=head('v').repeat(6,axis=0)
        logits=q@k.transpose(0,2,1)*np.float32(128**-.5)
        mix=softmax(np.where(mask,logits,-np.inf))@v
        x=x+mix.transpose(1,0,2).reshape(n,1536)@weight('attn_output').T
        h=norm(x)*weight('ffn_norm')
        gate=h@weight('ffn_gate').T
        x=x+((gate/(1+np.exp(-gate)))*(h@weight('ffn_up').T))@weight('ffn_down').T
    h=norm(x)*get('output_norm.weight')
    # Tile the 151,936-way tied output projection to limit temporary memory.
    return np.concatenate([h@gguf.quants.dequantize(emb.data[i:i+4096],emb.tensor_type).T
                           for i in range(0,151936,4096)],axis=1)


def compare(d,out,model):
    block=model=='block'
    with backend(d,model,out/(model+'-check.log')) as (tok,step):
        ids=tok.encode(prompt(EXAMPLE)).ids
        first=len(ids)-1
        if block:
            ids+=[MASK]*(64-len(ids))
        logits=reference(d/(model+'.gguf'),ids,block)
        ref=logits.argmax(1)
        probs=softmax(logits)
        pred=[]
        for off in range(0,len(ids),32):
            part=ids[off:off+32]
            ask={i:2 for i in range(len(part))}
            got,_,_=step(off,part,ask)
            if block and off:
                # Replacing the tail must not retain any intervening guesses.
                step(off,[1234]*32,{31:1})
                again,_,_=step(off,part,ask)
                assert [v[0] for v in again.values()]==[v[0] for v in got.values()]
            pred.extend(got[i] for i in range(len(part)))
        rows=[dict(position=i,reference=int(ref[i]),runner=t,reference_p=float(probs[i,ref[i]]),
                   runner_p=p,regret=float(logits[i,ref[i]]-logits[i,t])) for i,(t,p,_) in enumerate(pred)]
        matched=sum(r['reference']==r['runner'] for r in rows)
        delta=float(np.mean([abs(r['reference_p']-r['runner_p']) for r in rows]))
        reply=run(tok,step,EXAMPLE,'careful' if block else 'serial')
        result=dict(checked=len(rows),matched=matched,mean_abs_probability_gap=delta,
                    first=first,reply=reply['text'],rows=rows)
        print(model,matched,len(rows),delta,rows[first],reply['text'],flush=True)
        (out/(model+'-validation.json')).write_text(json.dumps(result,indent=2)+'\n')
        assert ref[first]==pred[first][0] and matched>=.8*len(rows) and delta<.06
        assert 'ottawa' in reply['text'].lower()


if __name__=='__main__':
    compare(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
