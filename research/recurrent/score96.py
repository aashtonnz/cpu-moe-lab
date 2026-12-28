"""Reconstruct jobs and score. Without a tokenizer show anonymous review items."""
import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path
from launch96 import ARCHIVE,CASES,MODELS,ROOT,jobs,sha


def records(d):
    meta=json.loads((d/'meta.json').read_text())
    assert meta['manifest']==sha(ROOT/'lock.sha256')
    for m in MODELS:
        run=meta['runs'][m]
        assert meta['models'][m]==list(MODELS[m])
        p=d/(m+'.tsv')
        assert sha(p)==run['output']
        h=hashlib.sha256()
        for line,(tag,prompt) in zip(p.read_text().splitlines(),jobs(m),strict=True):
            b=prompt.encode()
            h.update(f'{tag} {len(b)}\n'.encode()+b)
            name,n,stop,total,rss,hexbytes,events=line.split('\t')
            assert name==tag and 0<int(n)<1952
            if name=='warm':
                continue
            i,j=map(int,tag.split('-'))
            raw=bytes.fromhex(hexbytes)
            key=hashlib.sha256(f'96/{i}/'.encode()+raw.strip()).hexdigest()[:9]
            steps=[]
            for ev in events.split(',')[:-1]:
                tok,end,t=ev.split(':')
                steps.append((int(tok),int(end),float(t)))
            assert stop in ('cap','eog','turn') and len(steps)<=96
            assert stop!='cap' or len(steps)==96
            assert stop!='turn' or (m=='r' and b'\n\n' in raw)
            assert not steps or steps[-1][1]==len(raw)
            assert all(a[2]<b[2] and a[1]<=b[1] for a,b in zip(steps,steps[1:]))
            assert not steps or 0<steps[0][2]<=steps[-1][2]<=float(total)
            yield dict(model=m,i=i,long=j,key=key,prompt=int(n),stop=stop,kib=int(rss),
                       total=float(total),text=raw.decode().strip(),steps=steps,raw=raw)
        assert h.hexdigest()==run['input']


def grade(path):
    grades={}
    with path.open() as f:
        for key,kind,note in csv.reader(f,delimiter='\t'):
            assert key not in grades and note and kind in ('ok','stale','fail')
            grades[key]=(kind,note)
    return grades


def measure(row,tok):
    raw=row.pop('raw')
    events=row.pop('steps')
    row['native']=len(events)
    text=row['text']
    pieces=tok.encode(text,add_special_tokens=False)
    row['visible']=len(pieces.ids)
    for k,(_,end,t) in enumerate(events):
        first=raw[:end].decode(errors='ignore').lstrip()
        if first:
            row['first']=t
            row['later_native']=len(events)-1-k
            row['later']=sum(a>=len(first) for a,b in pieces.offsets)
            break
    else:
        row.update(first=None,later_native=0,later=0)
    return row


def summary(rows):
    assert sorted(x['i'] for x in rows)==list(range(12))
    wins={x['i'] for x in rows if x['grade']=='ok'}
    sec=sum(x['total'] for x in rows)/1000
    first=[x['first'] for x in rows if x['first'] is not None]
    gen=sec-sum(first)/1000
    def rate(field,t):
        return round(sum(x[field] for x in rows)/t,2)
    # Sensitivity only. Grant all capped answers a pass and check for unclosed reasoning.
    generous=wins|{x['i'] for x in rows if x['stop']=='cap'}
    accepted=sum(x['visible'] for x in rows if x['grade']=='ok')
    unclosed=sum(x['visible'] for x in rows if x['text'].startswith('<think>') and '</think>' not in x['text'])
    return dict(caps_forgiven_pairs=sum({i,i+1}<=generous for i in range(0,12,2)),
                accepted_tokens_per_s=round(accepted/sec,2),
                overall_without_open_thoughts=round((sum(x['visible'] for x in rows)-unclosed)/sec,2),
                pairs=sum(i in wins and i+1 in wins for i in range(0,12,2)),
                unchanged=sum(i%2==0 for i in wins),changed=sum(i%2 for i in wins),
                stale=sum(x['grade']=='stale' for x in rows),
                caps=sum(x['stop']=='cap' for x in rows),empty=12-len(first),
                prompt=[f(x['prompt'] for x in rows) for f in (min,max)],
                median_first_ms=round(statistics.median(first),2),
                seconds=round(sec,3),visible=sum(x['visible'] for x in rows),
                writing=rate('later',gen),native_writing=rate('later_native',gen),
                overall=rate('visible',sec))


def compute(d,tokenizer):
    from tokenizers import Tokenizer
    assert sha(tokenizer)=='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
    tok=Tokenizer.from_file(str(tokenizer))
    grades=grade(ROOT/'review.tsv')
    rows=list(records(d))
    assert set(grades)=={x['key'] for x in rows}
    for r in rows:
        measure(r,tok)
        r['grade'],r['note']=grades[r['key']]
        assert r['grade']!='stale' or r['i']%2
    groups={}
    for m in MODELS:
        for j in range(1 if m=='b' else 2):
            subset=[r for r in rows if (r['model'],r['long'])==(m,j)]
            groups[m+str(j)]=summary(subset)
    return dict(archive=len(tok.encode(ARCHIVE,add_special_tokens=False).ids),
                groups=groups,rows=rows)


if __name__=='__main__':
    folder=Path(sys.argv[1])
    if len(sys.argv)==2:
        for i,k,s in sorted({(x['i'],x['key'],x['text']) for x in records(folder)}):
            print(i,k,repr(s))
    else:
        print(json.dumps(compute(folder,Path(sys.argv[2])),ensure_ascii=False,indent=2))
