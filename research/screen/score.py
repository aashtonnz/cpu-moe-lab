"""Score exact cases only. No parsing of explanations or fuzzy matching."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

from prompts import read, subset
from run import MODELS, digest

TOKENIZER_SHA = 'aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
FAMILIES = 'ERMCI'


def parse(line, key, tokenizer):
    tag, prompt, stop, wall, rss, raw, ids, timing = line.split('\t')
    elapsed = float(wall)
    if tag != key or stop not in ('length', 'timeout', 'eog'):
        raise ValueError(f'Unexpected row for {key}')
    if not math.isfinite(elapsed) or elapsed <= 0 or int(prompt) <= 0:
        raise ValueError('Invalid request metadata')
    tokens = [int(i) for i in ids.split(',') if i]
    times = [float(t) for t in timing.split(',') if t]
    if len(tokens) != len(times) or len(times) > 512 or (stop == 'length' and len(times) != 512):
        raise ValueError('Invalid token count')
    if not all(0 <= t <= elapsed for t in times) or times != sorted(times):
        raise ValueError('Invalid timestamps')
    data = bytes.fromhex(raw)
    try:
        answer = data.decode('utf8')
        valid = True
    except UnicodeDecodeError:
        answer = data.decode('utf8', errors='replace')
        valid = False
    count = len(tokenizer.encode(answer, add_special_tokens=False).ids)
    eligible = (valid and bool(answer.strip()) and stop == 'eog' and elapsed <= 180000
                and count <= 512)
    return dict(id=key, answer=answer, stop=stop, eligible=eligible, prompt_native=int(prompt),
                output_native=len(tokens), output_reference=count, elapsed_ms=elapsed,
                first_piece_ms=times[0] if times else None, peak_kib=int(rss))


def grade(path, tokenizer):
    keys = [key for key, _ in subset()]
    gold = {r['id']: r for r in read('rubric')}
    lines = path.read_text().splitlines()
    if len(lines) != len(keys) + 1:
        raise ValueError(f'Incomplete or duplicate records in {path}')
    parse(lines[0], 'warm', tokenizer)
    results = []
    for key, line in zip(keys, lines[1:]):
        row = parse(line, key, tokenizer)
        row.update(gold[key])
        row['correct'] = row['eligible'] and row['answer'].strip() == row['expected']
        results.append(row)
    return results


def summarize(rows):
    pairs = {}
    for r in rows:
        pair = pairs.setdefault(r['pair'], {})
        if r['variant'] in pair:
            raise ValueError('Duplicate variant')
        pair[r['variant']] = r
    if set(pairs) != {f + str(i) for f in FAMILIES for i in range(1, 7)}:
        raise ValueError('Wrong pair set')
    if any(set(p) != {'a','b'} for p in pairs.values()):
        raise ValueError('Missing variant')
    both = [k for k,p in pairs.items() if all(r['correct'] for r in p.values())]
    scores = {f: sum(k[0] == f for k in both) for f in FAMILIES}
    missing = [r for r in rows if r['expected'] == 'UNKNOWN']
    if len(missing) != 6:
        raise ValueError('Incorrect support balance')
    same = sum(p['a']['answer'].strip() == p['b']['answer'].strip() and
               all(r['eligible'] for r in p.values()) for p in pairs.values())
    known = sum(r['correct'] for r in missing)
    fails = (len(both) < 24 or min(scores.values()) < 4 or known < 6)
    return dict(exact=sum(r['correct'] for r in rows), pairs=len(both), **scores,
                missing=known, identical=same, fails_necessary_condition=fails,
                invalid=sum(not r['eligible'] for r in rows),
                median_ms=round(median(r['elapsed_ms'] for r in rows), 2),
                total_s=round(sum(r['elapsed_ms'] for r in rows) / 1000, 2),
                peak_kib=max(r['peak_kib'] for r in rows))


def main():
    from tokenizers import Tokenizer
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('tokenizer', type=Path)
    args = parser.parse_args()
    if digest(args.tokenizer) != TOKENIZER_SHA:
        raise ValueError('Wrong reference tokenizer')
    tok = Tokenizer.from_file(str(args.tokenizer))
    summary = []
    responses = []
    for model in MODELS:
        rows = grade(args.directory / (model + '.tsv'), tok)
        summary.append(dict(model=model, **summarize(rows)))
        responses.extend(dict(model=model, **row) for row in rows)
    with (args.directory / 'summary.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=summary[0], lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
    with (args.directory / 'answers.jsonl').open('w') as f:
        for r in responses:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
