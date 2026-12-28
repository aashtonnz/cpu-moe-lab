"""T-73, continue the exact original trace when no new disagreement was found."""
import json
from pathlib import Path
import sys

from logic import BUDGETS, build, choose, infer, paths, predict, proposals, unique
from recover import neutral, graph, Table, reference, score, teacher, summarize
from design import small
from challenge import construct


def initial(row,prior,extras):
    graphs = [neutral(row['train']),*extras]
    log = [(paths(graphs[0],p),y) for _,p,y in prior['initial']]
    for q in prior['history']:
        g = small(q['code']) if q['source']=='small' else graphs[q['source']]
        log.append((paths(g,q['pair']),q['answer']))
    if prior['status']!='none':
        log.append((paths(construct(prior['rule']),(0,1)),{'failed':True,'confirmed':False,'silent':None}[prior['status']]))
    return log


def question(families,used,step,method):
    item = choose(families,used,step,method)
    if item is not None:
        return (*item[1:],False)
    first = None
    for requested in proposals(families,step,method):
        g = build(requested)
        x = paths(g,(0,1))
        if first is None:
            first = requested,x,g,True
        if x not in used:
            return requested,x,g,True
    return first


def learn(start,reply,method,declines,prefix=()):
    families = list(start)
    log,states,used = [],{},set()
    for budget in BUDGETS:
        while families and not unique(families) and len(log)<budget:
            step = len(log)
            if step<len(prefix):
                requested = int(prefix[step]['request'],16)
                g = build(requested)
                x = paths(g,(0,1))
                audit = False
            else:
                requested,x,g,audit = question(families,used,step,method)
            used.add(x)
            answer = None if step in declines else reply(g,(0,1))
            before = len(families)
            if answer is not None:
                families = [v for f in families if (v:=f.update(x,answer)) is not None]
            item = dict(request=hex(requested),actual=hex(x),answer=answer,links=len(g.edges),
                        before=before,after=len(families))
            if step<len(prefix) and item!=prefix[step]:
                raise ValueError('Trace mismatch')
            if audit:
                item['audit'] = True
            log.append(item)
        states[str(budget)] = len(log),families
    if len(log)<len(prefix):
        raise ValueError('Truncated trace')
    return log,states


def replay(row,old,extras):
    if row['name']!=old['name']:
        raise ValueError('Wrong subject')
    reply = teacher(row['roots'],row['vetoes'])
    log = initial(row,old['prior'],extras)
    fs = infer(log)
    runs = {}
    for name,results in old['methods'].items():
        method,mode = name.split('-')
        runs[name] = learn(fs,reply,method,set(row['declines']) if mode=='declines' else set(),
                           results['trace'])
    test = Table(neutral(row['test']))
    ys,es = [set(map(tuple,row['test'][k])) for k in ('yes','exceptions')]
    gold = ''.join('Y' if p in ys else 'N' for p in test.yes)
    exc = [p in es for p in test.yes]
    base = reference(old['prior'],log,test.yes.values())
    if base!=old['reference']:
        raise ValueError('Reference mismatch')
    methods = {}
    for name,(trace,states) in runs.items():
        prev = old['methods'][name]
        points = {}
        for k,(n,families) in states.items():
            preds = ''.join(predict(families,x) for x in test.yes.values())
            rule = unique(families)
            exact = len(row['vetoes'])==1 and rule==[row['roots'],row['vetoes'][0]]
            record = dict(**score(preds,gold,base,exc),predictions=preds,rule=rule,exact=int(exact),
                          families=len(families),unique=int(rule is not None),attempts=n,
                          declines=sum(q['answer'] is None for q in trace[:n]))
            if n<=len(prev['trace']) and record!=prev['points'][k]:
                raise ValueError('Changed result at an unaffected checkpoint')
            if n<int(k) and families and not rule:
                raise ValueError('Early stop')
            points[k] = record
        methods[name] = dict(trace=trace,points=points,previous_attempts=len(prev['trace']))
    return dict(name=row['name'],kind=row['kind'],prior=old['prior'],initial_cost=len(log),
                original=old['original'],reference=base,methods=methods)


def run(directory):
    folder = directory/'corrected'
    folder.mkdir(exist_ok=False)
    extras = [graph(i,15) for i in range(4)]
    rows = []
    with (directory/'run/subjects.jsonl').open() as a, (directory/'run/results.jsonl').open() as b, (folder/'results.jsonl').open('w') as f:
        for s,r in zip(a,b,strict=True):
            row = replay(json.loads(s),json.loads(r),extras)
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    if len(rows)!=72:
        raise ValueError('Incomplete primary run')
    data = summarize(rows)
    (folder/'scores.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    for k in ['covered','outside']:
        print(k,data[k]['methods']['target-declines']['32'])


if __name__=='__main__':
    run(Path(sys.argv[1]))
