"""Audit the follow-up using byte-identical historical reviews and explicit new judgements."""
from pathlib import Path
import json
import sys
import hashlib
import csv
from statistics import median

ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT.parent/d) for d in ('current','writers','binding')]
from read100 import direct,cases,sha,train,read,write,parse,chat


def recount(web,d):
    tasks=cases()
    writer=train(read(web,'train'))
    previous=json.loads((ROOT.parent/'current/results.json').read_text())
    assert tasks==previous['inputs']
    historical={(r['i'],r['text']):r['code'] for r in previous['rows']}
    q={r['i']:r for r in previous['rows'] if r['arm']=='q'}
    extra={}
    if (ROOT/'extra.tsv').exists():
        with (ROOT/'extra.tsv').open() as f:
            extra={int(i):(code,note) for i,code,note in csv.reader(f,delimiter='\t')}
    rows=[]
    for s in (d/'route.jsonl').read_text().splitlines():
        r=json.loads(s)
        i=r['i']
        t=tasks[i]
        answer=r['answer']
        text=answer['text']
        assert r['agree']==(r['a']==r['b'])
        assert 0<r['check_ns']<=r['ns']
        if r['agree']:
            name,roles=parse(t['request'])
            assert [p['value'] for p in answer['picks']]==r['a']
            assert text==write(writer,[[name,k,v] for k,v in zip(roles,r['a'],strict=True)])[0]
        else:
            a=answer['response']
            assert a['digest']==hashlib.sha256(chat('q',direct(t['request'],t['source']))).hexdigest()
            assert text==bytes.fromhex(a['hex']).decode(errors='replace').strip()
            assert r['check_ns']+answer['ns']<=r['ns'] and a['stop']=='eog'
        if (i,text) in historical:
            code=historical[i,text]
        else:
            code,note=extra.pop(i)
            assert note and code in ('+','X','XP','P','O','OP')
        rows.append(dict(i=i,agree=r['agree'],first=r['a'],realigned=r['b'],text=text,
                         key=t['key'],exact=r['a']==t['key'],code=code,ms=r['ns']/1e6,
                         checks=r['check_ns']/1e6,same_as_direct=text==q[i]['text']))
    assert not extra and sorted(r['i'] for r in rows)==list(range(32))
    ok={r['i'] for r in rows if r['code']=='+'}
    return dict(n=len(rows),agree=sum(r['agree'] for r in rows),
                accepted_errors=sorted(r['i'] for r in rows if r['agree'] and not r['exact']),
                first_exact=sum(r['exact'] for r in rows),passed=len(ok),
                factual=sum(r['code'] in ('+','P') for r in rows),
                pairs=sum(i in ok and i+1 in ok for i in range(0,32,2)),
                fallback_matches=sum(r['same_as_direct'] and not r['agree'] for r in rows),
                seconds=sum(r['ms'] for r in rows)/1000,checks_s=sum(r['checks'] for r in rows)/1000,
                median_ms=median(r['ms'] for r in rows),
                trace=sha(d/'route.jsonl'),rows=sorted(rows,key=lambda r:r['i']))


if __name__=='__main__':
    print(json.dumps(recount(*map(Path,sys.argv[1:])),separators=(',',':')))
