"""Bounded utilities and an editable memory of worked examples."""
import ast
from collections import Counter
from decimal import Decimal
from fractions import Fraction
import math
import re
import statistics
from time import perf_counter_ns
import random
from pathlib import Path
import json
import os
import subprocess
import sys
import platform

from work import build,digest
from prompts import render
from run import MODELS,digest as hashfile
from clock_score import direct

CAP=40
BIN=Path('build-stage2/out/screen')
SLOT=re.compile(r'\b\d{1,2}:\d\d\b|\b\d+(?:\.\d+)?\b')
FUNCS={k:getattr(statistics,k) for k in ('mean','fmean','median','median_low','median_high',
    'harmonic_mean','geometric_mean','mode','multimode','variance','pvariance','stdev','pstdev')}
FUNCS.update(Decimal=Decimal,Fraction=Fraction,hypot=math.hypot)


def literal(n):
    if isinstance(n,ast.Constant) and type(n.value) in (str,int,float) and len(str(n.value))<=32:
        return n.value
    if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub) and isinstance(n.operand,ast.Constant) and type(n.operand.value) in (int,float):
        return -literal(n.operand)
    if isinstance(n,ast.List) and len(n.elts)<=32 and all(not isinstance(v,ast.List) for v in n.elts):
        return [literal(v) for v in n.elts]
    raise ValueError('Not a supported literal')


def tool(turns):
    # Consume only the supplied text. Never compile or run a Python expression.
    if len(turns)==1 and '\n>>> ' in turns[0]:
        s=turns[0].split('\n>>> ',1)[1]
        if len(s)>150 or re.search(r'[Ee][+-]?\d',s):
            return None
        try:
            expr=ast.parse(s,mode='eval').body
            if not isinstance(expr,ast.Call) or not isinstance(expr.func,ast.Name) or expr.keywords:
                return None
            fn=FUNCS.get(expr.func.id)
            if fn:
                return repr(fn(*(literal(x) for x in expr.args)))
        except (ArithmeticError,TypeError,SyntaxError,ValueError):
            return None
    if len(turns)==2 and '\n\n' in turns[0] and ':' in turns[0]:
        rules=turns[0].split('\n\n',1)[1]
        v=direct(rules,turns[1])['answer']
        if v!='CLARIFY':
            return v
    return None


def body(turns):
    return '\n'.join(turns).split('\n\n',1)[-1]


def vector(turns):
    words=re.findall(r"\w+|[^\w\s]",SLOT.sub(' NUM ',body(turns).lower()))
    counts=Counter(words+list(zip(words,words[1:])))
    norm=math.sqrt(sum(v*v for v in counts.values())) or 1
    return {k:v/norm for k,v in counts.items()}


class Store:
    def __init__(self):
        self.entries=[]

    def teach(self,turns,answer):
        self.entries.append((turns,answer,vector(turns)))

    def find(self,turns,randomise=False):
        template=turns[0].split('\n\n')[0]
        candidates=[i for i,(t,_,_) in enumerate(self.entries) if t[0].split('\n\n')[0]==template]
        if randomise:
            return random.Random(digest(str(turns))).choice(candidates)
        v=vector(turns)
        return max(candidates,key=lambda i:sum(self.entries[i][2].get(k,0)*n for k,n in v.items()))

    def transfer(self,idx,turns):
        source,answer,_=self.entries[idx]
        if answer in ('FREE','BUSY','UNKNOWN'):
            return answer
        old=SLOT.findall(body(source))
        new=SLOT.findall(body(turns))
        if old.count(answer)==1 and len(old)==len(new):
            return new[old.index(answer)]
        if answer in body(source) and answer in body(turns):
            return answer
        return None


def timed(fn,*args):
    t=perf_counter_ns()
    result=fn(*args)
    return result,(perf_counter_ns()-t)/1e6


def prepare(support,queries):
    store=Store()
    updates=[]
    for example in support:
        _,cost=timed(store.teach,example['turns'],example['answers'][0])
        updates.append(cost)
    rows=[]
    for turns in queries:
        hit,lookup=timed(store.find,turns)
        control,random_ms=timed(store.find,turns,True)
        output,reuse=timed(store.transfer,hit,turns)
        answer,calc=timed(tool,turns)
        rows.append(dict(hit=hit,control=control,transfer=output,tool=answer,
                         lookup_ms=lookup,random_ms=random_ms,transfer_ms=reuse,tool_ms=calc))
    return rows,updates


def prompt(turns,variant,examples,lookup):
    if variant=='direct':
        return render(turns,'lfm')
    ex=examples[lookup['hit' if variant=='near' else 'control']]
    bos='<|startoftext|>'
    return (render(ex['turns'],'lfm')+ex['answers'][0]+'<|im_end|>\n'+
            render(turns,'lfm').removeprefix(bos))


def order(key,n):
    variants=['direct'] if key=='lfm07' else ['direct','near','random']
    rows=[(i,v) for i in range(n) for v in variants]
    random.Random(870).shuffle(rows)
    return rows


def inputs(key,support,queries,rows):
    data=bytearray()
    for i,v in [(-1,'warm'),*order(key,len(rows))]:
        text=render(['Reply only READY.'],'lfm') if i<0 else prompt(queries[i],v,support,rows[i])
        raw=text.encode()
        data.extend((digest(f'{i}/{v}')[:16]+' '+str(len(raw))+'\n').encode()+raw)
    return bytes(data)


def run(source,models,out):
    support,tests=build(source)
    queries=[x['turns'] for x in tests]
    assert digest(json.dumps(support,sort_keys=True))=='7e65d3a484c2eaf6da56f283fd8aeca0ed65b4382735f875386f1f6015b538f5'
    assert digest(json.dumps(tests,sort_keys=True))=='38bcccaf95030ad53f18c72f8c0dd874e8670973da8773f8ea564a5bdc4c1e9c'
    out.mkdir(exist_ok=False,parents=True)
    rows,updates=prepare(support,queries)
    meta=dict(records=rows,updates_ms=updates,runtime=hashfile(BIN),models={},python=platform.python_version(),
              platform=platform.platform(),threads=4,cap=CAP)
    for key in ['lfm25','lfm07']:
        entry=MODELS[key]
        model=models/entry['filename']
        assert hashfile(model)==entry['sha256']
        request=out/(key+'.in')
        request.write_bytes(inputs(key,support,queries,rows))
        meta['models'][key]=dict(**entry,input_hash=hashfile(request))
        (out/'meta.json').write_text(json.dumps(meta,indent=2)+'\n')
        with (out/(key+'.log')).open('xb') as log:
            subprocess.run([BIN,model,request,out/(key+'.tsv'),str(CAP)],stderr=log,
                           env=dict(os.environ,OMP_NUM_THREADS='4'),check=True)
        print(key,'done',flush=True)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
