"""Fit the final four encoder layers and a role-conditioned span predictor."""
from net101 import *
import random
from time import perf_counter as clock
from safetensors.torch import save_file
from synth101 import generate

SEED=10101
N=1536
EPOCHS=4
BATCH=24


def fit(path,d):
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    rng=random.Random(SEED)
    prepare(path)
    t=clock()
    raw,tok=init(path)
    model=Joint(raw)
    rows=generate(N,SEED)
    dev=generate(144,SEED+1)
    out=dict(encoder=REV,seed=SEED,n=N,dev=len(dev),epochs=[],torch=torch.__version__,
             tune=sum(p.numel() for p in model.parameters() if p.requires_grad),
             parameters=sum(p.numel() for p in model.parameters()),
             corpus=hashlib.sha256(json.dumps([rows,dev]).encode()).hexdigest(),
             lock=sha(ROOT/'fit.sha256'))
    opt=torch.optim.AdamW([dict(params=model.bert.encoder.layer[-4:].parameters(),lr=5e-5),
                           dict(params=[*model.query.parameters(),*model.key.parameters()],lr=.001)])
    for epoch in range(EPOCHS):
        model.train()
        model.bert.embeddings.eval()
        for l in model.bert.encoder.layer[:-4]:
            l.eval()
        rng.shuffle(rows)
        total=0.
        for i in range(0,N,BATCH):
            batch,spans,valid,y,_=encode(tok,rows[i:i+BATCH],True)
            opt.zero_grad(set_to_none=True)
            pred=model(batch,spans,valid)
            loss=nn.functional.cross_entropy(pred.flatten(0,2),y.flatten())
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.)
            opt.step()
            total+=loss.item()*len(y)
            if i%(16*BATCH)==0:
                print(epoch,i,loss.item(),round(clock()-t,2),flush=True)
        model.eval()
        with torch.no_grad():
            hits=fields=0
            for i in range(0,len(dev),BATCH):
                part=dev[i:i+BATCH]
                batch,spans,valid,_,enc=encode(tok,part)
                scores=model(batch,spans,valid)
                for tsk,e,score in zip(part,enc,scores):
                    got=[p['value'] for p in select(score,e,tsk['source'])]
                    fields+=sum(x==y for x,y in zip(got,tsk['key']))
                    hits+=got==tsk['key']
        out['epochs'].append(dict(epoch=epoch+1,loss=total/N,correct=hits,fields=fields,seconds=clock()-t))
        print(out['epochs'][-1],flush=True)
    d.mkdir(parents=True,exist_ok=True)
    trained={k:v.detach() for k,v in model.named_parameters() if v.requires_grad}
    save_file(trained,str(d/'adapter.safetensors'))
    out['sha']=sha(d/'adapter.safetensors')
    (d/'fit.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':
    fit(*map(Path,sys.argv[1:]))
