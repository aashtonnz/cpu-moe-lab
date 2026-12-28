"""Secondary sensitivity check on completed answers. Never changes the strict score."""
import json
import re
import sys
from pathlib import Path

from run import MODELS
from score import summarize


def ending_matches(row):
    if not row['eligible']:
        return False
    if row['correct']:
        return True
    # Only consider a complete final line or block, never an arbitrary substring.
    text = row['answer'].strip()
    if text.endswith('\n```'):
        text = text[:-4].rstrip()
    count = len(row['expected'].splitlines())
    block = '\n'.join(text.splitlines()[-count:]).strip()
    def unwrap(value):
        for delim in ('**', '`'):
            if value.startswith(delim) and value.endswith(delim):
                return value[len(delim):-len(delim)].strip()
        return value

    block = re.sub(r'^(?:#{1,6}\s+)?(?:✅\s*)?', '', block, count=1)
    block = unwrap(block)
    block = re.sub(r'^(?:final answer|answer|result)\s*:\s*', '', block, count=1, flags=re.I)
    block = unwrap(block)
    return block == row['expected']


def metrics(rows):
    changed = [dict(r, correct=ending_matches(r)) for r in rows]
    secondary = summarize(changed)
    return dict(ending_exact=secondary['exact'], ending_pairs=secondary['pairs'],
                extra=[r['pair'] + r['variant'] for r in rows
                       if not r['correct'] and ending_matches(r)],
                non_eog=sum(r['stop'] != 'eog' for r in rows),
                long_answers=sum(r['output_reference'] >= 100 for r in rows))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    answers = [json.loads(s) for s in (root/'answers.jsonl').read_text().splitlines()]
    scores = {name: metrics([r for r in answers if r['model'] == name]) for name in MODELS}
    (root/'sensitivity.json').write_text(json.dumps(scores, indent=2)+'\n')
