"""Check traces, count usable prefixes, and report separate privileged controls."""
import json
import sys
from pathlib import Path
from statistics import median
from collections import Counter
import numpy as np
from tokenizers import Tokenizer
from fit import sha,read
from launch import cases,jobs,ROOT,MODEL

TOKENIZER='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
METHODS='SLAB'
GROUPS=['all','prose','code','numbers']


def numbers(s):
    return [int(x) for x in s.split(',') if x]


def windows(seq):
    return {tuple(seq[j:j+5]) for j in range(len(seq)-4)}


def prompt(s):
    return '<|im_start|>user\n'+s+'<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n'


def parse(line,job,tok,train,vocab,ref):
    i,m,s=job
    num,method,n,stop,first,elapsed,pred,check,peak,hextext,raw,events=line.split('\t')
    assert (int(num),method)==(i,m)
    ids=numbers(raw)
    text=bytes.fromhex(hextext)
    assert 0<len(ids)<=128 and stop==('cap' if len(ids)==128 else 'eog')
    # Check native IDs against the common tokenizer and retokenize visible text.
    assert tok.decode(ids,skip_special_tokens=False)==text.decode('utf-8',errors='replace')
    vt=tok.encode(text.decode(),add_special_tokens=False).ids
    assert vt==ids
    inp=tok.encode(prompt(s),add_special_tokens=False).ids
    assert len(inp)==int(n)
    first,elapsed,pred,check=map(float,(first,elapsed,pred,check))
    assert 0<first<=elapsed and min(pred,check)>=0 and pred+check<=elapsed-first
    prior=windows(inp)
    old=set()
    training=set()
    for pos in range(4,len(ids)):
        piece=tuple(ids[pos-4:pos+1])
        if piece in prior: old.add(pos)
        if piece in train: training.add(pos)
        prior.add(piece)
    b=1
    accepted=[]
    rounds=[]
    last=first
    for event in events.rstrip(';').split(';') if events else []:
        j,h,t,offer=event.split(':')
        h,t,offer=int(h),float(t),numbers(offer)
        assert int(j)==b and b<len(ids) and last<t<=elapsed
        last=t
        k=min(128-b-2,dict(S=0,L=3,A=3,B=7,R=0)[m])
        assert k>=0
        if m in 'AB':
            assert offer==ref['ids'][b+1:b+1+k]
        else:
            assert len(offer)==k and all(x in vocab for x in offer)
        assert 0<=h<=len(offer) and offer[:h]==ids[b+1:b+1+h]
        if h<len(offer) and b+1+h<len(ids):
            assert offer[h]!=ids[b+1+h]
        accepted.extend(range(b+1,b+1+h))
        rounds.append([b,offer,h,t])
        b+=1+h
    assert b==len(ids)-(stop=='cap')
    assert len(ids)==1+len(rounds)+len(accepted)+(stop=='cap')
    return dict(i=i,m=m,n=int(n),stop=stop,ids=ids,text=text.decode(),visible=len(vt),
                first=first,ms=elapsed,predict=pred,check=check,peak=int(peak),
                rounds=rounds,accepted=accepted,repeat=len(old.intersection(accepted)),
                training=len(training.intersection(accepted)),
                fresh=sum(p>=4 and p not in old|training for p in accepted),
                early=sum(p<4 for p in accepted),
                repeated_tokens=len(old),train_tokens=len(training))


def load(folder,tokenizer):
    assert sha(tokenizer)==TOKENIZER
    tok=Tokenizer.from_file(str(tokenizer))
    meta=json.loads((folder/'meta.json').read_text())
    assert meta['lock']==sha(ROOT/'lock.sha256') and meta['weights']==MODEL
    assert sha(folder/'jobs.in')==meta['inputs']
    assert (folder/'jobs.in').read_text()==''.join(f'{i} {m}\t{s}\n' for i,m,s in jobs())
    fit=json.loads((folder/'fit.json').read_text())
    assert fit['hidden']==sha(folder/'hidden.bin') and fit['heads']==sha(folder/'heads.bin')
    vocab=set(np.fromfile(folder/'heads.bin',dtype='<i4',count=384))
    data=read(folder/'hidden.bin')
    train=set()
    for q in np.unique(data['q']):
        train.update(windows(data['t'][data['q']==q].tolist()))
    records={}
    for line,job in zip((folder/'trace.tsv').read_text().splitlines(),jobs(),strict=True):
        i,m,_=job
        assert (i,m) not in records
        records[i,m]=parse(line,job,tok,train,vocab,records.get((i,'R')))
    for (i,m),r in records.items():
        base=records[i,'S']
        r['match']=r['ids']==base['ids'] and r['stop']==base['stop']
        r['first_diff']=next((j+1 for j,(a,b) in enumerate(zip(r['ids'],base['ids'])) if a!=b),
                             None if r['match'] else min(len(r['ids']),len(base['ids']))+1)
    return records


def stats(rows):
    total=lambda key:sum(r[key] for r in rows)
    n=len(rows)
    events=[e for r in rows for e in r['rounds']]
    hist=Counter(e[2] for e in events if e[1])
    gen=total('ms')-total('first')
    v=total('visible')
    return dict(n=n,exact=total('match'),cap=sum(r['stop']=='cap' for r in rows),
                tokens=sum(len(r['ids']) for r in rows),visible=v,
                seconds=round(total('ms')/1000,5),generation_s=round(gen/1000,5),
                first_ms=round(median(r['first'] for r in rows),3),
                visible_s=round(v*1000/total('ms'),3),
                after_first_s=round((v-n)*1000/gen,3),
                predict_s=round(total('predict')/1000,5),verify_s=round(total('check')/1000,5),
                rounds=len(events),offered=sum(len(e[1]) for e in events),
                attempted=sum(hist.values()),accepted=sum(e[2] for e in events),
                prefix={str(h):hist[h] for h in sorted(hist)},repeat=total('repeat'),
                training=total('training'),fresh=total('fresh'),early=total('early'),
                peak_kib=max(r['peak'] for r in rows))


def report(records):
    groups={}
    for g in GROUPS:
        ids=[i for i,(group,s) in enumerate(cases()) if g=='all' or group==g]
        groups[g]={m:stats([records[i,m] for i in ids]) for m in 'R'+METHODS}
        for m,a in groups[g].items():
            base=groups[g]['S']
            a['saved_pct']=round(100*(1-a['seconds']/base['seconds']),3)
            a['faster']=sum(records[i,m]['ms']<records[i,'S']['ms'] for i in ids)
    details=[dict(i=i,task=s,group=g,methods={m:{k:v for k,v in records[i,m].items()
             if k not in ('ids','rounds','i','m','peak','n')} for m in METHODS})
             for i,(g,s) in enumerate(cases())]
    return dict(groups=groups,details=details)


if __name__=='__main__':
    print(json.dumps(report(load(*map(Path,sys.argv[1:]))),indent=2,ensure_ascii=False))
