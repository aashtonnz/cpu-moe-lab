"""Check all recorded paths, then score live methods and branch interventions."""
import csv
import json
import sys
from pathlib import Path
from statistics import median
import numpy as np
from tokenizers import Tokenizer
from blind import key,unique
from launch import jobs,stream
from data93 import HERE,pairs,sha,BIG,SMALL
from fit import TYPES

TOKENIZER='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
LIVE='SBWL'
ALL=LIVE+'XFC'
GROUPS=['all','facts','reason','prose']


def sign(v):
    return 1 if v>0 else -1


def paths(d,tokenizer):
    assert sha(tokenizer)==TOKENIZER
    tok=Tokenizer.from_file(str(tokenizer))
    meta=json.loads((d/'meta.json').read_text())
    assert sha(HERE/'lock.sha256')==meta['lock']
    assert (meta['reader_sha'],meta['writer_sha'])==(BIG,SMALL)
    assert (d/'jobs.in').read_text()==stream() and sha(d/'jobs.in')==meta['jobs']
    fit=json.loads((d/'fit.json').read_text())
    assert sha(d/'readout.bin')==fit['weights'] and sha(d/'states.bin')==fit['states']
    signals=np.fromfile(d/'test.bin',dtype=TYPES)
    weights=np.fromfile(d/'readout.bin',dtype='<f8')
    assert len(signals)==25 and len(weights)==3586
    by_question={}
    rows={}
    for line,job in zip((d/'trace.tsv').read_text().splitlines(),jobs(),strict=True):
        i,m,s=job
        a,arm,bn,sn,val,big,prep,first,elapsed,stop,peak,hextext,sequences=line.split('\t')
        assert i==int(a) and m==arm and (i,m) not in rows
        bn,sn=int(bn),int(sn)
        assert (bn>0)==(m in 'BL') and (sn>0)==(m!='B')
        v,big,prep,first,elapsed=map(float,(val,big,prep,first,elapsed))
        assert 0<=big<=prep<=first<=elapsed and np.isfinite(v)
        raw=bytes.fromhex(hextext)
        ids=list(map(int,sequences.rstrip(',').split(',')))
        assert ids[0]==(7414 if v>0 else 2308) and 1<=len(ids)<=64
        assert stop==('cap' if len(ids)==64 else 'eog')
        assert tok.decode(ids,skip_special_tokens=False)==raw.decode('utf8',errors='replace')
        assert raw.startswith(b' Yes' if v>0 else b' No')
        if m=='L': by_question[i]=signals[len(by_question)]
        rows[i,m]=dict(i=i,m=m,big_tokens=bn,small_tokens=sn,gap=v,big_ms=big,prep=prep,
                       first=first,ms=elapsed,stop=stop,peak=int(peak),key=key(i,raw),text=raw.decode(),
                       ids=ids,choice=sign(v),visible=len(tok.encode(raw.decode(),add_special_tokens=False).ids))
    for i,z in by_question.items():
        method_scores=dict(B=z['bg'],S=z['sg'],L=z['b']@weights[:2560]+weights[2560],
                           W=z['s']@weights[2561:-1]+weights[-1],Y=1,N=-1)
        for m,expected in method_scores.items():
            if i==-1 and m in 'YN': continue
            assert abs(rows[i,m]['gap']-expected)<1.e-6,(i,m,rows[i,m]['gap'],expected)
        if i<0: continue
        for m in 'SLW':
            x=rows[i,m]
            counter=rows[i,'Y' if x['choice']==1 else 'N']
            assert (x['ids'],x['stop'],x['text'])==(counter['ids'],counter['stop'],counter['text'])
    return rows


def gradebook(path,rows):
    with path.open() as f:
        items=list(csv.DictReader(f,delimiter='\t'))
    decisions={r['key']:(int(r['pass']),r['reason']) for r in items}
    assert len(items)==len(decisions)
    assert set(decisions)=={r['key'] for (i,m),r in rows.items() if i>=0}
    assert all(x in (0,1) and msg.strip() for x,msg in decisions.values())
    return decisions


def grade(rows,decisions):
    records=[]
    for i,(q,truth,(group,rubric)) in enumerate(pairs('test')):
        # Only a scalar threshold separates the learned reader from the writer.
        controls={'X':rows[i^1,'L']['choice'],'F':rows[i,'B']['choice'],'C':truth}
        answers={}
        for m in ALL:
            path=m if m in LIVE else ('Y' if controls[m]>0 else 'N')
            r=rows[i,path]
            ok,msg=decisions[r['key']]
            reason=bool(ok and r['stop']=='eog' and len(r['ids'])>1)
            right=truth==r['choice']
            result=dict(key=r['key'],choice=r['choice'],right=right,reason=reason,
                        full=right and reason,stop=r['stop'])
            if m in LIVE:
                result.update(ms=r['ms'],first=r['first'],prep=r['prep'],big_ms=r['big_ms'],
                              visible=r['visible'],gap=r['gap'])
            answers[m]=result
        texts={r['key']:dict(text=r['text'],review=decisions[r['key']][1]) for r in
               [rows[i,a] for a in 'BYN']}
        records.append(dict(i=i,question=q,truth=truth,group=group,rubric=rubric,
                            answers=answers,texts=texts))
    return records


def group_stats(records,method):
    a=[row['answers'][method] for row in records]
    total=lambda field:sum(x[field] for x in a)
    both=lambda field:sum(x[field] and y[field] for x,y in zip(a[::2],a[1::2],strict=True))
    out=dict(n=len(a),right=total('right'),decisions_both=both('right'),full=total('full'),
             pairs=both('full'),lost_reason=total('right')-total('full'),cap=sum(x['stop']=='cap' for x in a))
    if method in LIVE:
        out.update(seconds=round(total('ms')/1000,4),per_min=round(60000*total('full')/total('ms'),3),
                   first_med_ms=round(median(x['first'] for x in a),3),
                   read_s=round(total('big_ms')/1000,4) if method in 'BL' else 0,
                   visible=total('visible'),after_first=round((total('visible')-len(a))*1000/(total('ms')-total('first')),3))
    return out


def summarize(records):
    groups={}
    for g in GROUPS:
        chosen=[x for x in records if g=='all' or x['group']==g]
        groups[g]={m:group_stats(chosen,m) for m in ALL}
    a=groups['all']
    l=a['L']
    criteria=dict(vs_small=l['pairs']>=a['S']['pairs']+2,vs_local=l['pairs']>=a['W']['pairs']+2,
                  vs_swap=l['pairs']>=a['X']['pairs']+3,vs_big=l['pairs']>=a['B']['pairs']-1,
                  time=l['seconds']<=.8*a['B']['seconds'],useful_rate=l['per_min']>=a['S']['per_min'])
    changes={}
    for m in ALL:
        pairs_=[(x['answers'][m],x['answers']['L']) for x in records]
        changes[m]=dict(flipped=sum(x['choice']!=y['choice'] for x,y in pairs_),
                        gained=sum(not x['full'] and y['full'] for x,y in pairs_),
                        lost=sum(x['full'] and not y['full'] for x,y in pairs_))
    return dict(groups=groups,learned_vs=changes,criteria=criteria,advance=all(criteria.values()),records=records)


def result(d,tokenizer,review=HERE/'decisions.tsv'):
    rows=paths(d,tokenizer)
    return summarize(grade(rows,gradebook(review,rows)))


if __name__=='__main__':
    print(json.dumps(result(*map(Path,sys.argv[1:])),indent=2,ensure_ascii=False))
