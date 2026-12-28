"""Synthesize a sparse witness for the provisional exception, then try to refute it."""
import json
from pathlib import Path
import random
import sys

from design import run, small, fixed_choice
from study69 import graph, Space, prepare, neutral, oracle, SHORT
from generate import scene
from reason import Graph

KINDS = ('unless','double','triple','quad')
METHODS = ('sparse','enriched','dense')


def subjects(manifest):
    rng = random.Random(manifest)
    schedule = random.Random(b'missing'+manifest)
    for k,kind in enumerate(KINDS,2):
        n = 12 if k < 4 else 24
        declines = set(schedule.sample(range(n),n//4))
        for i in range(n):
            rules = rng.sample(SHORT,k)
            yield dict(name=f'{kind}-{i+1:02d}',kind=kind,rules=rules,decline=i in declines,
                       train=scene(rng,'train',15,'double',rules),
                       test=scene(rng,'test',16,'double',rules))


def construct(rule, seed=None):
    if rule[0] not in ('unless','double'):
        raise ValueError('Expected a provisional exclusion')
    edges = set()
    n = 2
    for path in rule[1:]:
        u = 0
        for j,t in enumerate(path):
            v = 1 if j==len(path)-1 else n
            n += int(v==n)
            edges.add((u,t,v) if t>0 else (v,-t,u))
            u = v
    if seed is not None:
        rng = random.Random(seed)
        edges.update((u,t,v) for u in range(n) for v in range(n) if u!=v
                     for t in (1,2,3) if rng.random()<.35)
    return Graph(tuple(map(str,range(n))),frozenset(edges))


def pause(train,tables,teacher):
    log,space,bank = prepare(train,tables,teacher)
    graphs = [train.graph]+[t.graph for t in tables]
    # First agreement is observable before submitting any subsequent check.
    mask = space.full
    history = []
    class Agreement(Exception):
        pass
    def reply(step,source,pair,code):
        nonlocal mask
        if mask.bit_count()==1 or step>48-len(log):
            raise Agreement
        if source=='small':
            g = small(code)
            from design import Active
            votes = Active(space,mask).votes(code)
        else:
            g = graphs[source]
            votes = bank.pop((source,pair))[0]
        y = None if step%4==0 else teacher(g,pair)
        if y is not None:
            mask &= votes if y else ~votes
        history.append(dict(source=source,pair=pair,code=code,answer=y,left=mask.bit_count()))
        return y
    try:
        run(space,bank,len(log),reply,'sample')
    except Agreement:
        pass
    rule = space.describe(mask)
    record = dict(initial=log,history=history,left=mask.bit_count(),rule=rule)
    if not rule or rule[0] not in ('unless','double'):
        return record, None
    (i,pair),_ = fixed_choice(bank,mask,0)
    return record,(graphs[i],pair)


def evaluate(case, tables, seed):
    teacher = oracle(case['kind'],case['rules'])
    rec,dense = pause(Space(neutral(case['train']),True),tables,teacher)
    rec.update(name=case['name'],kind=case['kind'],decline=case['decline'])
    if dense is None:
        return rec
    rule = rec['rule']
    guess = oracle(rule[0],rule[1:])
    rec['checks'] = {}
    for method,(g,p) in zip(METHODS,[(construct(rule),(0,1)),(construct(rule,seed),(0,1)),dense]):
        pred = guess(g,p)
        if method!='dense' and pred:
            raise ValueError('Invalid witness')
        rec['checks'][method] = dict(nodes=len(g.nodes),edges=sorted(g.edges),pair=p,
                                     predicted=pred,truth=teacher(g,p))
    test = neutral(case['test'])
    gold = set(map(tuple,case['test']['yes']))
    pairs = [(a,b) for a in range(16) for b in range(16) if a!=b]
    rec['wrong'] = [p for p in pairs if guess(test,p)!=(p in gold)]
    return rec


def summarize(rows):
    out = {}
    for label,types in [('covered',KINDS[:2]),('beyond',KINDS[2:])]+[(k,[k]) for k in KINDS]:
        group = [r for r in rows if r['kind'] in types]
        ok = [r for r in group if 'checks' in r]
        result = dict(total=len(group),eligible=len(ok),imperfect=sum(bool(r['wrong']) for r in ok),
                      errors=sum(len(r['wrong']) for r in ok),declines=sum(r['decline'] for r in ok))
        for condition in ('reliable','declines'):
            result[condition] = {}
            for m in METHODS:
                blocked = [r for r in ok if (condition=='reliable' or not r['decline'])
                           and r['checks'][m]['predicted']!=r['checks'][m]['truth']]
                wrong = sum(len(r['wrong']) for r in blocked)
                result[condition][m] = dict(caught=sum(bool(r['wrong']) for r in blocked),
                    perfect_blocked=sum(not r['wrong'] for r in blocked),wrong_blocked=wrong,
                    correct_blocked=240*len(blocked)-wrong, wrong_released=result['errors']-wrong,
                    correct_released=240*(len(ok)-len(blocked))-result['errors']+wrong)
        out[label] = result
    return out


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=False)
    manifest = Path(__file__).with_name('challenge.sha256').read_bytes()
    tables = [Space(graph(i,15),True) for i in range(4)]
    rows = []
    with (out/'subjects.jsonl').open('w') as a, (out/'results.jsonl').open('w') as b:
        for i,case in enumerate(subjects(manifest)):
            print(json.dumps(case,separators=(',',':')),file=a,flush=True)
            r = evaluate(case,tables,7000+i)
            print(json.dumps(r,separators=(',',':')),file=b,flush=True)
            rows.append(r)
    scores = summarize(rows)
    (out/'scores.json').write_text(json.dumps(scores,indent=2)+'\n')
    print(scores['covered'],scores['beyond'])
