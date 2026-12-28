"""Verify the raw trace and hide method, codes and timings for the quality review."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from launch import CAP,HERE,SHA,jobs,sha,stream

CODE=re.compile(b'@([ABCD])')


def expand(raw,notes):
    return CODE.sub(lambda m:notes[m[1][0]-65].encode(),raw)


def identify(i,text):
    return hashlib.sha256((str(i)+'/'+text).encode()).hexdigest()[:10]


def decode(i,m,notes,line,tag):
    key,n,stop,ms,peak,source,display,steps=line.split('\t')
    assert key==tag and 0<int(n)<=2048-CAP and float(ms)>0 and int(peak)>0
    assert math.isfinite(float(ms)) and stop in ('length','eog')
    raw,visible=bytes.fromhex(source),bytes.fromhex(display)
    assert (expand(raw,notes) if m=='plan' else raw)==visible
    events=[]
    ids=[]
    for t in steps.split(','):
        if not t:
            continue
        token,a,b,at=t.split(':')
        a,b,at=int(a),int(b),float(at)
        assert int(token)>=0 and 0<=a<=len(raw) and 0<=b<=len(visible) and 0<=at<=float(ms)
        if events:
            assert all(l<=h for l,h in zip(events[-1],(a,b,at)))
        part=raw[:a]
        if m=='plan':
            # A trailing marker awaits one more byte.
            match=re.search(b'@+$',part)
            if match:
                part=part[:-1]
            part=expand(part,notes)
        assert part==visible[:b]
        events.append((a,b,at))
        ids.append(int(token))
    assert len(events)<=CAP and (stop=='length')==(len(events)==CAP)
    assert (events[-1][0] if events else 0)==len(raw)
    text=visible.decode(errors='replace')
    valid=(stop=='eog' and bool(text.strip()) and '\ufffd' not in text)
    return dict(i=i,method=m,key=identify(i,text),text=text,raw=raw.decode(errors='replace'),
                valid=valid,stop=stop,n=int(n),ms=float(ms),peak=int(peak),events=events,ids=ids)


def read(folder):
    meta=json.loads((folder/'meta.json').read_text())
    assert meta['weights']==SHA and meta['cap']==CAP and meta['lock']==sha(HERE/'lock.sha256')
    for line in (HERE/'lock.sha256').read_text().splitlines():
        h,p=line.split()
        assert sha(HERE.parents[1]/p)==h,p
    assert meta['inputs']==hashlib.sha256(stream()).hexdigest()
    if (folder/'requests.in').exists():
        assert sha(folder/'requests.in')==meta['inputs']
    results={}
    for job,line in zip(jobs(),(folder/'trace.tsv').read_text().splitlines(),strict=True):
        tag,i,m,notes,_=job
        v=decode(i,m,notes,line,tag)
        if i>=0:
            assert (i,m) not in results
            results[i,m]=v
    assert len(results)==48
    return results


def masked(results):
    from cases91 import cases
    items=cases()
    for i,r in enumerate(items):
        print(f'\n{i} {r["name"]} · {r["value"]} · {r["rubric"]}')
        unique={v['key']:v['text'] for (j,_),v in results.items() if j==i}
        for k,s in sorted(unique.items()):
            print(k,repr(s))


if __name__=='__main__':
    masked(read(Path(sys.argv[1])))
