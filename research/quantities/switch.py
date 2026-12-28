"""Exploratory control with the true operation given. Same source, two different answers."""
from transfer import *
from trainset import OPS,PAIRS,execute,CUE


def paired(t,v):
    from collections import defaultdict
    import duckdb
    assert hashlib.sha256(v.read_bytes()).hexdigest()==HASH
    fit=extract(t)
    excluded={r['section'] for r in fit+cases()+json.loads((ROOT.parent/'evidence/cases.json').read_text())}
    docs={' '.join(r['doc'].casefold().split()) for r in fit}
    bag=defaultdict(list)
    db=duckdb.connect(config={'threads':1})
    for s,uid,p,q,a in db.read_parquet(str(v)).fetchall():
        if s in excluded or len(set(a['spans']))!=1 or len(p.split())>180 or not CUE.search(q):
            continue
        g=a['spans'][0]
        ns=nums(p)
        if not 3<=len(ns)<=16 or not g.isdigit() or int(g) in [x[2] for x in ns]:
            continue
        ms=matches(ns,int(g))
        if len(ms)!=1 or ms[0][2]!=0 or ' '.join(p.casefold().split()) in docs:
            continue
        bag[s].append(dict(section=s,uid=uid,doc=p,q=q,gold=str(int(g)),op='gap'))
    rows=[]
    for s,x in sorted(bag.items()):
        x.sort(key=lambda r:hashstr(r['uid']))
        y=next((r for r in x if r['gold']!=x[0]['gold']),None)
        if y:
            assert y['doc']==x[0]['doc']
            rows.extend([x[0],y])
    return rows


def mainrows():
    return [dict(section=r['section'],uid=f'{i}.{j}',doc=t['doc'],q=t['q'],gold=t['answers'][0],op=t['operation'])
            for i,r in enumerate(cases()) for j,t in enumerate(r['turns']) if t['values']]


def generate(rows,base,d):
    from reader import Features,Head,sha,torch,TYPES
    from safetensors.torch import load_file
    reader=Features(base)
    head=Head().eval()
    assert sha(d/'head.safetensors')==json.loads((d/'fit.json').read_text())['head']
    head.load_state_dict(load_file(str(d/'head.safetensors')))
    with (d/'switch.jsonl').open('x') as f,torch.inference_mode():
        for r in rows:
            x,cpy=reader.encode([(r['q'],r['doc'])],True)
            kind,pairs=head(*x)
            ns=nums(r['doc'])
            options={}
            for k,op in enumerate(OPS):
                i,j=PAIRS[int(pairs[0,:,k].argmax())]
                options[op]=[i,j,str(execute(ns[i][2],ns[j][2])[k])]
            print(json.dumps(dict(uid=r['uid'],section=r['section'],gold=r['gold'],copy=cpy[0],
                                  action=TYPES[int(kind[0].argmax())],**options),ensure_ascii=False),file=f,flush=True)


def report(rows,d):
    trace=list(map(json.loads,(d/'switch.jsonl').read_text().splitlines()))
    main={(r['i'],r['j']):r for r in map(json.loads,(d/'trace.jsonl').read_text().splitlines()) if r['m']=='learned'}
    broad={r['uid'] for r in map(json.loads,(d/'transfer.jsonl').read_text().splitlines())}
    out=dict(trace=hashlib.sha256((d/'switch.jsonl').read_bytes()).hexdigest(),main=Counter(),pairs=Counter())
    for t,r in zip(rows,trace,strict=True):
        ns=nums(t['doc'])
        assert all(t[k]==r[k] for k in ('uid','gold','section'))
        for k,op in enumerate(OPS):
            i,j,v=r[op]
            assert 0<=i<j<len(ns) and str(execute(ns[i][2],ns[j][2])[k])==v
        r['given']=r[t['op']][-1]
        act=r['action']
        r['live']=r[act][-1] if act in OPS else r['copy'] if act=='copy' else 'UNKNOWN'
        r['ok']=normal(r['live'])==normal(t['gold'])
        r['forced']=r['given']==t['gold']
        if '.' in r['uid']:
            z=main[tuple(map(int,r['uid'].split('.')))]
            assert z['answer']==r['live'] and z['action']==act
            out['main'].update(n=1,correct=r['ok'],given=r['forced'],action=act==t['op'])
    assert out['main']['n']==30
    for a,b in zip(trace[30::2],trace[31::2],strict=True):
        assert a['section']==b['section'] and a['gold']!=b['gold']
        out['pairs'].update(n=1,both=a['ok'] and b['ok'],given_both=a['forced'] and b['forced'],
                            switched=a['gap'][:2]!=b['gap'][:2])
        for r,other in [(a,b),(b,a)]:
            out['pairs'].update(correct=r['ok'],given=r['forced'],partner=r['given']==other['gold'],
                                overlap=r['uid'] in broad)
    return out


if __name__=='__main__':
    t,v,d,*extra=map(Path,sys.argv[1:])
    rows=mainrows()+paired(t,v)
    if extra:
        generate(rows,extra[0],d)
    print(json.dumps(report(rows,d),indent=2))
