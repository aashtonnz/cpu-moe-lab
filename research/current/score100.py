"""Replay the digit decisions and the writer. No weights needed for recounting."""
import csv
import statistics
from read100 import (Path,ROOT,MODELS,sha,sys,json,hashlib,train,read,write,cases,parse,chat,
                     direct,spans,statements,verify,choice,decide)
from run100 import BASE,ARMS,jobs


def identity(i,text):
    return hashlib.sha256(f'{i}|{text}'.encode()).hexdigest()[:8]


def digest(m,body):
    return hashlib.sha256(chat(m.lower(),body)).hexdigest()


def trace(d):
    return [json.loads(s) for s in (d/'raw.jsonl').read_text().splitlines()]


def hidden(d):
    rows=trace(d)
    for i,t in enumerate(cases()):
        replies={identity(i,r['text']):r['text'] for r in rows if r['i']==i}
        if sum(r['i']==i for r in rows)<len(ARMS):
            continue
        print(i,t['name'],t['key'])
        print(t['source'])
        for key in sorted(replies):
            print(key,repr(replies[key]))


def unpack(web,d):
    tasks=cases()
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and meta['lock']==sha(ROOT/'lock.sha256')
    assert meta['trace']==sha(d/'raw.jsonl')
    assert meta['models']=={k:list(v) for k,v in MODELS.items()}
    model=train(read(web,'train'))
    rows=trace(d)
    assert [(r['i'],r['arm']) for r in rows]==jobs(len(tasks))
    for r in rows:
        i,m=r['i'],r['arm']
        t=tasks[i]
        name,roles=parse(t['request'])
        r['group']=t['group']
        r['key']=identity(i,r['text'])
        r['ms']=r['ns']/1e6
        assert r['ms']>0
        if m in ('q','l'):
            a=r.pop('response')
            assert a['digest']==digest(m,direct(t['request'],t['source']))
            raw=bytes.fromhex(a['hex'])
            assert raw.decode(errors='replace').strip()==r['text'] and a['end_ns']==r['ns']
            assert a['stop'] in ('eog','cap') and len(a['events'])<=96
            assert (not a['events'] and not raw) or (a['events'][-1][1]==len(raw) and a['events'][-1][2]<=a['end_ns'])
            r.update(prompt=a['prompt'],stop=a['stop'],generated=len(a['events']))
            continue
        if m=='given':
            assert r['values']==t['key']
        else:
            opts=spans(name,t['source'])
            assert r['options']==opts
            assert len(r['scores'])==2
            if m=='judge':
                assert statements(model,name,roles,opts)==r['claims']
                assert all(len(row)==len(opts)-1 and all(0<=v<=1 for v in row) for row in r['scores'])
                picks=verify(r['scores'])
                r['top']=[opts[1+k]['value'] for k in decide(r['scores'])] if len(opts)>1 else [None,None]
            else:
                assert r['digest']==digest(m,choice(t['request'],t['source'],opts))
                assert all(len(row)==len(opts) for row in r['scores'])
                picks=decide(r['scores'])
            assert r['picks']==picks and r['values']==[opts[p]['value'] for p in picks]
            for o in opts:
                for x,y in o['offsets']:
                    assert t['source'][x:y]==o['value']
        fs=[[name,role,v] for role,v in zip(roles,r['values'],strict=True)]
        assert write(model,fs)==(r['text'],r['steps'])
        assert 0<r['read_ns']<=r['ns']
        r['right']=[v==gold for v,gold in zip(r['values'],t['key'],strict=True)]
    return tasks,rows


def summary(tasks,rs):
    passed={r['i'] for r in rs if r['passed']}
    secs=sum(r['ns'] for r in rs)/1e9
    out=dict(n=len(rs),passed=len(passed),faithful=sum(r['faithful'] for r in rs),
             prose=sum('P' not in r['code'] for r in rs),
             omitted=sum('O' in r['code'] for r in rs),wrong=sum('X' in r['code'] for r in rs),
             caps=sum(r.get('stop')=='cap' for r in rs),
             missing=sum(i in passed and None in tasks[i]['key'] for i in passed),
             pairs=sum(i%2==0 and i+1 in passed for i in passed),
             median_ms=round(statistics.median(r['ms'] for r in rs),4),
             seconds=round(secs,6),accepted_min=round(60*len(passed)/secs,2))
    if 'values' in rs[0]:
        out['fields']=sum(sum(r['right']) for r in rs)
        out['both']=sum(all(r['right']) for r in rs)
        out['swapped']=[r['i'] for r in sorted(rs,key=lambda x:x['i'])
                        if not all(r['right']) and r['values'][::-1]==tasks[r['i']]['key']]
        out['read_s']=round(sum(r['read_ns'] for r in rs)/1e9,6)
        pairs=[(v,gold) for r in rs for v,gold in zip(r['values'],tasks[r['i']]['key'])]
        out['false_unknown']=sum(v is None and g is not None for v,g in pairs)
        out['false_known']=sum(v is not None and g is None for v,g in pairs)
        out['wrong_name']=sum(v is not None and g is not None and v!=g for v,g in pairs)
    if 'prompt' in rs[0]:
        out['prompt']=sum(r['prompt'] for r in rs)
        out['generated']=sum(r.get('generated',2) for r in rs)
    return out


def score(web,d):
    tasks,rows=unpack(web,d)
    with (ROOT/'review.tsv').open() as f:
        grades={}
        for key,code,note in csv.reader(f,delimiter='\t'):
            assert key not in grades and (code=='+' or code and set(code)<=set('OXP')) and note
            grades[key]=(code,note)
    assert {r['key'] for r in rows}==set(grades)
    for r in rows:
        r['code'],r['note']=grades[r['key']]
        r['faithful']=not set(r['code'])&set('OX')
        r['passed']=r['code']=='+' and r.get('stop')!='cap'
    groups={}
    for m in ARMS:
        rs=[r for r in rows if r['arm']==m]
        groups[m]={'all':summary(tasks,rs)}
        for g in ('roles','correction','denial','withdrawal'):
            groups[m][g]=summary(tasks,[r for r in rs if r['group']==g])
    base=groups['q']['all']
    for m in ('judge','L','Q'):
        z=groups[m]['all']
        z['retain']=(z['passed']>=max(26,base['passed']-2) and z['missing']>=3 and
                     z['pairs']>=12 and z['seconds']<=.75*base['seconds'])
    js=[r for r in rows if r['arm']=='judge']
    known=[(r,j,v) for r in js for j,v in enumerate(tasks[r['i']]['key']) if v is not None]
    diagnostic=dict(known=len(known),available=sum(any(o['value']==v for o in r['options']) for r,j,v in known),
                    ranked=sum(r['top'][j]==v for r,j,v in known),
                    high_multiple=sum(sum(z>=.80 for z in r['scores'][j])>1 for r,j,v in known))
    return dict(groups=groups,diagnostic=diagnostic,inputs=tasks,rows=rows)


if __name__=='__main__':
    paths=list(map(Path,sys.argv[1:]))
    if len(paths)==1:
        hidden(paths[0])
    else:
        print(json.dumps(score(*paths),ensure_ascii=False,separators=(',',':')))
