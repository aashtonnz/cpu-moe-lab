"""Test a larger library with no oracle for the related source."""
from itertools import combinations
from pathlib import Path
from statistics import mean
import argparse
import json

from reason import Graph,Table,RULES,indices,analogous,shape,SHAPES
from experiment import BUDGETS,source_problems,score,median_us

N=len(RULES)
SINGLES=(1<<N)-1
PROGRAMS=tuple((i,) for i in range(N))+tuple(combinations(range(N),2))
METHODS=('memory','single','expanded','guided')


def incidence():
    bits=[0]*N
    for i,parts in enumerate(PROGRAMS):
        for k in parts:
            bits[k]|=1<<i
    return bits


INCIDENCE=incidence()


def memory_mask(sources):
    paths={p for s in sources for p in analogous(s['rule'])}
    return sum(1<<i for i,p in enumerate(RULES) if p in paths)


class Library:
    def __init__(self,graph,memory,method):
        table=Table(graph)
        self.yes=table.yes
        self.tiers=()
        if method in ('expanded','guided'):
            for pair,mask in self.yes.items():
                result=0
                for i in indices(mask):
                    result|=INCIDENCE[i]
                self.yes[pair]=result
            self.full=(1<<len(PROGRAMS))-1
            if method=='guided':
                self.tiers=(memory,SINGLES)
        elif method=='memory':
            self.full=memory
        elif method=='single':
            self.full=SINGLES
        else:
            raise ValueError('Unknown method')

    update=Table.update
    learn=Table.learn
    predict=Table.predict

    def select(self,mask):
        for tier in self.tiers:
            p=Table.question(self,tier&mask)
            if p is not None:
                return p
        return Table.question(self,mask)


def ask(library,oracle):
    mask=library.full
    states=[mask]; trace=[]
    while (p:=library.select(mask)) is not None:
        label=oracle(p)
        mask=library.update(mask,p,label)
        trace.append(dict(pair=p,yes=label,left=mask.bit_count()))
        states.append(mask)
    return states,trace


def evaluate(row,memory):
    a,b=Graph.read(row['train']),Graph.read(row['test'])
    paths=[tuple(p) for p in row['paths']]
    if not 1<=len(paths)<=2 or not all(p in RULES for p in paths) or set(a.nodes)&set(b.nodes):
        raise ValueError('Unexpected graph contract')
    y,z=[set(map(tuple,row[k]['yes'])) for k in ('train','test')]
    for g,expected in [(a,y),(b,z)]:
        actual={pair for pair in Table(g,paths).yes if any(g.paths(p,pair) for p in paths)}
        if actual!=expected:
            raise ValueError((row['domain'],actual^expected))
    target=PROGRAMS.index(tuple(sorted(RULES.index(p) for p in paths)))
    result={}
    for method in METHODS:
        tr,te=Library(a,memory,method),Library(b,memory,method)
        states,trace=ask(tr,y.__contains__)
        full=tr.learn((p,p in y) for p in tr.yes)
        if len(paths)>1 and full&SINGLES:
            raise ValueError('A single walk can explain this union')
        if method in ('expanded','guided') and (full!=states[-1] or not full&(1<<target)):
            raise ValueError('Expansion lost the true program')
        points={}
        for k in BUDGETS:
            used=len(tr.yes) if k=='all' else min(len(trace),k)
            mask=full if k=='all' else states[used]
            points[str(k)]=dict(questions=used,left=mask.bit_count(),mask=hex(mask),
                                 **score(te,mask,z))
        def batch():
            test=Library(b,memory,method)
            return [test.predict(states[-1],p) for p in test.yes]
        result[method]=dict(trace=trace,points=points,
            fit_us=median_us(lambda:ask(Library(a,memory,method),y.__contains__)),
            batch_us=median_us(batch))
    return dict(domain=row['domain'],kind='union' if len(paths)>1 else
                ('familiar' if shape(paths[0]) in SHAPES else 'novel'),
                positives=len(z),total=len(te.yes),methods=result)


def aggregate(rows):
    summary={}
    for m in METHODS:
        summary[m]={}
        for k in BUDGETS:
            pts=[r['methods'][m]['points'][str(k)] for r in rows]
            summary[m][str(k)]={key:round((mean if key in ('questions','left','balanced','accuracy') else sum)
                                          (p[key] for p in pts),6) for key in pts[0] if key!='mask'}
    return summary


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cases',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    memory=memory_mask(source_problems())
    rows=[evaluate(r,memory) for r in json.loads(args.cases.read_text())]
    if sorted(r['kind'] for r in rows)!=['familiar']*2+['novel']*2+['union']*2:
        raise ValueError('Unexpected mix')
    summary=aggregate(rows)
    args.out.mkdir(parents=True,exist_ok=False)
    for name,data in [('results',rows),('summary',summary)]:
        (args.out/(name+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
    for m in METHODS:
        print(m,summary[m]['12'])
