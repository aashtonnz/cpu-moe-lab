"""Run paired scoring with no gold, pair ID or answer options visible to either reader."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from reader import Reader, Memory, Clarify
import english


def grammar(rules, question):
    try:
        mem, day, labels = english.read(rules,question)
        return dict(events=mem.events,day=day,labels=labels,**asdict(mem.decide(day,labels)))
    except Clarify as e:
        return dict(answer='CLARIFY',reason=str(e))


def methods(reader):
    def both(text,query):
        decision = grammar(text,query)
        if decision['answer']=='CLARIFY':
            return dict(via='neural',**reader.predict(text,query))
        return dict(via='grammar',**decision)
    return {'grammar':grammar, 'neural':reader.predict, 'fallback':both}


def gold(row):
    if row['expected']=='CLARIFY':
        if row['pair'] is not None:
            raise ValueError('Rejections must be separate')
        return None
    mem = Memory(tuple(tuple(x) for x in row['events']))
    dec = mem.decide(row['day'],row['labels'])
    if dec.answer!=row['expected']:
        raise ValueError(f"Review decision disagrees with supplied record for pair {row['pair']}")
    return dec


def score(r, predicted, oracle):
    answer = predicted['answer']
    decision = dict(correct=answer==r['expected'], answered=answer!='CLARIFY',
                    wrong_name=answer not in ('UNKNOWN','CLARIFY',r['expected']))
    if oracle:
        record = (predicted.get('events')==tuple(tuple(x) for x in r['events'])
                  and predicted.get('day')==r['day'] and
                  sorted(predicted.get('labels',()))==sorted(r['labels']))
        evidence = (predicted.get('support')==oracle.support and
                    predicted.get('priority_id')==oracle.priority_id)
        decision.update(record=record,evidence=evidence,verified=record and evidence
                        and decision['correct'])
    return decision


def summarize(rows, name):
    main = [r for r in rows if r['pair'] is not None]
    pairs = {r['pair'] for r in main}
    for p in pairs:
        if len([r for r in main if r['pair']==p])!=2 or len({r['expected'] for r in main if r['pair']==p})!=2:
            raise ValueError('Need two different decisions per pair')
    filtered = [r[name] for r in main]
    controls = [r[name] for r in rows if r['pair'] is None]
    def total(k):
        return sum(x[k] for x in filtered)
    times = sorted(r['us'] for r in filtered)
    return dict(correct=total('correct'), pairs=sum(all(r[name]['correct'] for r in main if r['pair']==p) for p in pairs),
                answered=total('answered'), clarify=len(main)-total('answered'),
                named_correct=sum(r[name]['correct'] and r['expected']!='UNKNOWN' for r in main),
                unknown_correct=sum(r[name]['correct'] and r['expected']=='UNKNOWN' for r in main),
                wrong_name=total('wrong_name'),
                wrong_unknown=sum(r[name]['answer']=='UNKNOWN' and r['expected']!='UNKNOWN' for r in main),
                exact_record=total('record'),verified=total('verified'),
                rejected=sum(r['correct'] for r in controls),
                control_wrong_name=sum(r['wrong_name'] for r in controls),
                median_us=round(median(times),2),median_controls_us=round(median(r['us'] for r in controls),2))


def evaluate(source,folder):
    reader=Reader(folder)
    funcs=methods(reader)
    rows=json.loads(source.read_text())
    for row in rows:
        ref=gold(row)
        if ref:
            row['oracle']=asdict(ref)
        args=row['rules'], row['question']
        for k, func in funcs.items():
            guess=func(*args)
            elapsed=[]
            for _ in range(31):
                start=perf_counter_ns()
                repeat=func(*args)
                elapsed.append((perf_counter_ns()-start)/1000)
                if guess!=repeat:
                    raise RuntimeError('Inconsistent result')
            row[k]=dict(**guess,**score(row,guess,ref),us=median(elapsed))
    summary={k:summarize(rows,k) for k in funcs}
    summary['counts']=dict(decisions=sum(r['pair'] is not None for r in rows),
                           unknown=sum(r['expected']=='UNKNOWN' for r in rows),
                           controls=sum(r['pair'] is None for r in rows))
    return rows, summary


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('folder',type=Path)
    a=p.parse_args()
    rows,summary=evaluate(a.source,a.folder)
    (a.folder/'answers.json').write_text(json.dumps(rows,indent=2)+'\n')
    (a.folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
