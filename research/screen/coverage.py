"""Hindsight coverage is an upper bound on selection among these exact replies."""
import json
import sys
from pathlib import Path

from diagnosis import ending_matches
from run import MODELS
from score import summarize


def coverage(rows, models):
    selected = {m: [r for r in rows if r["model"] == m] for m in models}
    for responses in selected.values():
        summarize(responses)
    keys = {r['pair']+r['variant'] for r in next(iter(selected.values()))}
    winners = {k: [] for k in sorted(keys)}
    for m,responses in selected.items():
        for r in responses:
            if r['correct']:
                winners[r['pair'] + r['variant']].append(m)
    pairs = {k[:-1] for k in keys}
    one = [p for p in pairs if set(winners[p+'a']) & set(winners[p+'b'])]
    any_model = [p for p in pairs if winners[p+'a'] and winners[p+'b']]
    return dict(models=list(models), exact=sum(bool(m) for m in winners.values()),
                same_model_pairs=len(one), any_model_pairs=len(any_model),
                impossible_pairs=sorted(pairs.difference(any_model)),
                missed_by_all=[k for k,models in winners.items() if not models],
                correct_by_case=winners)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    rows = [json.loads(s) for s in (root/'answers.jsonl').read_text().splitlines()]
    groups = dict(all_files=list(MODELS),
                  up_to_1_2b=[k for k in MODELS if k not in ('qwen30','lfm8')])
    checks = {k: coverage(rows, v) for k,v in groups.items()}
    endings = [dict(r, correct=ending_matches(r)) for r in rows]
    checks['post_hoc_endings'] = coverage(endings, list(MODELS))
    (root/'coverage.json').write_text(json.dumps(checks, indent=2)+'\n')
