"""Fresh tests of positive recovery after a failed or unavailable rule check."""
import json
from pathlib import Path
import random
import sys
from time import perf_counter_ns

import challenge
import design
from generate import reach
from learn import Space
from logic import paths, unique, predict, learn, infer, ALL, BUDGETS
from reason import RULES, Table
from study69 import graph, neutral

# label, number of alternative routes, lengths of independently sufficient vetoes
GROUPS = (('single3',1,(3,)),('single4',1,(4,)),('either3',2,(3,)),('either4',2,(4,)),
          ('three_routes',3,(3,)),('two_vetoes',1,(2,2)))


def scene(rng,n,roots,vetoes):
    pairs = {(a,b) for a in range(n) for b in range(n) if a!=b}
    for draw in range(10000):
        edges = [(a,t,b) for a,b in sorted(pairs) for t in (1,2,3) if rng.random()<.09]
        def walk(i):
            return reach(edges,RULES[i],pairs)
        routes = [walk(i) for i in roots]
        connected = set.union(*routes)
        veto = [connected.intersection(*(walk(i) for i in group)) for group in vetoes]
        exceptions = set.union(*veto)
        yes = connected-exceptions
        if not (1<=len(exceptions)<=5 and 8<=len(yes)<=len(pairs)-8):
            continue
        if any(not (usable-set().union(*(sets[:i]+sets[i+1:])))
               for sets in (veto,[s&yes for s in routes]) for i,usable in enumerate(sets)):
            continue
        return dict(nodes=[str(i) for i in range(n)],edges=edges,yes=sorted(yes),
                    exceptions=sorted(exceptions),draw=draw+1)
    raise ValueError('Sampling limit')


def subjects(manifest):
    rng = random.Random(manifest)
    schedule = random.Random(b'schedule'+manifest)
    for name,k,sizes in GROUPS:
        silent = set(schedule.sample(range(12),3))
        for i in range(12):
            codes = rng.sample(range(258),k+sum(sizes))
            roots = sorted(codes[:k])
            vetoes = []
            start = k
            for count in sizes:
                vetoes.append(sorted(codes[start:start+count]))
                start += count
            yield dict(name=f'{name}-{i+1:02d}',kind=name,roots=roots,vetoes=vetoes,
                       silent=i in silent,declines=[j+schedule.randrange(4) for j in range(0,48,4)],
                       train=scene(rng,15,roots,vetoes),test=scene(rng,16,roots,vetoes))


def teacher(roots,vetoes):
    def answer(g,p):
        def has(i):
            return bool(g.paths(RULES[i],p))
        return any(map(has,roots)) and not any(all(map(has,group)) for group in vetoes)
    return answer


def record(train,extras,reply,silent):
    prior,choice = challenge.pause(train,extras,reply)
    graphs = [train.graph]+[t.graph for t in extras]
    log = [(paths(train.graph,p),y) for _,p,y in prior['initial']]
    for q in prior['history']:
        g = design.small(q['code']) if q['source']=='small' else graphs[q['source']]
        log.append((paths(g,q['pair']),q['answer']))
    status = 'none'
    if choice is not None:
        g = challenge.construct(prior['rule'])
        y = None if silent else reply(g,(0,1))
        status = 'silent' if y is None else 'failed' if y else 'confirmed'
        log.append((paths(g,(0,1)),y))
    prior['status'] = status
    return prior,log


def reference(prior,log,tests):
    if prior['status']=='none':
        return '?'*len(tests)
    root,*parts = [1 << RULES.index(tuple(path)) for path in prior['rule'][1:]]
    possible = ALL
    for x,y in log:
        if y is True:
            possible &= x
    result = []
    for x in tests:
        y = bool(x&root) and not all(x&p for p in parts)
        if prior['status']=='confirmed':
            result.append('Y' if y else 'N')
        else:
            result.append('N' if possible and not possible&x and not y else '?')
    return ''.join(result)


def score(preds,gold,base,exc):
    counts = dict(tp=0,tn=0,fp=0,fn=0,unknown=0,blocked=0,
                  restored=0,withheld_positive=0,lost=0,added=0,removed=0,
                  exc=0,exc_right=0)
    for pred,y,old,exception in zip(preds,gold,base,exc,strict=True):
        key = {'?':'unknown','B':'blocked'}.get(pred)
        if not key:
            key = ('t' if pred==y else 'f')+('p' if pred=='Y' else 'n')
        counts[key] += 1
        if old in '?B' and y=='Y':
            counts['withheld_positive'] += 1
            counts['restored'] += int(pred=='Y')
        was_wrong = old in 'YN' and old!=y
        wrong = pred in 'YN' and pred!=y
        counts['added'] += int(wrong and not was_wrong)
        counts['removed'] += int(was_wrong and not wrong)
        counts['lost'] += int(old==y and pred!=y)
        if exception:
            counts['exc'] += 1
            counts['exc_right'] += int(pred=='N')
    return counts


def evaluate(row,extras):
    reply = teacher(row['roots'],row['vetoes'])
    start = perf_counter_ns()
    prior,log = record(Space(neutral(row['train']),True),extras,reply,row['silent'])
    setup_ms = (perf_counter_ns()-start)/1e6
    start = perf_counter_ns()
    families = infer(log)
    infer_ms = (perf_counter_ns()-start)/1e6
    runs = {}
    for m in ('pool','target'):
        for mode in ('declines','reliable'):
            start = perf_counter_ns()
            run = learn(families,reply,m,set(row['declines']) if mode=='declines' else set())
            run['ms'] = round((perf_counter_ns()-start)/1e6,3)
            runs[m+'-'+mode] = run
    # Scoring only. No test objects, family or hidden target go into planning.
    test = Table(neutral(row['test']))
    ys,es = [set(map(tuple,row['test'][k])) for k in ('yes','exceptions')]
    gold = ''.join('Y' if p in ys else 'N' for p in test.yes)
    exc = [p in es for p in test.yes]
    base = reference(prior,log,test.yes.values())
    for run in runs.values():
        points = {}
        for k,(n,fs) in run.pop('states').items():
            preds = ''.join(predict(fs,x) for x in test.yes.values())
            rule = unique(fs)
            exact = len(row['vetoes'])==1 and rule==[row['roots'],row['vetoes'][0]]
            points[k] = dict(**score(preds,gold,base,exc),predictions=preds,rule=rule,exact=int(exact),
                             families=len(fs),unique=int(rule is not None),attempts=n,
                             declines=sum(q['answer'] is None for q in run['trace'][:n]))
        run['points'] = points
    return dict(name=row['name'],kind=row['kind'],prior=prior,initial_cost=len(log),
                setup_ms=round(setup_ms,3),infer_ms=round(infer_ms,3),reference=base,
                original=score(base,gold,base,exc),methods=runs)


def total(items):
    return {k:sum(p[k] for p in items) for k in items[0] if k not in ('predictions','rule','families')}


def summarize(rows):
    result = {}
    for name in ['covered','outside','alternative','single','failed','silent','confirmed','none']+[g[0] for g in GROUPS]:
        def include(row):
            kind = row['kind']
            inside = kind.startswith(('single','either'))
            return (name==kind or (name=='covered' and inside) or (name=='outside' and not inside)
                    or (name=='alternative' and kind.startswith('either'))
                    or (name=='single' and kind.startswith('single'))
                    or (name==row['prior']['status'] and inside))
        sub = [r for r in rows if include(r)]
        if not sub:
            continue
        scores = {m:{str(k):total([r['methods'][m]['points'][str(k)] for r in sub]) for k in BUDGETS}
                  for m in sub[0]['methods']}
        result[name] = dict(subjects=len(sub),initial_cost=sum(r['initial_cost'] for r in sub),
                            reference=total([r['original'] for r in sub]),methods=scores)
    return result


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    extras = [Space(graph(i,15),True) for i in range(4)]
    rows = []
    with (out/'subjects.jsonl').open('w') as a,(out/'results.jsonl').open('w') as b:
        for case in subjects(Path(__file__).with_name('lock.sha256').read_bytes()):
            print(json.dumps(case,separators=(',',':')),file=a,flush=True)
            row = evaluate(case,extras)
            print(json.dumps(row,separators=(',',':')),file=b,flush=True)
            rows.append(row)
    scores = summarize(rows)
    (out/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for k in ('covered','outside','alternative'):
        print(k,scores[k]['methods']['target-declines']['32'])


if __name__=='__main__':
    run(Path(sys.argv[1]))
