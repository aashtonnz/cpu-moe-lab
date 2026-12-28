"""Paired study of autonomous question design under a fixed reply budget."""
import json
from pathlib import Path
import random
import sys
from time import perf_counter_ns

from density import graph
from design import POLICIES, BUDGETS, run, small, paths
from generate import SHORT, reach
from learn import ONES, Space
from study import totals
from variety import cases, Candidates, neutral, prefix, judge


def subjects(manifest):
    yield from cases(manifest)
    rng = random.Random(b'xor'+manifest)
    for i in range(12):
        rules = rng.sample(SHORT, 2)
        row = dict(name=f'xor-{i+1:02d}',kind='xor',rules=rules)
        for k,n in [('train',15),('test',16)]:
            pairs = {(a,b) for a in range(n) for b in range(n) if a!=b}
            for attempt in range(10000):
                edges = [(a,t,b) for a,b in sorted(pairs) for t in (1,2,3) if rng.random()<.09]
                p,q = (reach(edges, r, pairs) for r in rules)
                if p-q and q-p and p&q and 8<=len(p^q)<=len(pairs)-8:
                    row[k] = dict(nodes=[k+str(j) for j in range(n)], edges=edges,
                                  yes=sorted(p^q),exceptions=sorted(p&q),draws=attempt+1)
                    break
            else:
                raise ValueError('Sampling limit')
        yield row


def oracle(kind, rules):
    """Receive only the target expression. Evaluate one graph and one pair on demand."""
    def answer(g, pair):
        values = []
        for path in rules:
            nodes = {pair[0]}
            for t in path:
                if t>0:
                    nodes = {b for a,k,b in g.edges if k==t and a in nodes}
                else:
                    nodes = {a for a,k,b in g.edges if k==-t and b in nodes}
            values.append(pair[1] in nodes)
        if kind=='negated':
            return not values[0]
        if kind=='either':
            return any(values)
        if kind=='xor':
            return values[0]!=values[1]
        return values[0] and (len(values)==1 or not all(values[1:]))
    return answer


def prepare(train, tables, answer):
    initial = prefix(train.graph, lambda _,p:answer(train.graph,p))
    space = Candidates(train,initial,True)
    asked = {(0,p) for _,p,_ in initial}
    bank = {(i,p):(space.votes(row),(row & ONES).bit_count())
            for i,t in enumerate([train,*tables]) for p,row in t.yes.items() if (i,p) not in asked}
    return initial,space,bank


def evaluate(case, tables):
    answer = oracle(case['kind'],case['rules'])
    start = perf_counter_ns()
    train = Space(neutral(case['train']),True)
    graphs = [train.graph]+[s.graph for s in tables]
    log,space,bank = prepare(train,tables,answer)
    setup = (perf_counter_ns()-start)/1e6
    outcomes = {}
    for condition in ('declines','reliable'):
        def reply(step,source,pair,code):
            if condition=='declines' and step%4==0:
                return None
            return answer(small(code) if source=='small' else graphs[source],pair)
        for policy in POLICIES:
            paths.cache_clear()
            start = perf_counter_ns()
            trace, states = run(space,bank,len(log),reply,policy)
            elapsed = (perf_counter_ns()-start)/1e6
            outcomes[condition+'-'+policy] = (trace,states,round(elapsed,3))
    # No test graph or label is passed to the learner or teacher.
    test = Space(neutral(case['test']),True)
    gold,exc = [set(map(tuple,case['test'][k])) for k in ('yes','exceptions')]
    methods = {}
    for name,(trace,states,elapsed) in outcomes.items():
        points = {}
        for k,(n,mask) in states.items():
            part = trace[:n-len(log)]
            points[k] = dict(**judge(test,gold,exc,space,(n,mask)),
                             declines=sum(q['answer'] is None for q in part),
                             synthetic=sum(q['code'] is not None for q in part))
        methods[name] = dict(trace=trace,points=points,ms=elapsed)
    return dict(name=case['name'],kind=case['kind'],initial=log,methods=methods,setup_ms=round(setup,3))


def group(points):
    counts = totals(points)
    del counts['repairs'],counts['recovered']
    return dict(**counts,unique=sum(p['left']==1 for p in points),
                declines=sum(p['declines'] for p in points),synthetic=sum(p['synthetic'] for p in points))


def summarize(rows):
    summary = {}
    for kind in ('covered','triple','xor','all'):
        sub = [r for r in rows if kind in ('all',r['kind']) or
               (kind=='covered' and r['kind'] not in ('triple','xor'))]
        summary[kind] = {m:{str(k):group([r['methods'][m]['points'][str(k)] for r in sub])
                             for k in BUDGETS} for m in rows[0]['methods']}
    return summary


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    manifest = Path(__file__).with_name('lock.sha256').read_bytes()
    rows = []
    tables = [Space(graph(i,15),True) for i in range(4)]
    with (out/'subjects.jsonl').open('w') as a, (out/'results.jsonl').open('w') as b:
        for row in subjects(manifest):
            print(json.dumps(row,separators=(',',':')),file=a,flush=True)
            result = evaluate(row,tables)
            print(json.dumps(result,separators=(',',':')),file=b,flush=True)
            rows.append(result)
    scores = summarize(rows)
    (out/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for k in ('covered','triple','xor'):
        for p in POLICIES:
            print(k,p,scores[k]['declines-'+p]['40'])
