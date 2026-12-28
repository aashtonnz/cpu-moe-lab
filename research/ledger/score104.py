"""Independent evidence replay, timing and grading."""
import hashlib,math,statistics,os,subprocess,re
from collections import Counter
from run104 import jobs,ARMS,BASE,Path,json,sha,ROOT,sys,MODELS
from cases104 import normal,cases,STEPS,nums
from engine102 import prompt
from index104 import Memory,query

EQ=re.compile(r'\s*([0-9,]+)\s*([-+−])\s*([0-9,]+)\s*=\s*([0-9,]+)\s*[.]?\s*')


def verify(name):
    for line in (ROOT/(name+'.sha256')).read_text().splitlines():
        digest,file=line.split()
        assert sha(ROOT.parents[1]/file)==digest,file


def tokenize(weights,release):
    path=weights/MODELS['q'][2]
    assert sha(path)==MODELS['q'][3]
    texts=[prompt(t['doc'],t['q']) for s in cases() for t in s['turns'] if t.get('direct',True)]
    sep=b'<|endoftext|>'
    assert all(sep not in p for p in texts)
    raw=subprocess.check_output([release/'llama-tokenize','-m',path,'--ids','--no-bos',
        '--stdin','--no-escape','--log-disable'],input=sep.join(texts),
        env=dict(os.environ,LD_LIBRARY_PATH=str(release)))
    sequences=[[]]
    for n in json.loads(raw):
        if n==151643:
            sequences.append([])
        else:
            sequences[-1].append(n)
    assert len(sequences)==54
    return sequences


def equation(t,answer):
    x=EQ.fullmatch(answer)
    if not x or not t['values'] or not all(normal(x[k]).isdigit() for k in [1,3,4]):
        return False
    a,b,y=[int(normal(x[k])) for k in (1,3,4)]
    plus=x[2]=='+'
    return (sorted([a,b])==sorted(t['values']) and plus==(t['op']=='sum')
            and y==(a+b if plus else a-b) and str(y)==t['gold'])


def replay(d):
    for name in ('design','lock','removal'):
        verify(name)
    meta=json.loads((d/'meta.json').read_text())
    assert meta['base']==BASE and meta['qwen']==list(MODELS['q'])
    assert meta['adapter']==json.loads((ROOT.parent/'quantities/recorded/fit.json').read_text())['head']
    assert meta['lock']==sha(ROOT/'lock.sha256') and meta['trace']==sha(d/'trace.jsonl')
    rows=[json.loads(s) for s in (d/'trace.jsonl').read_text().splitlines()]
    ts=cases()
    assert [(r['i'],r['j'],r['m']) for r in rows]==[(i,j,m) for i,m in jobs(ts) for j in range(len(ts[i]['turns']))]
    seqs=json.loads((d/'tokens.json').read_text())
    keys=[(i,j) for i,s in enumerate(ts) for j,t in enumerate(s['turns']) if t.get('direct',True)]
    tokens=dict(zip(keys,seqs,strict=True))
    copy={(r['i'],r['j']):r['copy'] for r in rows if r['m']=='previous'}
    for r in rows:
        i,j,m=r['i'],r['j'],r['m']
        if j==0:
            prior=[]
            mem=Memory()
        t=ts[i]['turns'][j]
        doc=t['doc']
        assert r['ns']>0
        r['ms']=r['ns']/1e6
        r['step']=t['step']
        r['direct']=t.get('direct',True)
        r['pass']=normal(r['answer'])==normal(t['gold'])
        r['decline']=normal(r['answer'])=='unknown'
        selected=[]
        operator=None
        if m=='qwen':
            a=r['call']
            ids=tokens[i,j]
            prefix=next((k for k,(x,y) in enumerate(zip(prior,ids)) if x!=y),min(len(prior),len(ids)))
            assert (a['n'],a['reset'],a['common'],a['kept'])==(len(ids),not prior,prefix,min(prefix,len(ids)-1)//32*32)
            assert a['prompt']==hashlib.sha256(prompt(doc,t['q'])).hexdigest()
            assert a['stop'] in ('eog','length') and len(a['ids'])==len(a['arrivals'])<=24
            assert sorted(a['arrivals'])==a['arrivals'] and max(a['arrivals'],default=0)<=a['internal_ms']
            assert a['internal_ms']<=r['pipe_ns']/1e6+.01 and r['ns']>=r['pipe_ns']
            assert r['answer']==bytes.fromhex(a['hex']).decode(errors='replace').strip()
            r['pass'] &= a['stop']=='eog'
            prior=ids
        elif m=='previous':
            operator=r['action']
            assert operator==('copy','missing','gap','sum')[r['prob'].index(max(r['prob']))]
            if operator in ('sum','gap'):
                assert all(tuple(z) in nums(doc) for z in r['sources'])
                selected=[z[2] for z in r['sources']]
            else:
                assert r['answer']==(r['copy'] if operator=='copy' else 'UNKNOWN')
        else:
            if m=='rebuild':
                mem=Memory()
            observed=query(mem,doc,t['q'],lambda q,s:copy[i,j],m=='forced')
            for key,val in observed.items():
                if key not in ('ns','index_ns'):
                    assert r[key]==val,(m,i,j,key)
            assert 0<r['index_ns']<=r['query_ns']<=r['ns']
            for z in mem.rows:
                assert int(doc[z['start']:z['end']].replace(',',''))==z['value']
            operator=r['plan']['op']
            if r.get('pair'):
                selected=[mem.rows[k]['value'] for k in r['pair']]
        if selected:
            a,b=selected
            assert str(a+b if operator=='sum' else abs(a-b))==r['answer']
        r['selected']=selected
        r['grounded']=r['pass'] and bool(t['values']) and operator==t['op'] and sorted(selected)==sorted(t['values'])
        r['relaxed']=r['pass'] or (r.get('call',{}).get('stop')=='eog' and equation(t,r['answer']))
    return rows


def stats(rs):
    ms=sorted(r['ms'] for r in rs)
    return dict(n=len(rs),passed=sum(r['pass'] for r in rs),relaxed=sum(r['relaxed'] for r in rs),
                declined=sum(r['decline'] for r in rs),grounded=sum(r['grounded'] for r in rs),
                median_ms=round(statistics.median(ms),5),p90_ms=round(ms[math.ceil(.9*len(ms))-1],5),
                seconds=round(sum(r['ns'] for r in rs)/1e9,7),caps=sum(r.get('call',{}).get('stop')=='length' for r in rs),
                reused=sum(r.get('hits',0) for r in rs),sentences=sum(r.get('size',0) for r in rs),
                index_ms=round(sum(r.get('index_ns',0) for r in rs)/1e6,5))


def score(d):
    rows=replay(d)
    groups={}
    for m in ARMS:
        rs=[r for r in rows if r['m']==m]
        main=[r for r in rs if r['i']<8]
        public=[r for r in rs if r['i']>=8]
        g=groups[m]={'main':stats(main),'six':stats([r for r in public if r['direct']])}
        if m!='qwen':
            g['public']=stats(public)
        for j,k in enumerate(STEPS):
            g[k]=stats([r for r in main if r['j']==j])
        g['complete']=stats([r for r in main if r['j']<4])
        g['math']=stats([r for r in main if r['j']<5])
        g['chains']=sum(all(r['pass'] for r in main if r['i']==i and r['j']<5) for i in range(8))
        g['all_six']=sum(all(r['pass'] for r in main if r['i']==i) for i in range(8))
        g['withdrawn_after_pass']=sum(all(r['pass'] for r in main if r['i']==i and r['j'] in (0,4)) for i in range(8))
    by={(r['i'],r['j'],r['m']):r for r in rows}
    assert all(r['answer']==by[r['i'],r['j'],'rebuild']['answer'] and r['selected']==by[r['i'],r['j'],'rebuild']['selected']
               for r in rows if r['m']=='index')
    lost=sum(by[i,5,'previous']['pass'] and not by[i,5,'index']['pass'] for i in range(8))
    a,b,c=[groups[m] for m in ['index','previous','qwen']]
    gates=dict(withdrawal=a['withdrawal']['passed']>=7,grounded=a['complete']['grounded']>=24,chains=a['chains']>=5,
               lookup=lost<=1,better=a['main']['passed']>b['main']['passed'],near=a['main']['passed']>=c['main']['passed']-2,
               time=a['main']['seconds']<=min(c['main']['seconds']*.25,b['main']['seconds']),
               transfer=a['public']['passed']>=b['public']['passed'])
    return dict(groups=groups,lost_lookup=lost,gates=gates,rows=rows)


if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    if len(args)==2:
        print(json.dumps(tokenize(*args),separators=(',',':')))
    else:
        print(json.dumps(score(*args),ensure_ascii=False,separators=(',',':')))
