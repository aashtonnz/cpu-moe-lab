"""Replay the choices and cross-check witness deductions and every saved decision."""
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
from pathlib import Path
import json
import sys

import decide
import study80
import study84
from check_run import audit, local_vote, observed
from logic import build, infer, unique
from resume import initial
from study75 import graph, truth


def verify_witness(data, proof):
    # A success needs one winning route. In every cited failure the only
    # extra features are already established routes, so none can block it.
    forced = set()
    def features(x):
        return {k for k in range(258) if x & (1<<k)}
    for j,(pos,failures,remaining) in enumerate(proof):
        assert data[pos] is True
        choices = features(pos)
        for n in failures:
            assert data[n] is False and features(n)-features(pos)<=forced
            choices -= features(n)
        assert choices==features(remaining)
        if not choices:
            assert j==len(proof)-1
            return True
        assert len(choices)==1
        forced |= choices
    return False


def read(model,fs,x):
    kind = model['kind']
    if kind=='local':
        return local_vote(model,x)
    if kind in ('search','multiple'):
        return audit.prediction(model['rule'],[],x)
    if kind not in ('shared','separate'):
        return audit.prediction(model,fs,x)
    active = [s for s in model['parts'] if x & s['routes']]
    if all(s['failed'] and s['pool'] & x==s['pool'] for s in active):
        return 'N'
    if any(any(x & n==0 for n in s['missing']) for s in active):
        return 'Y'
    return '?'


def check(pair):
    case,row = pair
    assert (case['name'],case['group'])==(row['name'],row['group'])
    log = [(int(x,16),y) for x,y in row['evidence']]
    assert log==initial(case,row['prior'],[graph(i,15) for i in range(4)])
    reply = audit.label(case)
    assert all(y is None or y==reply(x) for x,y in log)
    assert row['compatible']==('roots' in case or audit.formal(case['bits']))
    def teacher(g,p):
        return reply(audit.walks(g.edges,*p))
    rec,states,_ = study84.train(log,teacher,set(case['declines']))
    assert json.loads(json.dumps(rec))==row['records']
    proofs = 0
    for method,v in rec.items():
        assert len(v['trace'])==48
        evidence = {x:y for x,y in log if y is not None}
        last = None
        for i,q in enumerate(v['trace']+[dict(mode=v['final']['kind'])] if method=='adaptive' else v['trace']):
            if method=='adaptive' and last!=q['mode']:
                m = decide.explain(evidence)
                last = q['mode']
                assert m['kind']==last
                if last in ('separate','diagram'):
                    if m.get('why')=='no-winner':
                        assert verify_witness(evidence,m['proof'])
                    else:
                        assert audit.certificate(list(evidence.items()),m['conflict'])
                    proofs += 1
            if i==48:
                break
            x = audit.walks(build(int(q['request'],16)).edges,0,1)
            assert x==int(q['actual'],16) and x not in evidence
            assert q['answer']==(None if i in case['declines'] else reply(x))
            if q['answer'] is not None:
                evidence[x] = q['answer']
        if method=='prior' and v['first'] is not None:
            prefix = [(int(q['actual'],16),q['answer']) for q in v['trace'][:v['first']]]
            assert audit.certificate(log+prefix,v['proof'])
    pairs = list(permutations(range(16),2))
    xs = [audit.walks(case['test']['edges'],a,b) for a,b in pairs]
    gold = ''.join('Y' if reply(x) else 'N' for x in xs)
    assert [p for p,y in zip(pairs,gold) if y=='Y']==sorted(map(tuple,case['test']['yes']))
    if case['group']=='rare':
        flags = []
        for x in xs:
            a,b,h,i,j,k = [bool(x & (1<<u)) for u in case['variables']]
            blocked = (a and h) or (b and i and j and k)
            works = (a and not h) or (b and not (i and j and k))
            assert works==reply(x)
            flags.append(((a or b) and not works,blocked and works))
    else:
        flags = [observed(case,x) for x in xs]
    assert set(map(int,row['points']))==set(study84.BUDGETS)
    for b,methods in row['points'].items():
        assert tuple(methods)==study84.METHODS
        for method,p in methods.items():
            seq = rec['adaptive' if method=='replay' else method]['trace'][:int(b)]
            data = {x:y for x,y in log if y is not None}
            data.update({int(q['actual'],16):q['answer'] for q in seq if q['answer'] is not None})
            assert p['attempts']==(0 if method=='replay' else len(seq))
            assert p['declined']==(0 if method=='replay' else sum(q['answer'] is None for q in seq))
            model = p['model']
            _,exact,m = study84.readout(states[method][int(b)],case,[])
            assert json.loads(json.dumps(m))==model and exact==p['exact']
            fs = infer(list(data.items())) if model['kind']=='fixed' else []
            if fs:
                assert unique(fs)==model['rule'] and len(fs)==model['families']
            pred = ''.join(read(model,fs,x) for x in xs)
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
                    assert read(model,fs,x)=='NY'[y]
    return proofs


def run(root):
    seen = set()
    for draw in study84.DRAWS:
        cases = study84.subjects(draw)
        folder = root/draw
        with (folder/'subjects.jsonl').open() as f:
            assert list(map(json.loads,f))==json.loads(json.dumps(cases))
        with (folder/'results.jsonl').open() as f:
            rows = list(map(json.loads,f))
        assert len(cases)==len(rows)==228
        seen.update(json.dumps(c['test']['edges']) for c in cases)
        assert study84.summarize(rows)==json.loads((folder/'scores.json').read_text())
        with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool:
            n = sum(pool.map(check,zip(cases,rows,strict=True)))
        print(draw,len(rows),'problems,',len(rows)*3*48,'charged attempts and',n,
              'adaptive entries into separate or diagram mode checked',flush=True)
    assert len(seen)==456


if __name__=='__main__':
    run(Path(sys.argv[1]))
