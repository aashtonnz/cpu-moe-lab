"""Select two source spans, then write with the unchanged T-99 learner."""
import hashlib
import json
import re
import sys
from pathlib import Path
from time import perf_counter_ns as now
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/d) for d in ('binding','writers')]
from data99 import read,sha
from learn99 import train,write
from launch98 import chat,MODELS,call

NLI='https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/resolve/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d/'
FILES={'config.json':'8b0e41caff7567c0f53e6983f35591c3dec59507c9173ab125c5823394fb57f3',
       'tokenizer.json':'82139106e603ee4e1d5bc99d056ccbed5a92bc24848b1b5a7137c26e00d0dbf6',
       'onnx/model_quint8_avx2.onnx':'44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7'}
NAME=re.compile(r"\b[A-Z][a-zA-Z0-9-]*(?: [A-Z][a-zA-Z0-9-]*)*\b")
OPENERS=set('A An The This That We I Our In At As On By But Not From Only Last First Before After Since While Although When For Now Today Yesterday Tomorrow It Its No Neither Both If According Instead Please New Correction Update'.split())
LIMIT=9
MIN_SUPPORT=.80
GAP=.15


def cases():
    rows=[]
    for group,name,roles,options in json.loads((ROOT/'pairs.json').read_text()):
        for version,(source,key) in zip('AB',options,strict=True):
            request=f'Give the current {roles[0]} and {roles[1]} of {name}.'
            rows.append(dict(group=group,version=version,name=name,request=request,source=source,key=key))
    return rows


def parse(request):
    a,b,name=re.fullmatch(r'Give the current ([a-z]+) and ([a-z]+) of (.+)\.',request).groups()
    return name,[a,b]


def spans(name,source):
    # Index zero is the abstention choice. Keep every offset for repeated mentions.
    found={}
    for m in NAME.finditer(source):
        a,b=m.span()
        while a<b and source[a:b].split()[0] in OPENERS:
            a+=len(source[a:b].split()[0])+1
        value=source[a:b]
        if value and value!=name:
            found.setdefault(value,[]).append([a,b])
    return [dict(value=None,offsets=[])]+[dict(value=v,offsets=off) for v,off in list(found.items())[:LIMIT]]


def direct(request,source):
    return (request+' Use only the note. Answer in one or two concise English sentences. '
            'Mark any unconfirmed value as unknown. Omit former, denied and proposed details.\nNote: '+source)


def choice(request,source,opts):
    keys='\n'.join(f"{j} = {o['value'] or 'unknown'}" for j,o in enumerate(opts))
    return (request+' Use only the note. Ignore former, denied and proposed details. '
            'Use 0 for unconfirmed values. Reply with just two option numbers in the requested order, '
            'separated by a comma.\nNote: '+source+'\nOptions:\n'+keys)


def decide(scores):
    return [max(range(len(s)),key=s.__getitem__) for s in scores]


def pointer(proc,arm,body,n):
    raw=chat(arm.lower(),body)
    proc.stdin.write(f'{arm} {n} {len(raw)}\n'.encode()+raw)
    proc.stdin.flush()
    scores=[]
    for _ in range(2):
        tag,*row=proc.stdout.readline().split()
        assert tag==b'scores' and len(row)==n
        scores.append(list(map(float,row)))
    end,length,stop,kib=proc.stdout.readline().split()
    assert end==b'end' and stop==b'choice'
    return dict(scores=scores,prompt=int(length),digest=hashlib.sha256(raw).hexdigest(),kib=int(kib))


def statements(model,name,roles,opts):
    return [write(model,[[name,role,o['value']]])[0]
            for role in roles for o in opts[1:]]


def verify(probs):
    picks=[]
    for row in probs:
        rank=sorted(range(len(row)),key=row.__getitem__,reverse=True)
        if not rank or row[rank[0]]<MIN_SUPPORT or (len(rank)>1 and row[rank[0]]-row[rank[1]]<GAP):
            picks.append(0)
        else:
            picks.append(1+rank[0])
    return picks


class Judge:
    def __init__(self,path):
        for item,digest in FILES.items():
            assert sha(path/Path(item).name)==digest
        assert json.loads((path/'config.json').read_text())['id2label']['1']=='entailment'
        self.tok=Tokenizer.from_file(str(path/'tokenizer.json'))
        self.tok.enable_padding(pad_id=1,pad_token='<pad>')
        cfg=ort.SessionOptions()
        cfg.intra_op_num_threads=4
        cfg.inter_op_num_threads=1
        self.net=ort.InferenceSession(str(path/'model_quint8_avx2.onnx'),cfg,providers=['CPUExecutionProvider'])

    def support(self,source,claims):
        if not claims:
            return [[],[]]
        batch=self.tok.encode_batch([(source,c) for c in claims])
        inputs={k:np.asarray([getattr(b,v) for b in batch],dtype=np.int64)
                for k,v in [('input_ids','ids'),('attention_mask','attention_mask')]}
        logits=self.net.run(None,inputs)[0].astype('float64')
        assert logits.shape==(len(claims),3)
        probs=np.exp(logits-logits.max(1,keepdims=True))
        return (probs[:,1]/probs.sum(1)).reshape(2,-1).tolist()


def answer(model,judge,proc,arm,request,source,given=None):
    start=now()
    if arm in ('q','l'):
        result=call(proc,arm,direct(request,source),96,start)
        return dict(text=bytes.fromhex(result['hex']).decode(errors='replace').strip(),
                    response=result,ns=result['end_ns'])
    name,roles=parse(request)
    info={}
    if arm=='given':
        values=given
    else:
        opts=spans(name,source)
        if arm=='judge':
            claims=statements(model,name,roles,opts)
            scores=judge.support(source,claims)
            info.update(claims=claims,scores=scores)
            picks=verify(scores)
        else:
            info=pointer(proc,arm,choice(request,source,opts),len(opts))
            picks=decide(info['scores'])
        values=[o['value'] for o in (opts[i] for i in picks)]
        info.update(options=opts,picks=picks)
    facts=[[name,r,v] for r,v in zip(roles,values,strict=True)]
    read_ns=now()-start
    text,steps=write(model,facts)
    text.encode()
    return dict(text=text,values=values,steps=steps,read_ns=read_ns,ns=now()-start,**info)


if __name__=='__main__':
    import urllib.request
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for item,digest in FILES.items():
        p=folder/Path(item).name
        if not p.exists():
            urllib.request.urlretrieve(NLI+item,p)
        assert sha(p)==digest
