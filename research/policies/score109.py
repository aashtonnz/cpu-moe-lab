"""Validate events and evaluate stored rules without loading a language model."""
from run109 import *
from reference109 import expected
import statistics as stats,math
METHODS=['direct','reuse']
SPACE=[''.join(chars) for chars in itertools.product('01?', repeat=5)]
def docs():
    return json.loads((ROOT/'policies.json').read_text())
def common(a,b):
    return next((j for j,(u,v) in enumerate(zip(a,b)) if u!=v),min(len(a),len(b)))
def check_call(a,meta,prompt,last,m):
    assert digest(prompt)==a['sha']
    ids=a['ids']
    assert all(type(t)==int and 0<=t<151936 for t in ids+a['tokens'])
    assert len(ids)==a['n'] and 0<len(ids)<=256
    assert a['reuse']==min(len(ids)-1,common(ids,last))
    assert a['ns']>0 and a['rss']>0
    if m=='direct':
        scores=a['scores']
        assert len(scores)==3 and all(math.isfinite(x) for x in scores)
        j=max(range(3),key=lambda j:scores[j])
        assert a['tokens']==[meta['labels'][j]] and a['stop']=='choice'
        assert a['hex']=='YNU'[j].encode().hex()
    else:
        assert a['stop'] in ['end','cap'] and 0<len(a['tokens'])<=64
        if a['stop']=='cap':
            assert len(a['tokens'])==64
    return ids

def read(d):
    for name in ['design','lock']:
        for line in (ROOT/(name+'.sha256')).read_text().splitlines():
            h,file=line.split()
            assert sha(ROOT.parents[1]/file)==h,file
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and meta['model']==MODEL and meta['lock']==sha(ROOT/'lock.sha256')
    assert meta['events']==sha(d/'events.jsonl') and len(set(meta['labels']))==3
    assert meta['threads']==4 and meta['gpu'] is None
    items=docs()
    log=map(json.loads,(d/'events.jsonl').read_text().splitlines())
    out,entries={},{}
    for r,job in zip(log,jobs(items),strict=True):
        i,m,v,c,x=job
        assert all(r[f]==y for f,y in zip(('i','m','v','c','case'),job))
        if not v and not c:
            last=[]
        policy=intro(items[i],v)
        a=r['call']
        if m=='direct':
            prompt=direct_prompt(policy,x)
            assert r['key'] is None and a and r['answer']==bytes.fromhex(a['hex']).decode()
        else:
            prompt=compile_prompt(policy)
            key=digest((MODEL+meta['binary']).encode()+b'\0'+prompt)
            assert r['key']==key
            if not c:
                assert a and key not in entries
                rule=bytes.fromhex(a['hex']).decode(errors='replace')
                try:
                    table=parse(rule) if a['stop']=='end' else None
                except ValueError:
                    table=None
                entries[key]=dict(text=rule,table=table)
                assert json.loads((d/'memory'/(key+'.json')).read_text())==dict(key=key,table=table)
            else:
                assert a is None
            assert r['answer']==verdict(entries[key]['table'],x)
        if a:
            last=check_call(a,meta,prompt,last,m)
            assert r['ns']>=a['ns']
        assert r['ns']>0
        out[i,v,c,m]=r
    assert len(out)==192 and len(entries)==12
    return meta,out,entries

def time_curve(rows):
    costs=[]
    for n in range(1,9):
        costs.append({m:sum(r[m+'_ns'] for r in rows if r['c']<n)/1e9 for m in METHODS})
    crossover=next((j+1 for j in range(8) if all(a['reuse']<a['direct'] for a in costs[j:])),None)
    return dict(costs=costs,crossover=crossover)

def metrics(rows):
    result={}
    for m in METHODS:
        ok=lambda r:r[m]==r['gold']
        def subset(f):
            s=[r for r in rows if f(r)]
            return [sum(map(ok,s)),len(s)]
        first=[r[m+'_ns'] for r in rows if not r['c']]
        later=[r[m+'_ns'] for r in rows if r['c']]
        changed=[r for r in rows if r['v']==1 and r['gold']!=r['old']]
        right=sum(ok(r) and r['original_'+m]==r['old'] for r in changed)
        result[m]=dict(live=subset(lambda r:True),first=subset(lambda r:not r['c']),
                       initial=subset(lambda r:not r['v']),revised=subset(lambda r:r['v']),
                       full=subset(lambda r:'?' not in r['x']),unknown=subset(lambda r:r['gold']=='U'),
                       resolved=subset(lambda r:'?' in r['x'] and r['gold']!='U'),
                       false_yes=sum(r[m]=='Y' and r['gold']=='N' for r in rows),
                       changed=[right,len(changed)],seconds=(sum(first)+sum(later))/1e9,
                       first_ms=stats.median(first)/1e6,later_ms=stats.median(later)/1e6,
                       first_s=sum(first)/1e9,later_s=sum(later)/1e9)
    return result

def score(d):
    meta,events,entries=read(d)
    rows,versions=[],[]
    for i,item in enumerate(docs()):
        for v in [0,1]:
            for c,x in enumerate(item['cases']):
                row=dict(i=i,v=v,c=c,x=x,gold=expected(i,v,x),old=expected(i,0,x))
                for m in METHODS:
                    r=events[i,v,c,m]
                    row[m]=r['answer']
                    row[m+'_ns']=r['ns']
                    row['original_'+m]=events[i,0,c,m]['answer']
                rows.append(row)
            key=events[i,v,0,'reuse']['key']
            e=entries[key]
            wrong=[x for x in SPACE if verdict(e['table'],x)!=expected(i,v,x)]
            complete=[x for x in wrong if '?' not in x]
            live=rows[-8:]
            versions.append(dict(i=i,v=v,rule=e['text'],valid=e['table'] is not None,
              complete_errors=complete,all_errors=wrong,
              **{m:sum(r[m]==r['gold'] for r in live) for m in METHODS},**time_curve(live)))
    overall=metrics(rows)
    for m in METHODS:
        calls=[r['call'] for (*_,arm),r in events.items() if arm==m and r['call']]
        overall[m].update(calls=len(calls),positions=sum(a['n']-a['reuse'] for a in calls),
                          reused=sum(a['reuse'] for a in calls),generated=sum(len(a['tokens']) for a in calls))
    t=time_curve(rows)
    a,b=overall['direct'],overall['reuse']
    exact=sum(not v['complete_errors'] for v in versions)
    both=sum(r['reuse']==r['direct']==r['gold'] for r in rows)
    delta=b['seconds']/a['seconds']
    gates=dict(live=b['live'][0]>=.90*len(rows),relative=b['live'][0]>=a['live'][0],
               unknown=b['unknown'][0]>=.90*b['unknown'][1],exact=exact>=11,
               propagation=all(v['reuse']>=7 for v in versions),
               change=b['changed'][0]>=.90*b['changed'][1],
               four=t['crossover'] is not None and t['crossover']<=4,saving=delta<=.75)
    by_domain=[dict(i=i,**metrics([r for r in rows if r['i']==i]),
                    **time_curve([r for r in rows if r['i']==i])) for i in range(len(docs()))]
    return dict(overall=overall,exact=exact,gates=gates,save=1-delta,both=both,
                fixes=b['live'][0]-both,losses=a['live'][0]-both,
                all_wrong=sum(len(v['all_errors']) for v in versions),
                full_wrong=sum(len(v['complete_errors']) for v in versions),
                versions=versions,domains=by_domain,rows=rows,**t)

if __name__=='__main__':
    print(json.dumps(score(Path(sys.argv[1])),separators=(',',':')))
