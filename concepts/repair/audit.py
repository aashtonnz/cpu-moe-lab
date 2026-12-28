"""Stress agreement after learning. Evidence for withholding, not another repair."""
import json
from pathlib import Path
import random
import sys

from logic import build, infer, paths, predict
from reason import indices
from recover import teacher, graph, neutral, Table
from resume import initial


def proposals(fs,i):
    rng = random.Random(740000+i)
    # Look for missing routes by turning off known routes, missing vetoes by
    # disabling one necessary blocker, and overbroad vetoes by isolating them.
    roots = 0
    for f in fs:
        roots |= f.routes
    group = i % 3
    for j in range(32):
        f = rng.choice(fs)
        random_bits = rng.getrandbits(258)
        if group==0:
            yield random_bits & ~roots
        elif group==1:
            bit = rng.choice(list(indices(f.mandatory or f.possible)))
            yield ((random_bits | rng.getrandbits(258) | f.routes) & ~(1 << bit))
        else:
            root = 1 << rng.choice(list(indices(f.routes)))
            yield root | f.possible | (0 if j==0 else random_bits & rng.getrandbits(258))
    for _ in range(64):
        yield rng.getrandbits(258)


def probe(fs,policy,i,used):
    rng = random.Random(740000+i)
    masks = proposals(fs,i) if policy=='directed' else (rng.getrandbits(258) for _ in range(96))
    for req in masks:
        g = build(req)
        x = paths(g,(0,1))
        y = predict(fs,x)
        if x not in used and y in ('Y','N'):
            return req,g,x,y=='Y'
    return None


def audit(fs,policy,reply,declines,used):
    trace = []
    for i in range(16):
        choice = probe(fs,policy,i,used)
        if choice is None:
            continue
        req,g,x,guess = choice
        used.add(x)
        y = None if len(trace) in declines else reply(g,(0,1))
        trace.append(dict(request=hex(req),actual=hex(x),guess=guess,answer=y))
        if y is not None and y!=guess:
            break
    return trace


def evaluate(row,previous,extras,declines):
    if previous['name']!=row['name']:
        raise ValueError('Subject mismatch')
    arm = previous['methods']['target-declines']
    point = arm['points']['32']
    log = initial(row,previous['prior'],extras)
    log += [(int(q['actual'],16),q['answer']) for q in arm['trace'][:point['attempts']]]
    fs = infer(log)
    oracle = teacher(row['roots'],row['vetoes'])
    traces = {policy:audit(fs,policy,oracle,declines,{x for x,_ in log}) if fs else []
              for policy in ('random','directed')}
    matrix = Table(neutral(row['test']))
    preds = ''.join(predict(fs,x) for x in matrix.yes.values())
    if preds!=point['predictions']:
        raise ValueError('Checkpoint mismatch')
    return dict(name=row['name'],kind=row['kind'],correct=point['tp']+point['tn'],
                wrong=point['fp']+point['fn'],blocked=point['blocked'],unknown=point['unknown'],
                declines=declines,methods=traces)


def totals(rows,m,k):
    sums = dict(attempts=0,missing=0,rejected=0,prevented=0,lost=0,wrong=0,correct=0)
    for row in rows:
        trace = row['methods'][m][:k]
        failed = any(q['answer'] is not None and q['answer']!=q['guess'] for q in trace)
        sums['attempts'] += len(trace)
        sums['missing'] += sum(q['answer'] is None for q in trace)
        sums['rejected'] += int(failed)
        sums['prevented' if failed else 'wrong'] += row['wrong']
        sums['lost' if failed else 'correct'] += row['correct']
    return sums


def summary(rows):
    return {label:{m:{str(k):totals([r for r in rows if r['kind'].startswith(group)],m,k)
                      for k in (8,16)} for m in ('random','directed')}
            for label,group in [('covered',('single','either')),('outside',('three','two')),
                                ('three_routes','three'),('two_vetoes','two')]}


if __name__=='__main__':
    root = Path(sys.argv[1])
    out = root/'audit'
    out.mkdir(exist_ok=False)
    rng = random.Random(741)
    extras = [graph(i,15) for i in range(4)]
    rows = []
    with (root/'run/subjects.jsonl').open() as a,(root/'corrected/results.jsonl').open() as b,(out/'results.jsonl').open('w') as f:
        for s,r in zip(a,b,strict=True):
            row = evaluate(json.loads(s),json.loads(r),extras,[j+rng.randrange(4) for j in range(0,16,4)])
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    scores = summary(rows)
    (out/'scores.json').write_text(json.dumps(scores,indent=2)+'\n')
    print(scores['outside'],scores['covered'])
