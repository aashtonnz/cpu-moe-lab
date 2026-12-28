"""Repeat on new cases, adding direct extraction and matched clock encodings."""
from argparse import ArgumentParser
from functools import partial
import json
from pathlib import Path
import re

from schedule import (DAY, TIME, SAFE, CANCEL, Reader, Clarify, require, tokenize,
                      language, decide, predict)
from score import validate, evaluate


def direct_clause(text,question):
    matches=tokenize(text)
    low=[m[0].lower() for m in matches]
    roles=['day' if w in DAY else 'destination' if re.fullmatch(TIME,w) else
           'other' if w in SAFE else 'label' for w in low]
    def field(key):
        return [w for w,r in zip(low,roles) if r==key]
    names,days,times=map(field,('label','day','destination'))
    counts=len(names),len(days),len(times)
    if question and counts==(1,1,0):
        op,record='query',['when',names[0],days[0]]
    elif question and counts==(0,1,1):
        op,record='query',['free',days[0],times[0]]
    elif not question and counts==(1,1,1):
        op,record='assign',['set',names[0],days[0],times[0]]
    elif not question and counts==(1,0,0) and CANCEL.intersection(low):
        op,record='withdraw',['cancel',names[0]]
    else:
        raise Clarify('Unexpected number of slots')
    language(low,op,record,roles)
    spans=[dict(word=m[0],start=m.start(),end=m.end(),role=r) for m,r in zip(matches,roles)]
    return dict(text=text,record=record,operation=op,spans=spans)


def direct(rules,question):
    try:
        require(0<len(rules)<=4096 and 0<len(question)<=512,'Length')
        clauses=rules.strip().removesuffix('.').split('.')
        require(len(clauses)<=32,'Too many instructions')
        parsed=[direct_clause(s.strip(),False) for s in clauses]
        parsed.append(direct_clause(question.strip().removesuffix('?'),True))
        events=[c['record'] for c in parsed[:-1]]
        query=parsed[-1]['record']
        return dict(events=events,query=query,parsed=parsed,**decide(events,query))
    except Clarify as e:
        return dict(answer='CLARIFY',reason=str(e))


def methods(folder):
    yield 'grammar',predict
    yield 'direct',direct
    paired=[kind+str(seed) for seed in (42,43,44) for kind in ('plain','typed')]
    for name in ['large-scratch','large-warm']+paired:
        yield name,partial(predict,net=Reader(folder/name),strict=True)


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('cases',type=Path)
    p.add_argument('models',type=Path)
    p.add_argument('results',type=Path)
    args=p.parse_args()
    data=json.loads(args.cases.read_text())
    validate(data)
    args.results.mkdir(parents=True,exist_ok=False)
    summary={}
    for name,method in methods(args.models):
        records,summary[name]=evaluate(data,method)
        (args.results/(name+'.json')).write_text(json.dumps(records)+'\n')
        print(name,summary[name],flush=True)
    (args.results/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
