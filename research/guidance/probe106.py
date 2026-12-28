"""Measure how fast information about the exact direct completion disappears."""
from live106 import *
from collections import Counter

def rates(y,known,correct,loss):
    n=known.numel()
    hits=int(correct.sum())
    count=int(known.sum())
    return dict(n=n,hits=hits,rate=hits/n,known=count,nll=float(loss[known].double().mean()) if count else None)


@torch.inference_mode()
def probe(net,k,bank,x,targets,items,which):
    labels=net.encode(targets)
    expect=labels[:,1:]
    known=expect<len(net.ids)
    rows={}
    for method in ['guided','zero','wrong']:
        features=x if method!='wrong' else torch.tensor(bank[[donor(i,j,len(bank)) for i,j in items]])
        init=net.begin(features,float(method!='zero'))
        for mode in ['prefix','feedback']:
            state=init
            last=labels[:,0]
            guesses=[]
            errors=[]
            for p in range(k-1):
                inp=labels[:,p] if mode=='prefix' else last
                logits,state=net(inp[:,None],state)
                logits=logits[:,0]
                last=logits.argmax(-1)
                guesses.append(last)
                errors.append(nn.functional.cross_entropy(logits,expect[:,p],reduction='none',ignore_index=len(net.ids)))
            guesses=torch.stack(guesses,1)
            loss=torch.stack(errors,1)
            correct=guesses==expect
            def metric(idx):
                return rates(expect[idx],known[idx],correct[idx],loss[idx])
            late=slice(k//2-1,None)
            rows[method+'_'+mode]=dict(all=metric(slice(None)),late=metric((slice(None),late)),
                 by_offset=[metric((slice(None),p)) for p in range(k-1)],
                 per_case={str(i):metric(([a==i for a,b in items],late)) for i in sorted(set(i for i,j in items))},
                 complete=int(correct.all(1).sum()),
                 consecutive=int(correct.int().cumprod(1).sum()))
    return dict(source=which,windows=len(items),k=k,results=rows)


def compute(d,h):
    assert sha(h)==TRAIN
    net,k=load(d)
    r=read(h)
    bank=r['x'].copy()
    teacher=np.load(d/'prefix.npy',allow_pickle=False)
    a=json.loads((d/'anchors.json').read_text())
    assert len(teacher)==len(a)
    assert np.isfinite(teacher).all()
    answers={v['i']:[e[0] for e in v['events']] for v in map(json.loads,(d/'live.jsonl').read_text().splitlines()) if v['m']=='direct'}
    assert [[i,j,y] for i,j,b,y in a]==[[i,j,y] for i in sorted(answers) for j,y in enumerate(answers[i])]
    start=[p for p in range(len(a)-k+1) if a[p][0]==a[p+k-1][0]]
    y=torch.tensor([[b[3] for b in a[p:p+k]] for p in start])
    items=[(a[p][0],a[p][1]) for p in start]
    test=probe(net,k,bank,torch.tensor(teacher[start]),y,items,'unfamiliar')
    # Descriptive fit check on the same positions used during training.
    idx=np.flatnonzero(r['q'][:1-k]==r['q'][k-1:])
    pos={i:int(np.flatnonzero(r['q']==i)[0]) for i in np.unique(r['q'])}
    sample=idx[::10]
    fit=probe(net,k,bank,torch.tensor(bank[sample]),torch.tensor(r['t'][sample[:,None]+np.arange(k)].astype('int64')),
              [(int(r['q'][p]),int(p)-pos[r['q'][p]]) for p in sample],'training_stride_10')
    for row in fit['results'].values():
        row.pop('per_case')
    return dict(n=len(a),anchor_agreement=sum(y==b for _,_,b,y in a),test=test,fit=fit)


if __name__=='__main__':
    print(json.dumps(compute(*map(Path,sys.argv[1:])),separators=(',',':')))
