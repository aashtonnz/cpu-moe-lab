"""Fit operator and word-role classifiers from scratch on one CPU thread."""
import argparse
import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from corpus import OPS, TAGS, MAX_WORDS, lexicon, training


class Reader(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.emb = nn.Embedding(n, 16, padding_idx=0)
        self.first = nn.Linear(20*5, 40)
        self.second = nn.Linear(40*5, 40)
        self.roles = nn.Linear(40, len(TAGS))
        self.operation = nn.Linear(40, len(OPS))

    @staticmethod
    def window(x):
        return F.pad(x, (0,0,2,2)).unfold(1,5,1).transpose(-1,-2).flatten(-2)

    def forward(self, ids, shape):
        valid = (ids != 0).unsqueeze(2)
        x = torch.cat((self.emb(ids),shape),dim=2)
        x = F.relu(self.first(self.window(x))) * valid
        x = F.relu(self.second(self.window(x))) * valid
        return self.roles(x), self.operation(x.amax(1))


def dataset(vocab, n, seed):
    ids = torch.zeros(n,MAX_WORDS,dtype=torch.long)
    shape = torch.zeros(n,MAX_WORDS,4)
    roles = torch.full((n,MAX_WORDS), -100, dtype=torch.long)
    ops = torch.zeros(n,dtype=torch.long)
    for i,(words,tags,op) in enumerate(training(seed,n)):
        values = [vocab.get(w.lower(),1) for w in words]
        features = [[float(w[0].isupper()),j==0,j==len(words)-1,v==1]
                    for j,(w,v) in enumerate(zip(words,values))]
        ids[i,:len(words)] = torch.tensor(values)
        shape[i,:len(words)] = torch.tensor(features)
        roles[i,:len(words)] = torch.tensor(tags)
        ops[i] = op
    return ids,shape,roles,ops


def main(out, n=16000):
    out.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(1)
    torch.manual_seed(42)
    torch.use_deterministic_algorithms(True)
    start = time.perf_counter()
    vocab = lexicon()
    inputs, shape, roles, ops = dataset(vocab,n,538)
    net = Reader(len(vocab)+2)
    opt = torch.optim.AdamW(net.parameters(),lr=0.003)
    for epoch in range(10):
        loss_sum = 0.0
        for idx in torch.randperm(len(ops)).split(128):
            x = inputs[idx].clone()
            length = int(x.ne(0).sum(1).max())
            x = x[:,:length]
            side = shape[idx,:length].clone()
            # Hide some function words to exercise surrounding context.
            noise = (torch.rand(x.shape)<0.04) & (x>1)
            x[noise] = 1
            side[:,:,3][noise] = 1
            role, op = net(x,side)
            loss = F.cross_entropy(op,ops[idx]) + 2*F.cross_entropy(role.transpose(1,2),roles[idx,:length])
            opt.zero_grad()
            loss.backward()
            opt.step()
            loss_sum += loss.item()
        print(epoch+1,round(loss_sum/len(ops.split(128)),4),flush=True)
    net.eval()
    with torch.no_grad():
        ids,ft,tags,kinds = dataset(vocab,1000,934)
        scores, logits = net(ids,ft)
        exact = ((tags == -100) | (scores.argmax(-1) == tags)).all(1) & (logits.argmax(-1)==kinds)
        check = torch.cat([scores[0,0],logits[0]]).tolist()
    model = {k:v.detach().cpu().numpy() for k,v in net.state_dict().items()}
    np.savez_compressed(out/'reader.npz',**model)
    meta = dict(vocab=vocab,ops=OPS,tags=TAGS,seed=42,training_examples=n,
                training_seed=538,epochs=10,parameters=sum(x.size for x in model.values()),
                sha256=hashlib.sha256((out/'reader.npz').read_bytes()).hexdigest(),
                torch=torch.__version__,numpy=np.__version__,cpu=platform.platform(),threads=1,
                device='cpu',same_generator_exact=int(exact.sum()),validation_seed=934,
                validation_examples=1000,validation_first_logits=check,
                training_and_check_seconds=round(time.perf_counter()-start,3))
    (out/'model.json').write_text(json.dumps(meta,indent=2)+'\n')
    print({k:v for k,v in meta.items() if k not in ('vocab','validation_first_logits')})


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    main(p.parse_args().out)
