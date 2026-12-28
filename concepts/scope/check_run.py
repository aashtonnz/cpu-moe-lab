"""Replay selection, verify witnesses and score every held-out pair separately."""
from concurrent.futures import ProcessPoolExecutor
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations
from pathlib import Path
import json
import sys

from logic import build, infer, unique
from resume import initial
from study75 import graph,truth
import study80
import study82

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('switch_check',HERE.parent/'switch/audit.py')
audit = module_from_spec(spec)
spec.loader.exec_module(audit)


def local_vote(model,x):
    seen = set()
    for r,candidates in zip(model['routes'],model['options'],strict=True):
        if x&r:
            statuses = [not o & x for o in candidates]
            if all(statuses):
                return 'Y'
            seen.update(statuses)
    return '?' if True in seen else 'N'


def observed(case,x):
    if case['group'] in study82.TARGET:
        v = [bool(x>>k & 1) for k in case['variables']]
        if case['group']=='local':
            routes,blocks = v[:2],v[2:]
        elif case['group']=='open':
            routes,blocks = v[:2],[v[2],False]
        elif case['group']=='three_local':
            routes,blocks = v[:3],v[3:]
        else:
            routes,blocks = v[:2],[v[2] and v[3],v[4] and v[5]]
        working = any(a and not b for a,b in zip(routes,blocks))
        return any(routes) and not working, working and any(a and b for a,b in zip(routes,blocks))
    if 'roots' in case:
        return (any(x>>k&1 for k in case['roots']) and
                any(all(x>>k&1 for k in block) for block in case['vetoes'])),False
    return False,False


def check(pair):
    case,row = pair
    assert (case['name'],case['group'])==(row['name'],row['group'])
    log = [(int(x,16),y) for x,y in row['evidence']]
    assert log==initial(case,row['prior'],[graph(i,15) for i in range(4)])
    reply = audit.label(case)
    assert all(y is None or y==reply(x) for x,y in log)
    assert row['compatible']==('roots' in case or audit.formal(case['bits']))
    # Replay from the opening with a separately implemented teacher.
    def teacher(g,p):
        return reply(audit.walks(g.edges,*p))
    rec,states,_ = study82.fit(log,teacher,set(case['declines']))
    assert rec==row['records']
    first = rec['repair']['first']
    assert first==rec['paired']['first']
    end = first if first is not None else 48
    assert rec['repair']['trace'][:end]==rec['paired']['trace'][:end]
    proofs = 0
    for method,v in rec.items():
        assert len(v['trace'])==48
        assert sum(q['purpose']=='compare' and q['answer'] is not None for q in v['trace'])<=4
        for i,q in enumerate(v['trace']):
            x = audit.walks(build(int(q['request'],16)).edges,0,1)
            assert x==int(q['actual'],16)
            assert q['answer']==(None if i in case['declines'] else reply(x))
        if v['first'] is not None:
            assert not row['compatible']
            prefix = [(int(q['actual'],16),q['answer']) for q in v['trace'][:v['first']]]
            assert audit.certificate(log+prefix,v['proof'])
            proofs += 1
    pairs = list(permutations(range(16),2))
    xs = [audit.walks(case['test']['edges'],a,b) for a,b in pairs]
    gold = ''.join('Y' if reply(x) else 'N' for x in xs)
    assert [p for p,y in zip(pairs,gold) if y=='Y']==sorted(map(tuple,case['test']['yes']))
    flags = [observed(case,x) for x in xs]
    for b,methods in row['points'].items():
        for method,p in methods.items():
            seq = rec[method]['trace'][:int(b)]
            data = {x:y for x,y in log if y is not None}
            data.update({int(q['actual'],16):q['answer'] for q in seq if q['answer'] is not None})
            assert p['attempts']==len(seq) and p['declined']==sum(q['answer'] is None for q in seq)
            model = p['model']
            assert json.loads(json.dumps(study82.readout(states[method][int(b)],case,[])[2]))==model
            assert p['changed']==int(rec[method]['first'] is not None and rec[method]['first']<=int(b))
            if model['kind']=='local':
                assert method=='repair' and p['changed'] and p['kept']
                assert all(data.get(r) is True for r in model['routes'])
                assert sum(model['routes'])==int(rec[method]['keep'],16)
                assert all(local_vote(model,x) in ('?', 'NY'[int(y)]) for x,y in data.items())
                def read(x):
                    return local_vote(model,x)
            else:
                assert not p['kept']
                fs = infer(list(data.items())) if model['kind']=='fixed' else []
                if fs:
                    assert unique(fs)==model['rule'] and len(fs)==model['families']
                def read(x):
                    return audit.prediction(model,fs,x)
            pred = ''.join(map(read,xs))
            assert pred==p['predictions']
            assert pred.count('?')==p['unknown'] and pred.count('B')==p['blocked']
            for y,key in [('Y','p'),('N','n')]:
                assert p['t'+key]==sum(a==v==y for a,v in zip(gold,pred))
                assert p['f'+key]==sum(a!=v and v==y for a,v in zip(gold,pred))
            assert abs(p['balanced']-(p['tp']/gold.count('Y')+p['tn']/gold.count('N'))/2)<1e-12
            assert p['perfect']==int(pred==gold)
            for k,index in [('exceptions',0),('bypass',1)]:
                assert p[k]==sum(x[index] for x in flags)
            for k,index,y in [('resolved',0,'N'),('missed',0,'Y'),('passed',1,'Y')]:
                assert p[k]==sum(f[index] and v==y for f,v in zip(flags,pred))
            if p['exact']:
                assert p['perfect']
                variables,bits = truth(case)
                for i,y in enumerate(bits):
                    x = sum(1<<k for j,k in enumerate(variables) if i>>j&1)
                    assert read(x)=='NY'[y]
    return proofs


def run(root,manifest='lock'):
    cases = list(study82.subjects((HERE/(manifest+'.sha256')).read_bytes()))
    with (root/'subjects.jsonl').open() as f:
        assert list(map(json.loads,f))==json.loads(json.dumps(cases))
    with (root/'results.jsonl').open() as f:
        rows = list(map(json.loads,f))
    assert len(cases)==len(rows)==len({json.dumps(c['test']['edges']) for c in cases})==228
    assert study82.summarize(rows)==json.loads((root/'scores.json').read_text())
    with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool:
        n = sum(pool.map(check,zip(cases,rows,strict=True)))
    print(len(rows),'subjects,',len(rows)*4*48,'follow-up attempts and',n,'method-specific proof records verified')


if __name__=='__main__':
    root = Path(sys.argv[1])
    run(root/'run')
    run(root/'repeat','early')
    keys = [json.loads(line)['test']['edges'] for name in ('run','repeat')
            for line in (root/name/'subjects.jsonl').read_text().splitlines()]
    assert len(set(map(json.dumps,keys)))==456
