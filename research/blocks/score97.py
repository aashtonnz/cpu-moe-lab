"""Audit each assignment, recompute visible-token timing and join blind grades."""
import csv
import hashlib
import json
import statistics as stats
import sys
from decode97 import ROOT,sha,Path,Tokenizer,POLICY,MASK,STOP,LIMIT,prompt
from launch97 import jobs,tasks,question
from convert97 import MODELS


def records(d):
    meta=json.loads((d/'meta.json').read_text())
    assert meta['trace']==sha(d/'trace.jsonl') and meta['manifest']==sha(ROOT/'lock.sha256')
    assert meta['sources']=={k:list(v) for k,v in MODELS.items()}
    for line,(model,i,v,method) in zip((d/'trace.jsonl').read_text().splitlines(),jobs(),strict=True):
        row=json.loads(line)
        assert (row['i'],row['v'],row['method'])==(i,v,method)
        row['key']=hashlib.sha256(f"97/{i}/{v}/{row['text']}".encode()).hexdigest()[:10]
        yield row


def review():
    items={}
    with (ROOT/'review.tsv').open() as f:
        for k,label,note in csv.reader(f,delimiter='\t'):
            assert k not in items and label in ('ok','miss') and note
            items[k]=(label,note)
    return items


def audit(r,tok,ref):
    mode=r['method']
    c=tasks()[r['i']]
    ids=tok.encode(prompt(question(c,r['v'])),add_special_tokens=False).ids
    n=len(ids)
    assert r['prompt']==n
    assignments={}
    prev=0
    prefix=[]
    first=None
    pending=0
    frames=[]
    for e in r['events']:
        assert 0<e['forward']<=e['ms']-prev+.01 and e['ms']<=r['total']
        prev=e['ms']
        pos=e['pos']
        if mode!='serial':
            assert e['count']==32 and pos%32==0 and pos<=n+len(prefix)
            if e['kind']=='fill':
                assert e['put']
                width,cut=POLICY[mode]
                assert len({a[0]//width for a in e['put']})==1
                for j,t,p in e['put']:
                    assert pos<j<pos+32 and 0<=p<=1
                    assert len(e['put'])==1 or p>=cut-1.e-7
            else:
                assert e['kind'] in ('cache','read')
                assert all(j in assignments for j in range(n,pos+32))
                assert all(a[0]==pos+32 for a in e['put'])
        else:
            assert e['kind'] in ('read','next') and len(e['put'])==1
            assert e['put'][0][0]==pos+e['count']
        for j,t,*_ in e['put']:
            assert j>=n and j not in assignments and t!=MASK
            assignments[j]=t
        while n+len(prefix) in assignments and len(prefix)<LIMIT:
            t=assignments[n+len(prefix)]
            if t==STOP:
                break
            prefix.append(t)
        assert prefix==r['ids'][:len(prefix)] and len(prefix)==e['stable']
        if first is None:
            s=tok.decode(prefix,skip_special_tokens=True).lstrip().rstrip('\ufffd')
            if s:
                first=(e['ms'],s)
        pending=max(pending,sum(j>=n+len(prefix) for j in assignments))
        frames.append([round(e['ms']),len(prefix),len(assignments)])
    assert r['ids']==prefix and tok.decode(prefix,skip_special_tokens=True).strip()==r['text']
    assert (len(prefix)==LIMIT and r['stop']=='cap') or (assignments[n+len(prefix)]==STOP and r['stop']=='end')
    visible=ref.encode(r['text'],add_special_tokens=False)
    ms,initial=first or (r['total'],'')
    assert initial.strip()=='' or r['text'].startswith(initial.rstrip())
    after=sum(a>=len(initial) for a,b in visible.offsets)
    return dict(i=r['i'],v=r['v'],method=mode,key=r['key'],prompt=n,text=r['text'],
                stop=r['stop'],visible=len(visible.ids),native=len(prefix),after=after,
                first_ms=ms,total_ms=r['total'],peak_pending=pending,frames=frames)


def group(rows,raw):
    wins={(r['i'],r['v']) for r in rows if r['grade']=='ok'}
    events=[e for x in raw for e in x['events']]
    total=sum(r['total_ms'] for r in rows)/1000
    later=sum(r['total_ms']-r['first_ms'] for r in rows)/1000
    count=sum(r['visible'] for r in rows)
    fills=[e for e in events if e['kind']=='fill']
    return dict(passed=len(wins),pairs=sum((i,'a') in wins and (i,'b') in wins for i in range(6)),
                cap=sum(r['stop']=='cap' for r in rows),seconds=round(total,3),
                first_ms=round(stats.median(r['first_ms'] for r in rows),1),
                visible=count,overall=round(count/total,2),
                writing=round(sum(r['after'] for r in rows)/later,2) if later>.01 else None,
                complete_in_first=sum(r['after']==0 for r in rows),
                passes=len(events),fills=len(fills),cache=sum(e['kind']=='cache' for e in events),
                read=sum(e['kind']=='read' for e in events),
                places=sum(len(e['put']) for e in fills),
                discarded=sum(len(e['put']) for e in events)-sum(r['native']+(r['stop']=='end') for r in rows),
                work=sum(e['count'] for e in events),
                fill_ms=round(stats.median(e['forward'] for e in fills),2) if fills else None,
                forward_seconds=round(sum(e['forward'] for e in events)/1000,3))


def measure(d,weights,ref_path):
    assert sha(ref_path)=='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
    ref=Tokenizer.from_file(str(ref_path))
    models={}
    for m in MODELS:
        path=weights/(m+'.json')
        assert sha(path)==MODELS[m][-1]
        models[m]=Tokenizer.from_file(str(path))
    grades=review()
    raw=list(records(d))
    assert set(grades)=={r['key'] for r in raw}
    rows=[]
    groups={}
    for mode in POLICY:
        subset=[r for r in raw if r['method']==mode]
        local=[]
        for r in subset:
            item=audit(r,models['serial' if mode=='serial' else 'block'],ref)
            item['grade'],item['note']=grades[r['key']]
            local.append(item)
        rows.extend(local)
        groups[mode]=group(local,subset)
    return dict(groups=groups,rows=rows)


if __name__=='__main__':
    d=Path(sys.argv[1])
    if len(sys.argv)==2:
        for i,v,key,text in sorted({(r['i'],r['v'],r['key'],r['text']) for r in records(d)}):
            print(i,v,key,repr(text))
    else:
        print(json.dumps(measure(d,*map(Path,sys.argv[2:])),separators=(",",":"),ensure_ascii=False))
