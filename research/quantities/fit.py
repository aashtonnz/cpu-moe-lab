import json
import random
import sys
import time
import collections
from safetensors.torch import save_file
from reader import Features,Head,torch,ROOT,sha,Path,TYPES
from trainset import SEED,extract,matches,nums,PAIRS,OPS

EPOCHS=15


def targets(rows):
    # Training is weakly supervised by answers compatible with the chosen operation family.
    actions=[]
    allowed=torch.zeros(len(rows),len(PAIRS),2,dtype=torch.bool)
    for t,r in enumerate(rows):
        k=r['kind']
        if k in OPS:
            for i,j,op in matches(nums(r['doc']),int(r['gold'])):
                assert OPS[op]==k
                allowed[t,PAIRS.index((i,j)),op]=True
        actions.append(TYPES.index(k) if k in TYPES else 0)
    return torch.tensor(actions),allowed


def fit(base,train,d):
    d.mkdir(exist_ok=True,parents=True)
    assert not (d/'head.safetensors').exists()
    started=time.monotonic()
    torch.manual_seed(SEED)
    random.seed(SEED)
    reader=Features(base)
    rows=sorted(extract(train),key=lambda r:len(r['doc'])+len(r['q']))
    action,allowed=targets(rows)
    order=[(r['uid'],r['kind'],r['section']) for r in rows]
    (d/'ids.json').write_text(json.dumps(order,separators=(',',':'))+'\n')
    chunks=[]
    for z in range(0,len(rows),12):
        feats,_=reader.encode([(r['q'],r['doc']) for r in rows[z:z+12]])
        chunks.append(feats)
        if z%120==0:
            print('encoded',z,round(time.monotonic()-started,1),flush=True)
    x=[torch.cat(col) for col in zip(*chunks)]
    enc_s=time.monotonic()-started
    head=Head()
    opt=torch.optim.AdamW(head.parameters(),lr=.002)
    history=[]
    for epoch in range(EPOCHS):
        totals=[0.,0,0]
        for ids in torch.randperm(len(rows)).split(48):
            kind,pairs=head(*(v[ids] for v in x))
            which=action[ids]
            use=which>=2
            pos=torch.arange(len(ids))
            ll=kind[pos,which]
            joint=pairs.masked_fill(~allowed[ids],-1e9).flatten(1)
            loss=-(ll+joint.logsumexp(1)*use).mean()
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(head.parameters(),1.)
            opt.step()
            with torch.no_grad():
                chosen=pairs[pos,:,(which-2).clamp_min(0)].argmax(1)
                found=allowed[ids,chosen,(which-2).clamp_min(0)]
                totals[0]+=loss.item()*len(ids)
                totals[1]+=int((kind.argmax(1)==which).sum())
                totals[2]+=int(found.sum())
        totals[0]=round(totals[0]/len(rows),6)
        history.append(totals)
        print('epoch',epoch+1,totals,flush=True)
    p=d/'head.safetensors'
    save_file(head.state_dict(),str(p))
    meta=dict(seed=SEED,params=sum(p.numel() for p in head.parameters()),history=history,
              counts=collections.Counter(r['kind'] for r in rows),sections=len({r['section'] for r in rows}),
              multiple=int((allowed.sum((1,2))>1).sum()),ids=sha(d/'ids.json'),head=sha(p),
              seconds=round(time.monotonic()-started,3),encode_s=round(enc_s,3),torch=torch.__version__,
              manifest=sha(ROOT/'fit.sha256'))
    (d/'fit.json').write_text(json.dumps(meta,indent=2)+'\n')


if __name__=='__main__':
    fit(*map(Path,sys.argv[1:]))
