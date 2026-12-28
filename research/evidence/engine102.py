"""A local evidence index for revision sequences and a prefix-reusing generator."""
from pathlib import Path
import hashlib
import re
import sys
from time import perf_counter_ns as now
import torch

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/'roles'),str(ROOT.parent/'writers')]
from net101 import init,prepare,sha
from launch98 import chat,MODELS

BACKEND=Path('build-stage2/out/session')
RULE=('Use only the current passage. Answer the question with the shortest exact phrase '
      'or a number without units. Calculate if necessary. If the passage lacks the '
      'necessary information, reply UNKNOWN. Give only the answer.')
COMPUTE=re.compile(r'\b(more|fewer|less|longer|shorter|difference|combined|total|sum|average|'
                   r'most|least|highest|lowest|earlier|later|longest|shortest|first|last|'
                   r'greater|larger|smaller|between|altogether|before|after|either|both|or)\b',re.I)
FLOOR=2.0


def prompt(doc,q):
    return chat('q',RULE+'\n\nPassage:\n'+doc+'\n\nQuestion: '+q)


def sent(doc):
    return [s for s in re.split(r'(?<=[.!?])\s+',doc.strip()) if s]


def gate(q,whole,local):
    if COMPUTE.search(q):
        return 'reasoning cue'
    if whole['gap']<FLOOR:
        return 'narrow margin'
    claims={p['answer'] for p in local if p['answer']!='UNKNOWN'}
    value=whole['answer']
    if value=='UNKNOWN':
        return 'accept' if not claims else 'local conflict'
    if value not in claims:
        return 'no local support'
    if len(claims)>1:
        return 'local conflict'
    return 'accept'


class Extractor:
    def __init__(self,base):
        torch.set_num_threads(4)
        torch.set_num_interop_threads(1)
        prepare(base)
        self.qa,self.tok=init(base)

    @torch.inference_mode()
    def read(self,q,docs):
        if not docs:
            return []
        enc=self.tok.encode_batch([(q,doc) for doc in docs])
        assert len(enc[0].ids)<=512
        batch={k:torch.tensor([getattr(e,v) for e in enc])
               for k,v in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
        out=self.qa(**batch)
        scores=out.start_logits[:,:,None]+out.end_logits[:,None,:]
        valid=torch.tensor([[p==1 for p in e.sequence_ids] for e in enc])
        a=torch.arange(scores.size(1))
        width=a[None,:]-a[:,None]
        ok=(width>=0)&(width<16)&valid[:,:,None]&valid[:,None,:]
        ok[:,0,0]=True
        best,indices=scores.masked_fill(~ok,-torch.inf).flatten(1).topk(2)
        results=[]
        for i,e in enumerate(enc):
            l,r=divmod(int(indices[i,0]),len(e.ids))
            x,y=e.offsets[l][0],e.offsets[r][1]
            results.append(dict(answer=docs[i][x:y] if l else 'UNKNOWN',
                                span=[x,y] if l else None,gap=float(best[i,0]-best[i,1]),
                                tokens=sum(e.attention_mask)))
        return results


class Session:
    def __init__(self,reader,child):
        self.reader=reader
        self.child=child
        self.cache={}
        self.reset=True

    def generate(self,doc,q):
        raw=prompt(doc,q)
        header=f'answer reuse {int(self.reset)} {len(raw)}\n'.encode()
        self.child.stdin.write(header+raw)
        self.child.stdin.flush()
        fields=self.child.stdout.readline().decode().rstrip('\n').split('\t')
        tag,mode,n,common,kept,stop,ms,kib,data,ids,times=fields
        assert (tag,mode)==('answer','reuse')
        record=dict(reset=self.reset,prompt=hashlib.sha256(raw).hexdigest(),n=int(n),
                    common=int(common),kept=int(kept),stop=stop,internal_ms=float(ms),
                    kib=int(kib),hex=data,ids=[int(x) for x in ids.split(',') if x],
                    arrivals=[float(x) for x in times.split(',') if x])
        self.reset=False
        return bytes.fromhex(data).decode(errors='replace').strip(),record

    def reply(self,m,doc,q):
        start=now()
        info={}
        if m!='qwen':
            whole=self.reader.read(q,[doc])[0]
            answer=whole['answer']
            info['whole']=whole
            if m=='select':
                sentences=sent(doc)
                live=set(sentences)
                self.cache={k:v for k,v in self.cache.items() if k[1] in live}
                keys=[(q,s) for s in sentences]
                hits=[k in self.cache for k in keys]
                todo=list(dict.fromkeys(k for k in keys if k not in self.cache))
                parts=self.reader.read(q,[k[1] for k in todo])
                self.cache.update(zip(todo,parts,strict=True))
                local=[self.cache[k] for k in keys]
                reason=gate(q,whole,local)
                info.update(local=local,hits=hits,reason=reason,check_ns=now()-start)
        if m=='qwen' or (m=='select' and reason!='accept'):
            answer,info['call']=self.generate(doc,q)
        answer.encode()
        return dict(answer=answer,ns=now()-start,**info)
