"""Evaluate all readers on the same sealed cases. Labels stay outside the reader."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import re
from statistics import median
from time import perf_counter_ns

from read import Reader, METHODS
from ledger import DAY,TIME,project,validate

INTENTS=('fact','request','possible')


def validate_data(groups):
    if len(groups)!=24 or len({g['group'] for g in groups})!=24:
        raise ValueError('Need 24 groups')
    if sum(g['target'] is None for g in groups)!=12:
        raise ValueError('Unbalanced actions')
    for g in groups:
        validate(g['original'])
        if g['target']:
            validate(g['target'])
            if g['target']==g['original']:
                raise ValueError('Target equals original')
        actions=['keep','move' if g['target'] else 'cancel']
        required=Counter(list(product(INTENTS,actions))+[('clarify',None)])
        if Counter((r['intent'],r['action']) for r in g['items'])!=required:
            raise ValueError(('Missing contrast',g['group']))
        for r in g['items']:
            if r['intent']=='clarify':
                continue
            s=r['text'].lower()
            clocks=re.findall(TIME,s)
            days=re.findall(r'\b(?:today|tomorrow)\b',s)
            names=re.findall(r'\b'+re.escape(g['title'].lower())+r'\b',s)
            if len(names)!=1 or days+clocks!=(g['target'] or []):
                raise ValueError(('Ambiguous field',g['group'],r))


def grade(g,item,result):
    intent=item['intent']
    control=intent=='clarify'
    action=item['action']
    expected=project(g['original'],intent,action,None if control else g['target'])
    accepted=result['intent']!='clarify'
    correct_intent=result['intent']==intent
    correct_action=result['action']==action
    right=(correct_intent and correct_action and result['state']==expected and
           (control or (result.get('evidence') and result['parsed']['target']==g['target'])))
    confirmed=result['state']['confirmed']
    return dict(verified=bool(right),declined=not accepted,wrong=accepted and not right,
                right_intent=correct_intent,right_action=correct_action,expected=expected,
                false_fact=result['intent']=='fact' and intent in ('request','possible'),
                false_change=confirmed!=g['original'] and confirmed!=expected['confirmed'])


def summarize(rows):
    main=[r for r in rows if r['intent']!='clarify']
    controls=[r for r in rows if r['intent']=='clarify']
    def count(items,k):
        return sum(r[k] for r in items)
    def full(items,key):
        keys={key(r) for r in items}
        return sum(all(r['verified'] for r in items if key(r)==k) for k in keys)
    def timing(items):
        return round(median(r['us'] for r in items),2) if items else None
    return dict(verified=count(main,'verified'),wrong=count(main,'wrong'),refused=count(main,'declined'),
                intents=count(main,'right_intent'),actions=count(main,'right_action'),
                action_pairs=full(main,lambda r:(r['group'],r['intent'])),
                intent_triples=full(main,lambda r:(r['group'],r['action'])),
                groups=full(rows,lambda r:r['group']),
                unsupported_accepted=count(controls,'wrong'),false_fact=count(main,'false_fact'),
                false_change=count(rows,'false_change'),control_change=count(controls,'false_change'),
                median_us=timing(main),accepted_us=timing([r for r in main if not r['declined']]))


def run(net,groups,mode):
    rows=[]
    for g in groups:
        for item in g['items']:
            args=item['text'],g['title'],g['original'],mode
            result=net.predict(*args)
            samples=[]
            for _ in range(7):
                start=perf_counter_ns()
                again=net.predict(*args)
                samples.append((perf_counter_ns()-start)/1000)
                if again!=result:
                    raise ValueError('Non-repeatable answer')
            rows.append(dict(group=g['group'],title=g['title'],original=g['original'],
                             target=g['target'],**item,**grade(g,item,result),
                             result=result,us=median(samples)))
    return rows,summarize(rows)


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('folder',type=Path)
    ap.add_argument('cases',type=Path)
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    groups=json.loads(a.cases.read_text())
    validate_data(groups)
    net=Reader(a.folder)
    summary={}
    a.output.mkdir(parents=True,exist_ok=False)
    for method in METHODS:
        rows,summary[method]=run(net,groups,method)
        (a.output/(method+'.json')).write_text(json.dumps(rows)+'\n')
        print(method,summary[method],flush=True)
    (a.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
