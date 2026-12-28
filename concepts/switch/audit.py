"""Check contradiction certificates using only evidence available at each switch."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

from choose import strategy
import study80
import continue81
from itertools import permutations
from logic import infer, build, unique
from resume import initial
from study75 import graph, truth
from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('question_review',HERE.parent/'questions/verify.py')
review = module_from_spec(spec)
spec.loader.exec_module(review)
label,prediction,walks = review.label,review.prediction,review.walks


def certificate(log,steps):
    # This deliberately does not call the learner's deduction code.
    known = {x:y for x,y in log if y is not None}
    must,never = set(),set()
    def facts(mask):
        return {i for i in range(258) if mask>>i&1}
    for j,(op,*args) in enumerate(steps):
        nums = [int(x,16) for x in args]
        x = nums[0]
        if op=='required':
            assert known[x] is True
            remaining = facts(x)-never
            assert len(remaining)==1 and remaining==facts(nums[1])
            must |= remaining
        elif op=='exclude':
            assert known[x] is False and known[nums[1]] is True
            assert facts(x)-must <= facts(nums[1])
            never |= facts(x)
        else:
            assert j==len(steps)-1
            if op=='conflict':
                assert facts(x) and facts(x)<=must & never
            else:
                assert op=='impossible' and known[x] is True and facts(x)<=never
            return True
    return False


def validate(pair):
    case,r = pair
    log = [(int(x,16),y) for x,y in r['evidence']]
    replay = {}
    for m in ('active','passive'):
        rec = r['records'][m]
        first = rec['first']
        if first is not None:
            assert 0<=first<=48 and not r['compatible']
            prefix = [(int(q['actual'],16),q['answer']) for q in rec['trace'][:first]]
            assert certificate(log+prefix,rec['proof'])
            assert all(q['purpose'].startswith('diagram-') for q in rec['trace'][first:])
            if first:
                assert prefix[-1][1] is not None
        else:
            assert not rec['proof']
        # The selector sees a teacher only. Regenerate both methods from scratch.
        reply = label(case)
        replay[m],_,_ = strategy(log,lambda g,p:reply(walks(g.edges,*p)),set(case['declines']),m=='active')
        assert replay[m]==rec
    prefix = r['records']['passive']['first']
    if prefix is None:
        prefix = 48
    for q,t in zip(r['records']['passive']['trace'][:prefix],r['records']['prior']['trace'][:prefix],strict=True):
        assert all(q[k]==t[k] for k in ('request','actual','answer'))
    if 'continue' in r['records']:
        active = r['records']['active']
        end = active['first'] if active['first'] is not None else 48
        other = r['records']['continue']
        assert other['trace'][:end]==active['trace'][:end]
        regenerated,_ = continue81.continued(log,lambda g,p:reply(walks(g.edges,*p)),set(case['declines']),active)
        assert regenerated==other
    assert case['name']==r['name'] and case['group']==r['group']
    assert log==initial(case,r['prior'],[graph(i,15) for i in range(4)])
    assert all(y is None or reply(x)==y for x,y in log)
    for rec in r['records'].values():
        assert len(rec['trace'])==48
        for i,q in enumerate(rec['trace']):
            x = walks(build(int(q['request'],16)).edges,0,1)
            assert x==int(q['actual'],16)
            assert q['answer']==(None if i in case['declines'] else reply(x))
    pairs = list(permutations(range(16),2))
    test = case['test']
    xs = [walks(test['edges'],a,b) for a,b in pairs]
    yes,exc = [set(map(tuple,test[k])) for k in ('yes','exceptions')]
    gold = [p in yes for p in pairs]
    assert gold==list(map(reply,xs))
    if 'roots' in case:
        assert exc=={p for p,x,y in zip(pairs,xs,gold) if not y and any(x>>k&1 for k in case['roots'])}
    assert r['compatible']==('roots' in case or formal(case['bits']))
    for b,methods in r['points'].items():
        for name,p in methods.items():
            record = r['records']['active' if name=='replay' else name]
            seq = record['trace'][:int(b)]
            assert p['attempts']==len(seq) and p['declined']==sum(q['answer'] is None for q in seq)
            model = p['model']
            switched = name in ('passive','active') and record['first'] is not None and record['first']<=int(b)
            fs = []
            if switched or name=='diagram':
                assert model['kind']=='diagram'
            else:
                fs = infer(log+[(int(q['actual'],16),q['answer']) for q in seq])
                assert bool(fs)==(model['kind']=='fixed')
                if fs:
                    assert model['rule']==unique(fs) and model['families']==len(fs)
            pred = ''.join(prediction(model,fs,x) for x in xs)
            assert pred==p['predictions']
            right = [x=='NY'[int(y)] for x,y in zip(pred,gold)]
            assert sum(right)==p['tp']+p['tn']
            assert pred.count('?')==p['unknown'] and pred.count('B')==p['blocked']
            assert p['fp']+p['fn']==240-sum(right)-pred.count('?')-pred.count('B')
            assert p['resolved']==sum(v=='N' and pair in exc for v,pair in zip(pred,pairs))
            assert p['missed']==sum(v=='Y' and pair in exc for v,pair in zip(pred,pairs))
            balanced = sum(sum(ok for ok,y in zip(right,gold) if y==c)/gold.count(c) for c in (True,False))/2
            assert abs(p['balanced']-balanced)<1e-12 and p['perfect']==int(all(right))
            if p['exact']:
                assert all(right)
                features,bits = truth(case)
                for code,y in enumerate(bits):
                    x = sum(1<<k for j,k in enumerate(features) if code>>j&1)
                    assert prediction(model,fs,x)=='NY'[y]
    return sum(len(item['trace']) for item in r['records'].values())


def formal(bits):
    # Any singleton success is a route. Every negative with a route must have
    # at least one obstacle absent from each success, after ignoring routes.
    routes = sum(i for i,y in enumerate(bits) if i.bit_count()==1 and y)
    yes = [i for i,y in enumerate(bits) if y]
    no = [i for i,y in enumerate(bits) if not y and i & routes]
    return bool(routes) and all(i & routes for i in yes) and all(n & ~routes & ~p for n in no for p in yes)


def audit(root):
    inputs = set()
    for folder,manifest,study in [('run','lock',study80),('branch','branch',continue81)]:
        path = root/folder
        cases = list(study80.subjects((HERE/(manifest+'.sha256')).read_bytes()))
        with (path/'subjects.jsonl').open() as f:
            assert json.loads(json.dumps(cases))==list(map(json.loads,f))
        inputs.update(json.dumps(c['test']['edges']) for c in cases)
        with (path/'results.jsonl').open() as f:
            rows = list(map(json.loads,f))
        assert len(cases)==len(rows)==144
        assert json.loads((path/'scores.json').read_text())==study.summarize(rows)
        with ProcessPoolExecutor(max_workers=3) as pool:
            total = sum(pool.map(validate,zip(cases,rows,strict=True)))
        print(folder,'verified',len(cases),'subjects and',total,'charged follow-ups',flush=True)
        for m in ('passive','active'):
            print(m,sum(r['records'][m]['first'] is not None for r in rows),'proofs checked',flush=True)
    assert len(inputs)==288


if __name__=='__main__':
    audit(Path(sys.argv[1]))
