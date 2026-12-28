"""Paired T-75 measurements. No target descriptions travel to the learners."""
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
from time import perf_counter_ns

from generate import reach
from grow import BUDGETS,grow,greedy,predict
from reason import RULES,Table
from recover import Space,graph,neutral,record,teacher,subjects as previous
from logic import infer,predict as prior_predict,unique
import resume

KINDS = ('controls','boundary','table5','table9')
METHODS = ('fixed','grow','tree')


def assignment(x,variables):
    return sum(((x>>k)&1)<<j for j,k in enumerate(variables))


def truth(case):
    if 'bits' in case:
        return case['variables'],case['bits']
    roots = case['roots']
    blocks = case['vetoes']
    features = roots+sum(blocks,[])
    def evaluate(i):
        on = {f for j,f in enumerate(features) if (i>>j)&1}
        return int(bool(on.intersection(roots)) and not any(on.issuperset(b) for b in blocks))
    return features,[evaluate(i) for i in range(1<<len(features))]


def table_scene(rng,n,variables,bits):
    pairs = {(a,b) for a in range(n) for b in range(n) if a!=b}
    for draw in range(10000):
        edges = [(a,t,b) for a,b in sorted(pairs) for t in (1,2,3) if rng.random()<.09]
        sets = [reach(edges,RULES[i],pairs) for i in variables]
        yes = {p for p in pairs if bits[sum(1<<j for j,s in enumerate(sets) if p in s)]}
        if 8<=len(yes)<=len(pairs)-8:
            return dict(nodes=list(map(str,range(n))),edges=edges,yes=sorted(yes),exceptions=[],draw=draw+1)
    raise ValueError('Sampling limit')


def subjects(manifest):
    schedule = random.Random(b'declines'+manifest)
    def declines():
        return [i+schedule.randrange(4) for i in range(0,max(BUDGETS),4)]
    for row in previous(manifest):
        row['declines'] += declines()[12:]
        row['group'] = 'controls' if row['kind'].startswith(('single','either')) else 'boundary'
        yield row
    rng = random.Random(b'tables'+manifest)
    for n in (5,9):
        group = 'table'+str(n)
        for i in range(12):
            variables = rng.sample(range(258),n)
            while True:
                bits = [rng.randrange(2) for _ in range(1<<n)]
                if all(any(b!=bits[k^(1<<j)] for k,b in enumerate(bits)) for j in range(n)):
                    break
            yield dict(name=f'{group}-{i+1:02d}',group=group,kind=group,variables=variables,bits=bits,
                       silent=i%4==0,declines=declines(),
                       train=table_scene(rng,15,variables,bits),test=table_scene(rng,16,variables,bits))


def lookup(variables,bits):
    def reply(g,p):
        code = sum(1<<j for j,i in enumerate(variables) if g.paths(RULES[i],p))
        return bool(bits[code])
    return reply


def exact(case,model):
    features,bits = truth(case)
    if sorted(features)!=model['features']:
        return False
    for i,b in enumerate(bits):
        x = sum(1<<f for j,f in enumerate(features) if i>>j&1)
        if predict(model,x)!='NY'[b]:
            return False
    return True


def measure(preds,gold,exceptions,baseline,match):
    c = dict(tp=0,tn=0,fp=0,fn=0,unknown=0,blocked=0,corrected=0,restored=0,
             added=0,lost=0,exceptions=0,resolved=0,missed=0)
    for v,y,exc,old in zip(preds,gold,exceptions,baseline,strict=True):
        key = {'?':'unknown','B':'blocked'}.get(v)
        if key is None:
            key = ('t' if v==y else 'f')+('p' if v=='Y' else 'n')
        c[key] += 1
        c['corrected'] += int(old in 'YN' and old!=y and v==y)
        c['restored'] += int(old in 'B?' and v==y)
        c['added'] += int(v in 'YN' and v!=y and (old in 'B?' or old==y))
        c['lost'] += int(old==y and v!=y)
        c['exceptions'] += int(exc)
        c['resolved'] += int(exc and v=='N')
        c['missed'] += int(exc and v=='Y')
    return dict(**c,balanced=(c['tp']/gold.count('Y')+c['tn']/gold.count('N'))/2,
                perfect=int(preds==gold),exact=int(match),predictions=preds)


def fit_tree(log,trace):
    data = {x:y for x,y in log if y is not None}
    models = {}
    i = 0
    for b in BUDGETS:
        while i<b:
            q = trace[i]
            if q['answer'] is not None:
                data[int(q['actual'],16)] = q['answer']
            i += 1
        models[b] = greedy(data)
    return models


def init():
    global EXTRAS
    EXTRAS = [Space(graph(i,15),True) for i in range(4)]
    # Extend only the checkpoint list. All T-73 selection and stopping logic is unchanged.
    resume.BUDGETS = BUDGETS


def evaluate(case):
    reply = lookup(case['variables'],case['bits']) if 'bits' in case else teacher(case['roots'],case['vetoes'])
    declines = set(case['declines'])
    t = [perf_counter_ns()]
    prior,log = record(Space(neutral(case['train']),True),EXTRAS,reply,case['silent'])
    t.append(perf_counter_ns())
    old,states = resume.learn(infer(log),reply,'target',declines)
    t.append(perf_counter_ns())
    start,trace,models = grow(log,reply,declines)
    t.append(perf_counter_ns())
    trees = fit_tree(log,trace)
    t.append(perf_counter_ns())
    ms = {k:round((b-a)/1e6,3) for k,a,b in zip(('setup','fixed','grow','tree'),t,t[1:])}
    # The test graph and reference answers first enter here.
    test = Table(neutral(case['test']))
    yes,exc = (set(map(tuple,case['test'][k])) for k in ('yes','exceptions'))
    gold = ''.join('Y' if p in yes else 'N' for p in test.yes)
    flags = [p in exc for p in test.yes]
    points = {}
    for b in BUDGETS:
        n,fs = states[str(b)]
        rule = unique(fs)
        match = 'roots' in case and len(case['vetoes'])==1 and rule==[case['roots'],case['vetoes'][0]]
        base = ''.join(prior_predict(fs,x) for x in test.yes.values())
        scores = {'fixed':dict(**measure(base,gold,flags,base,match),rule=rule,attempts=n,
                               declined=sum(i in declines for i in range(n)))}
        for name,model in [('grow',models[b]),('tree',trees[b])]:
            preds = ''.join(predict(model,x) for x in test.yes.values())
            scores[name] = dict(**measure(preds,gold,flags,base,exact(case,model)),model=model,
                                attempts=b,declined=sum(i in declines for i in range(b)))
        points[str(b)] = scores
    return dict(name=case['name'],group=case['group'],prior=prior,initial=len(log),
                evidence=[(hex(x),y) for x,y in log],start=start,trace=trace,old=old,ms=ms,points=points)


def totals(items):
    v = {k:sum(p[k] for p in items) for k in items[0] if k not in ('rule','predictions','model')}
    v['balanced'] = round(v['balanced']/len(items),7)
    v['correct'] = v['tp']+v['tn']
    v['wrong'] = v['fp']+v['fn']
    return v


def summarize(rows):
    result = {}
    for k in KINDS:
        sub = [r for r in rows if r['group']==k]
        result[k] = dict(initial=sum(r['initial'] for r in sub),subjects=len(sub),
                         scores={str(b):{m:totals([r['points'][str(b)][m] for r in sub]) for m in METHODS}
                                 for b in BUDGETS})
    return result


if __name__=='__main__':
    root = Path(sys.argv[1])
    root.mkdir(parents=True,exist_ok=False)
    cases = list(subjects(Path(__file__).with_name('lock.sha256').read_bytes()))
    with (root/'subjects.jsonl').open('w') as f:
        for row in cases:
            print(json.dumps(row,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=init) as pool,(root/'results.jsonl').open('w') as f:
        for row in pool.map(evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    scores = summarize(rows)
    (root/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for k,v in scores.items():
        print(k,v['scores']['128']['grow'])
