"""Two shared boundary predictors, queried with the contextual vectors for each role."""
from pathlib import Path
import hashlib
import sys
import json
import torch
from torch import nn
from transformers import BertForQuestionAnswering
from tokenizers import BertWordPieceTokenizer

ROOT=Path(__file__).resolve().parent
REV='934656cdda79824eabf503ed56e15c01ddbdbe3f'
URL=f'https://huggingface.co/deepset/minilm-uncased-squad2/resolve/{REV}/'
FILES={'config.json':'688d980e03e028843d378fb3bf9919dc4b677b24e2a6ef37c97815d5c056151b',
       'vocab.txt':'07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3',
       'model.safetensors':'240478c7251d5e55be35feb47177054b960259b9328af662ea3cee87ce9755a6'}


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def prepare(path,download=False):
    for name,h in FILES.items():
        p=path/name
        if download and not p.exists():
            import urllib.request
            path.mkdir(parents=True,exist_ok=True)
            urllib.request.urlretrieve(URL+name,p)
        assert sha(p)==h


def init(path):
    model=BertForQuestionAnswering.from_pretrained(str(path),local_files_only=True)
    tok=BertWordPieceTokenizer(str(path/'vocab.txt'),lowercase=True)
    tok.enable_padding()
    return model.eval(),tok


def mark(e,start,end,part):
    return [k for k,((x,y),p) in enumerate(zip(e.offsets,e.sequence_ids))
            if p==part and start<y and end>x]


def encode(tok,rows,labels=False):
    enc=tok.encode_batch([(t['request'],t['source']) for t in rows])
    batch={key:torch.tensor([getattr(e,attr) for e in enc])
           for key,attr in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
    spans=torch.zeros(len(rows),2,len(enc[0].ids))
    valid=torch.zeros(len(rows),len(enc[0].ids),dtype=torch.bool)
    targets=[]
    for i,(e,t) in enumerate(zip(enc,rows)):
        assert len(e.ids)<=512
        valid[i,0]=True
        valid[i,[k for k,p in enumerate(e.sequence_ids) if p==1]]=True
        start=0
        for j,r in enumerate(t['roles']):
            start=t['request'].index(r,start)
            ix=mark(e,start,start+len(r),0)
            spans[i,j,ix]=1/len(ix)
            start+=len(r)
        if labels:
            for value in t['key']:
                if value is None:
                    targets.append([0,0])
                else:
                    a=t['source'].index(value)
                    ix=mark(e,a,a+len(value),1)
                    targets.append([ix[0],ix[-1]])
    return batch,spans,valid,torch.tensor(targets,dtype=torch.long).reshape(-1,2,2),enc


class Joint(nn.Module):
    def __init__(self,qa):
        super().__init__()
        self.bert=qa.bert
        self.bert.requires_grad_(False)
        self.bert.encoder.layer[-4:].requires_grad_(True)
        self.query=nn.Sequential(nn.LayerNorm(384),nn.Linear(384,256))
        self.key=nn.Sequential(nn.LayerNorm(384),nn.Linear(384,256))

    def forward(self,batch,spans,valid):
        h=self.bert(**batch).last_hidden_state
        q=self.query(spans@h).view(len(h),2,2,128)
        k=self.key(h).view(len(h),-1,2,128)
        logits=torch.einsum('brcd,blcd->brcl',q,k)/(128**.5)
        return logits.masked_fill(~valid[:,None,None,:],-1e4)


def select(logits,e,source):
    # Per role maximise joint start and end score over contiguous passage spans
    # of at most 12 word pieces. The CLS token alone means absent.
    scores=logits[:,0,:,None]+logits[:,1,None,:]
    n=scores.size(-1)
    a=torch.arange(n)
    width=a[None,:]-a[:,None]
    valid=torch.tensor([p==1 for p in e.sequence_ids])
    allowed=(width>=0)&(width<12)&valid[None,:]&valid[:,None]
    allowed[0,0]=True
    best,idx=scores.masked_fill(~allowed,-torch.inf).flatten(1).topk(2)
    offsets=e.offsets
    result=[]
    for (j,_),values in zip(idx.tolist(),best.tolist()):
        left,right=divmod(j,n)
        x,y=offsets[left][0],offsets[right][1]
        result.append(dict(value=source[x:y] if left else None,span=[x,y] if left else None,
                           margin=values[0]-values[1]))
    return result


if __name__=='__main__':
    prepare(Path(sys.argv[1]),True)
