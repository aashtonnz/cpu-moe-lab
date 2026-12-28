"""Reconstruct graphs, replies, model choices, predictions and counts from the archive."""
from concurrent.futures import ProcessPoolExecutor
from itertools import permutations
import json
from pathlib import Path
import sys

from logic import build, infer, predict, unique
from reason import STEPS
from resume import initial
from study75 import graph, subjects, truth
import study78
import study79

HERE = Path(__file__).parent


def walks(edges,a,b):
    # Independently enumerate walks in both directions, including repeated vertices.
    adj = {}
    for u,t,v in edges:
        adj.setdefault(u,[]).append((STEPS.index(t),v))
        adj.setdefault(v,[]).append((STEPS.index(-t),u))
    mask = 0
    for i,u in adj.get(a,()):
        if u==b:
            mask |= 1<<i
        for j,v in adj.get(u,()):
            if v==b:
                mask |= 1<<(6+i*6+j)
            for k,w in adj.get(v,()):
                if w==b:
                    mask |= 1<<(42+i*36+j*6+k)
    return mask


def label(case):
    if 'bits' in case:
        def answer(x):
            index = sum(1<<i for i,k in enumerate(case['variables']) if x>>k&1)
            return bool(case['bits'][index])
    else:
        def answer(x):
            return (any(x>>k&1 for k in case['roots']) and
                    not any(all(x>>k&1 for k in g) for g in case['vetoes']))
    return answer


def prediction(model, fs, x):
    if model['kind']=='fixed':
        return predict(fs,x)
    if model['kind']=='diagram':
        dag = model['model']
        v = dag['root']
        while v>2:
            k,low,high = dag['nodes'][v-3]
            v = high if x & 1<<k else low
        return 'NY?'[v]
    if not x & model['roots'] or any(b & ~x == 0 for b in model['blocks']):
        return 'N'
    for bag in model['tentative']:
        if sum(1 for mask in bag if mask & ~x == 0)>24:
            return 'N'
    return 'Y'


def check(args):
    case,r = args
    assert case['name']==r['name'] and case['group']==r['group']
    reply = label(case)
    log = [(int(x,16),y) for x,y in r['evidence']]
    assert log==initial(case,r['prior'],[graph(i,15) for i in range(4)])
    assert all(y is None or reply(x)==y for x,y in log)
    n = 0
    for name,trace in r['trace'].items():
        assert len(trace)==48 or name=='fixed' and len(trace)<48
        count = 0
        for i,q in enumerate(trace):
            request = int(q['request'],16)
            x = walks(build(request).edges,0,1)
            assert x == int(q['actual'],16)
            assert q['answer'] == (None if i in case['declines'] else reply(x))
            if q.get('purpose')=='probe' and q['answer'] is not None:
                count += 1
            n += 1
        assert count<=1
    table = case['test']
    pairs = list(permutations(range(16),2))
    xs = [walks(table['edges'],a,b) for a,b in pairs]
    # Table uses object-index order. Gold comes from a separate graph generator.
    yes = set(map(tuple,table['yes']))
    gold = [p in yes for p in pairs]
    assert gold==list(map(reply,xs))
    exceptions = set(map(tuple,table['exceptions']))
    if 'roots' in case:
        assert exceptions=={p for p,x,y in zip(pairs,xs,gold) if not y and any(x>>k&1 for k in case['roots'])}
    for budget, rows in r['points'].items():
        for method, stats in rows.items():
            model = stats['model']
            key = dict(checked='probe',guard='split',lottery_checked='lottery',replay='combined').get(method,method)
            seq = r['trace'][key][:int(budget)]
            assert stats['attempts']==len(seq) and stats['declined']==sum(q['answer'] is None for q in seq)
            fs = []
            if method in ('fixed','combined','guard','checked','lottery_checked'):
                fs = infer(log+[(int(q['actual'],16),q['answer']) for q in seq])
                assert (model['kind']=='fixed')==(method=='fixed' or bool(fs))
                if model['kind']=='fixed':
                    assert model['families']==len(fs) and model['rule']==unique(fs)
            preds = ''.join(prediction(model,fs,x) for x in xs)
            assert preds==stats['predictions']
            right = [v=='NY'[int(y)] for v,y in zip(preds,gold)]
            assert stats['tp']+stats['tn']==sum(right)
            assert stats['fp']+stats['fn']==len(xs)-sum(right)-preds.count('?')-preds.count('B')
            assert stats['resolved']==sum(v=='N' and p in exceptions for p,v in zip(pairs,preds))
            assert stats['missed']==sum(v=='Y' and p in exceptions for p,v in zip(pairs,preds))
            assert stats['perfect']==int(all(right))
            balanced = sum(sum(ok for ok,y in zip(right,gold) if y==c)/gold.count(c) for c in (True,False))/2
            assert abs(stats['balanced']-balanced)<1e-12
            if stats['exact']:
                assert all(right)
                features,bits = truth(case)
                for code,y in enumerate(bits):
                    x = sum(1<<k for j,k in enumerate(features) if code>>j&1)
                    assert prediction(model,fs,x)=='NY'[y]
    return n


def verify(root):
    all_cases = []
    for folder,manifest,study in [('run','lock',study78),('probe','probe',study79)]:
        path = root/folder
        cases = list(subjects((HERE/(manifest+'.sha256')).read_bytes()))
        with (path/'subjects.jsonl').open() as f:
            assert json.loads(json.dumps(cases))==list(map(json.loads,f))
        with (path/'results.jsonl').open() as f:
            rows = list(map(json.loads,f))
        assert len(cases)==len(rows)==96
        assert study.summarize(rows)==json.loads((path/'scores.json').read_text())
        all_cases.extend(json.dumps(c['test']['edges']) for c in cases)
        with ProcessPoolExecutor(max_workers=3) as pool:
            count = sum(pool.map(check,zip(cases,rows,strict=True)))
        print(folder,len(cases),'subjects,',count,'follow-up attempts verified',flush=True)
    assert len(set(all_cases))==192


if __name__=='__main__':
    verify(Path(sys.argv[1]))
