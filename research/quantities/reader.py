"""One frozen language pass, a joint program distribution and a constant-time executor."""
from pathlib import Path
import sys
import torch
from torch import nn
from trainset import LIMIT,PAIRS,OPS,nums,execute

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'evidence'))
from engine102 import Extractor
from net101 import sha

I,J=torch.tensor(PAIRS).T
TYPES=('copy','missing',*OPS)


class Features(Extractor):
    @torch.no_grad()
    def encode(self,requests,include_copy=False):
        enc=self.tok.encode_batch(requests)
        assert len(enc[0].ids)<=512
        inputs={k:torch.tensor([getattr(e,v) for e in enc])
                for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
        h=self.qa.bert(**inputs).last_hidden_state
        logits=self.qa.qa_outputs(h)
        dims=h.size(-1)
        global_vec=[]
        local_vec=h.new_zeros((len(enc),LIMIT,dims+6))
        valid=torch.zeros((len(enc),LIMIT),dtype=torch.bool)
        copies=[]
        for row,(e,(q,doc)) in enumerate(zip(enc,requests,strict=True)):
            region=e.sequence_ids
            context=[k for k,p in enumerate(region) if p==1]
            question=[k for k,p in enumerate(region) if p==0]
            global_vec.append(torch.cat([h[row,0],h[row,question].mean(0)]))
            numbers=nums(doc)
            assert len(numbers)<=LIMIT
            for pos,(a,b,x) in enumerate(numbers):
                which=[k for k in context if e.offsets[k][0]<b and a<e.offsets[k][1]]
                assert which
                valid[row,pos]=True
                local_vec[row,pos,:dims]=h[row,which].mean(0)
                vals=[logits[row,which[0],0].item()/5,logits[row,which[-1],1].item()/5,
                      pos/LIMIT,len(str(x))/5,sum(y<x for _,_,y in numbers)/len(numbers),
                      float(str(x) in q)]
                local_vec[row,pos,dims:]=torch.tensor(vals)
            if include_copy:
                scores=logits[row,:,0,None]+logits[row,None,:,1]
                dist=torch.arange(len(region))
                width=dist[None,:]-dist[:,None]
                ok=torch.tensor([p==1 for p in region])
                allowed=ok[:,None]&ok[None,:]&(width>=0)&(width<16)
                allowed[0,0]=True
                left,right=divmod(int(scores.masked_fill(~allowed,-torch.inf).argmax()),len(region))
                copies.append(doc[e.offsets[left][0]:e.offsets[right][1]] if left else 'UNKNOWN')
        return (torch.stack(global_vec),local_vec,valid),copies


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.task=nn.Sequential(nn.LayerNorm(768),nn.Dropout(.15),nn.Linear(768,96),nn.GELU())
        self.action=nn.Linear(96,4)
        self.item=nn.Sequential(nn.LayerNorm(384),nn.Dropout(.15),nn.Linear(384,64),nn.GELU())
        self.pair=nn.Sequential(nn.Linear(70*2+96,64),nn.GELU(),nn.Dropout(.15),nn.Linear(64,2))

    def forward(self,g,x,valid):
        t=self.task(g)
        choice=self.action(t)
        v=torch.cat([self.item(x[:,:,:384]),x[:,:,384:]],-1)
        a,b=v[:,I],v[:,J]
        both=torch.cat([a+b,(a-b).abs(),t[:,None].expand(-1,len(I),-1)],-1)
        ok=valid[:,I]&valid[:,J]
        op=choice[:,2:].masked_fill(~ok.any(1,keepdim=True),-1e9)
        kind=torch.cat([choice[:,:2],op],1).log_softmax(1)
        pairs=self.pair(both).masked_fill(~ok[:,:,None],-1e9).log_softmax(1)
        return kind,pairs


@torch.inference_mode()
def reply(reader,head,q,doc):
    features,base=reader.encode([(q,doc)],True)
    kind,pairs=head(*features)
    action=int(kind[0].argmax())
    a=dict(copy=base[0],action=TYPES[action],prob=kind[0].exp().tolist())
    if action<2:
        return dict(a,answer=base[0] if not action else 'UNKNOWN')
    i,j=PAIRS[int(pairs[0,:,action-2].argmax())]
    ns=nums(doc)
    x,y=ns[i],ns[j]
    return dict(a,answer=str(execute(x[2],y[2])[action-2]),sources=[x,y])
