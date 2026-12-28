"""Question selection, in-family transfer and revision on independent test graphs."""
import argparse
import json
from pathlib import Path
import random
from statistics import median,mean
from time import perf_counter_ns
from itertools import combinations

from reason import Graph,Table,Journal,Observation,SHAPES,RULES,indices,shape,analogous,minimum_cut

BUDGETS=(0,1,3,6,12,24,'all')


def source_problems():
    results=[]
    for i,goal in enumerate(SHAPES):
        rng=random.Random(316+i)
        mask=(1<<len(RULES))-1
        asked=[]
        for j in range(5):
            graph=Graph(tuple(f'object-{j}-{k}' for k in range(11)),
                        frozenset((a,t,b) for a in range(11) for b in range(11)
                                  for t in (1,2,3) if a!=b and rng.random()<.115))
            table=Table(graph)
            while (pair:=table.question(mask)) is not None:
                answer=bool(graph.paths(goal,pair))
                mask=table.update(mask,pair,answer)
                asked.append(dict(scene=j,pair=pair,yes=answer,left=mask.bit_count()))
            if mask.bit_count()==1:
                break
        if mask.bit_count()!=1:
            raise ValueError('Unidentified source')
        learned=RULES[next(indices(mask))]
        if learned!=goal:
            raise ValueError('Source mismatch')
        results.append(dict(rule=learned,trace=asked))
    return results


def fit(train,oracle,seed=None):
    """Oracle accepts one queried training pair. No test objects or hidden rule."""
    mask=train.full
    states=[mask]
    trace=[]
    if seed is not None:
        queue=list(train.yes)
        random.Random(seed).shuffle(queue)
    while (best:=train.question(mask)) is not None:
        pair=best if seed is None else queue.pop()
        answer=oracle(pair)
        mask=train.update(mask,pair,answer)
        states.append(mask)
        trace.append(dict(pair=pair,yes=answer,left=mask.bit_count()))
    return states,trace


def score(test,mask,gold):
    counts=dict(tp=0,tn=0,fp=0,fn=0,unknown=0,conflict=0)
    for p in test.yes:
        y=test.predict(mask,p)
        label=('tp' if p in gold else 'fp') if y=='yes' else ('fn' if p in gold else 'tn') if y=='no' else y
        counts[label]+=1
    counts.update(accuracy=(counts['tp']+counts['tn'])/len(test.yes),
                  balanced=(counts['tp']/len(gold)+counts['tn']/(len(test.yes)-len(gold)))/2)
    return counts


def compare(train,test,labels,gold,seed=None,commit=False):
    states,trace=fit(train,labels.__contains__,seed)
    exhaustive=train.learn((p,p in labels) for p in train.yes)
    by_budget={}
    for budget in BUDGETS:
        n=len(train.yes) if budget=='all' else min(budget,len(trace))
        mask=exhaustive if budget=='all' else states[n]
        used=mask & -mask if commit else mask
        by_budget[str(budget)]=dict(questions=n,left=mask.bit_count(),used=list(indices(used)),
                                   **score(test,used,gold))
    return dict(trace=trace,points=by_budget,unique=len(trace) if states[-1].bit_count()==1 else None)


def median_us(call):
    call()
    elapsed=[]
    for _ in range(11):
        start=perf_counter_ns()
        call()
        elapsed.append((perf_counter_ns()-start)/1000)
    return round(median(elapsed),2)


def verify_graph(row,goal):
    graph=Graph.read(row)
    gold=set(map(tuple,row['yes']))
    if len(gold)!=len(row['yes']):
        raise ValueError('Repeated reference pair')
    pairs=[(u,v) for u in range(len(graph.nodes)) for v in range(len(graph.nodes)) if u!=v]
    actual={p for p in pairs if graph.paths(goal,p)}
    if gold!=actual or not 0<len(gold)<len(pairs):
        raise ValueError(('Bad graph reference',gold^actual))
    return graph,gold


def intervene(graph,pair,rule):
    proofs=graph.paths(rule,pair)
    cut=minimum_cut(proofs)
    if not cut:
        raise ValueError('Expected a witness')
    refs=set().union(*proofs)
    if any(all(set(p)&set(c) for p in proofs) for c in combinations(sorted(refs),len(cut)-1)):
        raise ValueError('Non-minimal deletion')
    original=graph.edges
    first=proofs[0][0]
    j=Journal(graph).add(Observation(first,False,1,'unverified',False))
    if j.resolve()!=(graph,()):
        raise ValueError('Report changed the graph')
    trial=j.consider(first,False)
    survives=bool(trial.paths(rule,pair))
    confirmed=j.add(Observation(first,False,2,'instrument-A',True))
    delayed=confirmed.add(Observation(first,True,1,'instrument-B',True))
    if confirmed.resolve()!=(trial,()) or delayed.resolve()!=(trial,()):
        raise ValueError('Stale confirmation was not isolated')
    contested=delayed.add(Observation(first,True,2,'instrument-B',True))
    if contested.resolve()!=(None,(first,)):
        raise ValueError('Expected conflict')
    restored=contested.add(Observation(first,True,3,'instrument-A',True))
    if restored.resolve()!=(graph,()) or j.resolve()!=(graph,()):
        raise ValueError('History leak')
    branch=graph
    for edge in cut:
        branch=branch.edit(edge,False)
    if branch.paths(rule,pair) or graph.edges!=original or Table(branch,[rule]).predict(1,pair)!='no':
        raise ValueError('Counterfactual failed')
    return dict(pair=pair,first=first,first_survives=survives,proofs=proofs,cut=cut)


def domain(row,sources):
    goal=tuple(row['path'])
    train,labels=verify_graph(row['train'],goal)
    test,gold=verify_graph(row['test'],goal)
    if set(train.nodes)&set(test.nodes):
        raise ValueError('Entity overlap')
    # The evaluator is told which source problem is analogous. Readers see only its rule family.
    i=SHAPES.index(shape(goal))
    prior=analogous(sources[i]['rule'])
    explicit=tuple(sorted(p for p in RULES if shape(p)==SHAPES[i]))
    if explicit!=prior:
        raise ValueError('Explicit shape differs from transferred family')
    families=dict(scratch=RULES,length=tuple(p for p in RULES if len(p)==len(goal)),
                  transfer=prior,unrelated=analogous(sources[(i+1)%len(sources)]['rule']))
    results={}
    for name,rules in families.items():
        tr,te=Table(train,rules),Table(test,rules)
        results[name]=compare(tr,te,labels,gold)
        if name=='scratch':
            results['first']=compare(tr,te,labels,gold,commit=True)
            results['random']=[compare(tr,te,labels,gold,seed=s) for s in range(20)]
    full=results['scratch']['points']['all']['used']
    survivors=[RULES[k] for k in full]
    if goal not in survivors:
        raise ValueError('Reference rule eliminated')
    # Only intervene when the rule is identified without using its reference label.
    edits=[];revision=None;times={}
    if len(survivors)==1:
        learned=survivors[0]
        edits=[intervene(test,p,learned) for p in sorted(gold)]
        trace=results['scratch']['trace']
        log=[(x['pair'],x['yes']) for x in trace]
        t=Table(train)
        contradictory=(log[0][0],not log[0][1])
        observations=dict(enumerate(log))
        observations['disputed']=contradictory
        bad=t.learn(observations.values())
        observations['disputed']=log[0]
        corrected=t.learn(observations.values())
        if bad or corrected!=t.learn(log) or corrected.bit_count()!=1:
            raise ValueError('Correction failed')
        revision=dict(original=log[0],contradiction=contradictory,conflict_mask=bad,restored=learned)
        def infer():
            matrix=Table(test,[learned])
            return [matrix.predict(1,p) for p in matrix.yes]
        times['test_batch']=median_us(infer)
        times['single_query']=median_us(lambda:test.paths(learned,min(gold)))
    for name in ('scratch','transfer'):
        times[name+'_fit']=median_us(lambda:fit(Table(train,families[name]),labels.__contains__))
    return dict(domain=row['domain'],source=i,train_pairs=len(train.nodes)*(len(train.nodes)-1),
                test_pairs=len(test.nodes)*(len(test.nodes)-1),positives=len(gold),results=results,
                families=families,interventions=edits,revision=revision,us=times)


def summarize(reports):
    out={}
    for method in reports[0]['results']:
        out[method]={}
        for b in BUDGETS:
            vals=[]
            for report in reports:
                runs=report['results'][method]
                if not isinstance(runs,list):
                    runs=[runs]
                pts=[r['points'][str(b)] for r in runs]
                vals.append({k:mean(p[k] for p in pts) for k in pts[0] if k!='used'})
            out[method][str(b)]={k:round((mean if k in ('accuracy','balanced','questions','left') else sum)
                                              (v[k] for v in vals),6) for k in vals[0]}
    return out


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cases',type=Path)
    ap.add_argument('out',type=Path)
    a=ap.parse_args()
    cases=json.loads(a.cases.read_text())
    if sorted(shape(row['path']) for row in cases)!=sorted(SHAPES):
        raise ValueError('Unexpected family distribution')
    sources=source_problems()
    reports=[domain(row,sources) for row in cases]
    summary=summarize(reports)
    a.out.mkdir(parents=True,exist_ok=False)
    for name,obj in [('sources',sources),('results',reports),('summary',summary)]:
        (a.out/(name+'.json')).write_text(json.dumps(obj,separators=(',',':'))+'\n')
    for k in summary:
        print(k,summary[k]['3'])
