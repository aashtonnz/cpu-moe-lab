"""T-85. Prefer a fully witnessed diagram when it preserves the required facts."""
import json
from pathlib import Path
import random
import sys
from concurrent.futures import ProcessPoolExecutor

import study80
import study82
import study84
from study75 import Table, assignment, neutral, table_scene, totals


def prefer(model,dag):
    if model['kind']=='diagram':
        return False
    support = sum(1<<i for i in dag['features'])
    required = model['roots']
    for part in model.get('parts',[]):
        required |= part['required']
    if model['kind']=='multiple' and model['rule']['kind']=='routes':
        required |= model['rule']['roots']
        for block in model['rule']['blocks']:
            required |= block
    if required & ~support:
        return False
    # Missing or contradictory rows in this ordered diagram lead to leaf 2.
    return dag['root']!=2 and all(2 not in node[1:] for node in dag['nodes'])


def subjects():
    seed = Path(__file__).with_name('trial.sha256').read_bytes()
    yield from study82.subjects(seed)
    rng = random.Random(b'rare'+seed)
    # One obstacle on route A. Three simultaneous obstacles on route B.
    values = [int(bool(x&1 and not x&4 or x&2 and x&56!=56)) for x in range(64)]
    for i in range(16):
        variables = rng.sample(range(258),6)
        yield dict(name=f'rare-{i+1:02d}',kind='rare',group='rare',variables=variables,bits=values,
                   silent=i%4==0,declines=[j+rng.randrange(4) for j in range(0,48,4)],
                   train=table_scene(rng,15,variables,values),test=table_scene(rng,16,variables,values))


def evaluate(case):
    row = study84.evaluate(case)
    for scores in row['points'].values():
        row.setdefault('use',[]).append(prefer(scores['adaptive']['model'],scores['replay']['model']['model']))
    if case['group']=='rare':
        xs = Table(neutral(case['test'])).yes.values()
        codes = [assignment(x,case['variables']) for x in xs]
        exc = [bool(x&3 and not case['bits'][x]) for x in codes]
        alt = [bool(x&3==3 and case['bits'][x] and (x&4 or x&56==56)) for x in codes]
        for scores in row['points'].values():
            for m in scores.values():
                p = m['predictions']
                m.update(exceptions=sum(exc),resolved=sum(f and y=='N' for f,y in zip(exc,p)),
                         missed=sum(f and y=='Y' for f,y in zip(exc,p)),bypass=sum(alt),
                         passed=sum(f and y=='Y' for f,y in zip(alt,p)))
    return row


def summarize(rows):
    out = {}
    for g in (*study82.GROUPS,*study84.GROUPS,'rare','original204','full'):
        sub = [r for r in rows if r['group'] in study84.GROUPS.get(g,[g])]
        if g=='original204':
            sub = [r for r in rows if r['group']!='rare' and not r['group'].startswith('table')]
        if g=='full':
            sub = rows
        out[g] = dict(subjects=len(sub))
        for i,b in enumerate(map(str,study84.BUDGETS)):
            value = {m:totals([r['points'][b][m] for r in sub]) for m in study84.METHODS}
            value['chosen'] = totals([r['points'][b]['replay' if r['use'][i] else 'adaptive'] for r in sub])
            value['chosen'].update(swaps=sum(r['use'][i] for r in sub),attempts=int(b)*len(sub),
                                   declined=value['adaptive']['declined'])
            out[g][b] = value
    return out


def run(root):
    root.mkdir(parents=True,exist_ok=False)
    cases = list(subjects())
    assert len(cases)==244
    with (root/'subjects.jsonl').open('w') as f:
        for case in cases:
            print(json.dumps(case,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool,(root/'results.jsonl').open('w') as f:
        for row in pool.map(evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    scores = summarize(rows)
    (root/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for g,v in scores.items():
        p = v['48']['chosen']
        print(g,p['swaps'],p['correct'],p['wrong'],p['resolved'],p['exceptions'],p['exact'],flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]))
