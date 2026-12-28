"""T-83 repeats the frozen T-82 study with independent seed material."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import study80
import study82


def run(root):
    root.mkdir(parents=True,exist_ok=False)
    cases = list(study82.subjects(Path(__file__).with_name('early.sha256').read_bytes()))
    assert len(cases)==228
    with (root/'subjects.jsonl').open('w') as f:
        for case in cases:
            print(json.dumps(case,separators=(',',':')),file=f)
    rows = []
    with ProcessPoolExecutor(max_workers=3,initializer=study80.init) as pool,(root/'results.jsonl').open('w') as f:
        for row in pool.map(study82.evaluate,cases):
            print(json.dumps(row,separators=(',',':')),file=f,flush=True)
            rows.append(row)
    scores = study82.summarize(rows)
    (root/'scores.json').write_text(json.dumps(scores,separators=(',',':'))+'\n')
    for b in ('32','48'):
        for m,p in scores['local'][b].items():
            print(b,m,p['changed'],p['correct'],p['wrong'],p['resolved'],p['exceptions'],p['exact'])


if __name__=='__main__':
    run(Path(sys.argv[1]))
