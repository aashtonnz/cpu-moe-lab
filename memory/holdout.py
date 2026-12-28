"""Exploratory direct-model fallback on the second reviewer's fixed questions."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess

from compare import ROOT, MODELS, digest, write, POLICY
from measure import classify
from probe import run

SOURCE = Path(__file__).with_name('independent.json')
# Hand-recorded candidate vocabulary, including every destination in the rules.
NAMES = [('Birch','Maple'), ('Ash','Pine'), ('Cedar','Elm','Oak'),
         ('Lake','Hill'), ('Grove','Vale'), ('Bay','Park')]


def choices(pair):
    import hashlib
    return sorted([*NAMES[pair-1], 'UNKNOWN'],
                  key=lambda n: hashlib.sha256(f'holdout/{pair}/{n}'.encode()).digest())


def evaluate(out, model):
    rows = list(run(SOURCE))
    prompts = []
    for n, row in enumerate(rows):
        prompt = (POLICY + '\n\n' + row['rules'] + '\n' + row['question']
                  + '\n\nReturn exactly one of these names and nothing else. '
                  + ', '.join(choices(row['pair'])))
        prompts.append((str(n),[prompt]))
    stream = BytesIO()
    write(prompts,'lfm',stream)
    inputs, outputs = out/'review.in', out/'review.tsv'
    if model:
        if inputs.exists() or outputs.exists():
            raise FileExistsError('Use an empty directory')
        if digest(model) != MODELS['lfm25']['sha256']:
            raise ValueError("Model mismatch")
        out.mkdir(parents=True,exist_ok=True)
        inputs.write_bytes(stream.getvalue())
        driver = ROOT/'build-stage2/out/screen'
        with (out/'review.log').open('xb') as log:
            subprocess.run([driver,model,inputs,outputs,'32'],stderr=log,check=True,
                           env=dict(os.environ,OMP_NUM_THREADS='4'))
    lines = outputs.read_text().splitlines()
    if inputs.read_bytes()!=stream.getvalue() or len(lines)!=len(rows)+1 or not lines[0].startswith('warm\t'):
        raise ValueError("Unexpected review results")
    for n,(line,row) in enumerate(zip(lines[1:],rows)):
        key,_,stop,ms,_,data,_,_=line.split('\t')
        if key != str(n):
            raise ValueError('Unexpected order')
        text = bytes.fromhex(data).decode(errors='replace')
        choice,form = classify(text,choices(row['pair']),stop)
        fallback = choice if row['value']=='CLARIFY' else row['value']
        row.update(model=choice, response=text, formatted=form, model_ms=float(ms), fallback=fallback)
    return rows


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--model',type=Path)
    a = ap.parse_args()
    rows = evaluate(a.out,a.model)
    (a.out/'fallback.json').write_text(json.dumps(rows,indent=2)+'\n')
    for r in rows:
        print(r['expected'],r['value'],r['model'],r['fallback'])
