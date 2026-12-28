"""Recheck all outputs and count results without running the neural models."""
from pathlib import Path
import hashlib
import json
import sys
import csv
import statistics
from run101 import (ROOT,BASE,ARMS,MODELS,cases,schedule,position,read,train,write,parse,direct,sha)
from launch98 import chat


def digest(i,text):
    return hashlib.sha256(f'101/{i}/{text}'.encode()).hexdigest()[:8]


def get(d,name):
    return [json.loads(line) for line in (d/name).read_text().splitlines()]


def hidden(d):
    rows=get(d,'trace.jsonl')
    for i,t in enumerate(cases()):
        subset=[r for r in rows if r['i']==i]
        if len(subset)!=len(ARMS):
            continue
        print(i,t['request'],t['key'])
        print(t['source'])
        answers={(digest(i,r['text']),r['text']) for r in subset}
        for k,s in sorted(answers):
            print(k,repr(s))


def verify(r,t,model,rev=False):
    m=r['m']
    assert r['ns']>0
    r['ms']=r['ns']/1e6
    if m=='q':
        assert not rev
        a=r.pop('response')
        assert a['digest']==hashlib.sha256(chat('q',direct(t['request'],t['source']))).hexdigest()
        raw=bytes.fromhex(a['hex'])
        assert r['text']==raw.decode(errors='replace').strip()
        assert a['end_ns']==r['ns'] and a['stop'] in ('eog','cap')
        assert len(a['events'])<=96
        assert (not raw and not a['events']) or (a['events'][-1][1]==len(raw) and a['events'][-1][2]<=r['ns'])
        r['stop']=a['stop']
        r['prompt']=a['prompt']
        r['tokens']=len(a['events'])
        return
    assert len(r['picks'])==2 and 0<r['read_ns']<=r['ns']
    r['values']=[x['value'] for x in r['picks']]
    if m=='given':
        assert not rev and r['values']==t['key']
    else:
        if m=='order':
            assert r['picks']==position(t['name'],t['source'])
        for p in r['picks']:
            if p['value'] is None:
                assert p['span'] is None
            else:
                a,b=p['span']
                assert 0<=a<b<=len(t['source']) and p['value']==t['source'][a:b]
    name,roles=parse(t['request'])
    if rev:
        roles.reverse()
    answer,_=write(model,[[name,q,v] for q,v in zip(roles,r['values'],strict=True)])
    assert r['text']==answer


def load(web,d):
    ts=cases()
    rows=get(d,'trace.jsonl')
    follow=get(d,'reverse.jsonl')
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and meta['lock']==sha(ROOT/'lock.sha256')
    assert meta['fit']==sha(d/'fit.json') and json.loads((d/'fit.json').read_text())['lock']==sha(ROOT/'fit.sha256')
    assert meta['models']=={k:list(v) for k,v in MODELS.items()}
    assert all(sha(d/name)==checksum for name,checksum in meta['raw'].items())
    assert [(r['i'],r['m']) for r in rows]==schedule(ts)
    assert [(r['i'],r['m']) for r in follow]==[(i,m) for i in range(len(ts)) for m in ('order','qa','joint')]
    model=train(read(web,'train'))
    reverse={}
    for r in follow:
        verify(r,ts[r['i']],model,True)
        reverse[r['i'],r['m']]=r['values'][::-1]
    for r in rows:
        i,m=r['i'],r['m']
        t=ts[i]
        r['id']=digest(i,r['text'])
        verify(r,t,model)
        if (i,m) in reverse:
            r['reverse']=reverse[i,m]
        if m!='q':
            r['exact']=r['values']==t['key']
    return ts,rows


def summary(ts,rs):
    win={r['i'] for r in rs if r['passed']}
    out=dict(n=len(rs),passed=len(win),pairs=sum(i%2==0 and i+1 in win for i in win),
             faithful=sum(r['faithful'] for r in rs),missing=sum(None in ts[i]['key'] for i in win),
             omitted=sum('O' in r['code'] for r in rs),wrong=sum('X' in r['code'] for r in rs),
             prose=sum('P' not in r['code'] for r in rs),caps=sum(r.get('stop')=='cap' for r in rs),
             median_ms=round(statistics.median(r['ms'] for r in rs),5),
             seconds=round(sum(r['ns'] for r in rs)/1e9,6))
    if 'values' in rs[0]:
        fields=[(v,k) for r in rs for v,k in zip(r['values'],ts[r['i']]['key'])]
        out.update(fields=sum(v==k for v,k in fields),both=sum(r['exact'] for r in rs),
                   strict=sum(r['exact'] and r['passed'] for r in rs),
                   false_unknown=sum(v is None and k is not None for v,k in fields),
                   false_name=sum(v is not None and k is None for v,k in fields),
                   wrong_value=sum(v!=k and None not in (v,k) for v,k in fields),
                   swapped=sum(not r['exact'] and r['values'][::-1]==ts[r['i']]['key'] for r in rs),
                   positions=sum(r['positions'] for r in rs),read_s=round(sum(r['read_ns'] for r in rs)/1e9,6))
    if 'reverse' in rs[0]:
        out.update(changed=sum(r['values']!=r['reverse'] for r in rs),
                   rev_exact=sum(r['reverse']==ts[r['i']]['key'] for r in rs),
                   stable=sum(r['exact'] and r['values']==r['reverse'] for r in rs))
    return out


def score(web,d):
    ts,rows=load(web,d)
    grades={}
    with (ROOT/'review.tsv').open() as f:
        for key,code,note in csv.reader(f,delimiter='\t'):
            assert key not in grades and (code=='+' or code and set(code)<=set('OXP')) and note
            grades[key]=(code,note)
    assert {r['id'] for r in rows}==set(grades)
    assert len(grades)==len({(r['i'],r['text']) for r in rows})
    for r in rows:
        r['code'],r['note']=grades[r['id']]
        r['faithful']=not set(r['code'])&set('OX')
        r['passed']=r['code']=='+' and r.get('stop')!='cap'
    groups={}
    for m in ARMS:
        rs=[r for r in rows if r['m']==m]
        groups[m]={'all':summary(ts,rs)}
        for group in ('new','familiar','roles','order','correction','withdrawal'):
            groups[m][group]=summary(ts,[r for r in rs if group in (ts[r['i']]['group'],ts[r['i']]['kind'])])
    a=groups['joint']['all']
    q=groups['q']['all']
    gates=dict(overall=a['passed']>=26,new=groups['joint']['new']['passed']>=12,
               pairs=a['pairs']>=12,unknown=a['missing']>=3,qwen=a['passed']>=q['passed']-2,
               stable=a['stable']>=24,position=a['passed']>=groups['order']['all']['passed']+8,
               time=a['seconds']<q['seconds']/2)
    return dict(groups=groups,gates=gates,inputs=ts,rows=rows)


if __name__=='__main__':
    paths=list(map(Path,sys.argv[1:]))
    if len(paths)==1:
        hidden(paths[0])
    else:
        print(json.dumps(score(*paths),ensure_ascii=False,separators=(',',':')))
