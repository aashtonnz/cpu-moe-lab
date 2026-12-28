"""Recompute all questions, arithmetic results, sources and promotion criteria."""
import hashlib,math,statistics,os,subprocess
from collections import Counter
from run import jobs,ARMS,BASE,Path,json,sha,ROOT,sys,MODELS
from cases import normal,cases,STEPS,nums
from engine102 import prompt
from reader import TYPES


def verify_manifest(name):
    for line in (ROOT/(name+'.sha256')).read_text().splitlines():
        digest,file=line.split()
        assert sha(ROOT.parents[1]/file)==digest,file


def tokenize(weights,release):
    path=weights/MODELS['q'][2]
    assert sha(path)==MODELS['q'][3]
    texts=[prompt(t['doc'],t['q']) for s in cases() for t in s['turns']]
    sep=b'<|endoftext|>'
    assert all(sep not in p for p in texts)
    raw=subprocess.check_output([release/'llama-tokenize','-m',path,'--ids','--no-bos',
        '--stdin','--no-escape','--log-disable'],input=sep.join(texts),
        env=dict(os.environ,LD_LIBRARY_PATH=str(release)))
    counts=[0]
    for n in json.loads(raw):
        if n==151643:
            counts.append(0)
        else:
            counts[-1]+=1
    assert len(counts)==50
    return counts


def replay(d):
    verify_manifest('fit')
    verify_manifest('lock')
    meta=json.loads((d/'meta.json').read_text())
    fit=json.loads((d/'fit.json').read_text())
    assert fit['manifest']==sha(ROOT/'fit.sha256')
    assert fit['ids']==sha(d/'ids.json')
    assert meta['base']==BASE and meta['qwen']==list(MODELS['q'])
    assert meta['lock']==sha(ROOT/'lock.sha256') and meta['trace']==sha(d/'trace.jsonl')
    counts=json.loads((d/'tokens.json').read_text())
    rows=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
    assert [(r['i'],r['j'],r['m']) for r in rows]==jobs()
    ts=cases()
    spans={(r['i'],r['j']):r['answer'] for r in rows if r['m']=='span'}
    for r in rows:
        i,j,m=r['i'],r['j'],r['m']
        t=ts[i]['turns'][j]
        doc=t['doc']
        assert r['ns']>0
        r['ms']=r['ns']/1e6
        r['step']=t['step']
        r['pass']=normal(r['answer']) in set(map(normal,t['answers']))
        if m=='qwen':
            a=r['call']
            assert a['n']==counts[5*i+j] and a['reset'] and a['common']==a['kept']==0
            assert a['prompt']==hashlib.sha256(prompt(doc,t['q'])).hexdigest()
            assert a['stop'] in ('eog','length') and len(a['ids'])==len(a['arrivals'])<=24
            assert sorted(a['arrivals'])==a['arrivals'] and max(a['arrivals'],default=0)<=a['internal_ms']
            assert a['internal_ms']<=r['backend_ns']/1e6+.01 and r['ns']>=r['backend_ns']
            assert r['answer']==bytes.fromhex(a['hex']).decode(errors='replace').strip()
            r['pass'] &= a['stop']=='eog'
        elif m=='span':
            assert r['answer']==(doc[slice(*r['span'])] if r['span'] else 'UNKNOWN')
        else:
            assert r['copy']==spans[i,j]
            probs=r['prob']
            assert abs(sum(probs)-1)<1e-5 and min(probs)>=0
            act=r['action']
            assert act==TYPES[probs.index(max(probs))]
            chosen=[]
            if act in ('gap','sum'):
                a,b=r['sources']
                assert a[0]<b[0] and all(tuple(z) in nums(doc) and int(doc[z[0]:z[1]].replace(',',''))==z[2] for z in (a,b))
                chosen=[a[2],b[2]]
                assert r['answer']==str(sum(chosen) if act=='sum' else abs(a[2]-b[2]))
            else:
                assert r['answer']==(r['copy'] if act=='copy' else 'UNKNOWN')
            r['right_action']=act==t['operation']
            r['grounded']=r['pass'] and r['right_action'] and sorted(chosen)==sorted(t['values'])
            if t['values']:
                ns=nums(doc)
                r['first_two']=abs(ns[0][2]-ns[1][2])==int(t['answers'][0])
    return rows


def stats(rs):
    ms=sorted(r['ms'] for r in rs)
    return dict(n=len(rs),passed=sum(r['pass'] for r in rs),
                median_ms=round(statistics.median(ms),3),p90_ms=round(ms[math.ceil(.9*len(ms))-1],3),
                seconds=round(sum(r['ns'] for r in rs)/1e9,6),caps=sum(r.get('call',{}).get('stop')=='length' for r in rs))


def score(d):
    rows=replay(d)
    groups={}
    for m in ARMS:
        rs=[r for r in rows if r['m']==m]
        g=groups[m]={'all':stats(rs)}
        for step in STEPS:
            g[step]=stats([r for r in rs if r['step']==step])
        for part,indices in [('public',range(6)),('lab',range(6,10))]:
            g[part]=stats([r for r in rs if r['i'] in indices])
        g['arithmetic']=stats([r for r in rs if r['j'] in (1,2,3)])
        g['chains']=sum(all(r['pass'] for r in rs if r['i']==i and r['j']>0) for i in range(10))
        g['perfect']=sum(all(r['pass'] for r in rs if r['i']==i) for i in range(10))
    calc=[r for r in rows if r['m']=='learned' and 'first_two' in r]
    learned=[r for r in rows if r['m']=='learned']
    extra={key:sum(r[key] for r in calc) for key in ['grounded','right_action','first_two']}
    extra['actions']=dict(Counter(r['action'] for r in learned))
    extra['complete']=sum(all((r['pass'] if r['j']==4 else r['grounded'])
                 for r in learned if r['i']==i and r['j']>0) for i in range(10))
    extra['lost_lookup']=sum(r['pass'] and not next(y['pass'] for y in learned if y['i']==r['i'] and y['j']==0)
                            for r in rows if r['m']=='span' and r['j']==0)
    l,q,s=[groups[m] for m in ['learned','qwen','span']]
    gates=dict(extract=l['all']['passed']>=s['all']['passed']+10,direct=l['all']['passed']>=q['all']['passed']-2,
               lookup=extra['lost_lookup']<=1,grounded=extra['grounded']>=21,withdrawal=l['missing']['passed']>=7,
               complete=extra['complete']>=6,time=l['all']['seconds']<q['all']['seconds']/4)
    return dict(groups=groups,extra=extra,gates=gates,rows=rows)


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==2:
        print(json.dumps(tokenize(*args)))
    else:
        print(json.dumps(score(*args),ensure_ascii=False,separators=(',',':')))
