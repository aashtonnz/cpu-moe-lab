"""Paired clock representations with the same initial weights and training data."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from samples import examples, FUNCTION
import train
from reader import Reader
from corpus import OPS, TAGS


def fit(route,out,seed,typed):
    n,epochs,warm=16384,10,True
    torch.manual_seed(seed)
    start=time.perf_counter()
    vocab=dict(route.vocab)
    for word in sorted(FUNCTION-set(vocab)):
        vocab[word]=len(vocab)+2
    # The unused row keeps network dimensions and all RNG calls identical.
    vocab['zzclock' if typed else 'zzunused']=len(vocab)+2
    net=train.Reader(len(vocab)+2)
    if warm:
        with torch.no_grad():
            for key,p in net.named_parameters():
                p[:len(route.w[key])].copy_(torch.tensor(route.w[key]))
    train.training=examples
    ids,shape,tags,ops=train.dataset(vocab,n,seed+500)
    opt=torch.optim.AdamW(net.parameters(),lr=.003)
    losses=[]
    for epoch in range(epochs):
        total=0.
        for i in torch.randperm(len(ids)).split(128):
            width=int(ids[i].ne(0).sum(1).max())
            roles,opscores=net(ids[i,:width],shape[i,:width])
            loss=F.cross_entropy(opscores,ops[i])+2*F.cross_entropy(roles.transpose(1,2),tags[i,:width])
            opt.zero_grad()
            loss.backward()
            opt.step()
            total+=float(loss.detach())
        losses.append(round(total/(n/128),6))
    out.mkdir(parents=True,exist_ok=False)
    path=out/'reader.npz'
    np.savez_compressed(path,**{k:p.detach().numpy() for k,p in net.named_parameters()})
    meta=dict(vocab=vocab,ops=OPS,tags=TAGS,seed=seed,examples=n,training_seed=seed+500,
              epochs=epochs,loss=losses,parameters=sum(p.numel() for p in net.parameters()),
              warm=warm,typed=typed,torch=torch.__version__,numpy=np.__version__,device='cpu',threads=1,
              sha256=hashlib.sha256(path.read_bytes()).hexdigest(),seconds=round(time.perf_counter()-start,3))
    (out/'model.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(out,meta['parameters'],losses,meta['seconds'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('route',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    source=Reader(args.route)
    for seed in [42,43,44]:
        for typed in [False,True]:
            fit(source,args.output/(('typed' if typed else 'plain')+str(seed)),seed,typed)
