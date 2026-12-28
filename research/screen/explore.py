"""Build a standalone local report. Treat all answer text as untrusted data."""
import json
import sys
from pathlib import Path

from diagnosis import ending_matches
from prompts import read
from run import MODELS
from score import summarize


def generate(root, out):
    answers = [json.loads(x) for x in (root / 'answers.jsonl').read_text().splitlines()]
    questions = {x['id']: x['turns'] for x in read('questions')}
    results = {}
    for key in MODELS:
        rows = [r for r in answers if r['model'] == key]
        summary = summarize(rows)
        for row in rows:
            row['ending'] = ending_matches(row)
            row['turns'] = questions[row['id']]
        results[key] = dict(summary=summary, rows={r['pair'] + r['variant']:r for r in rows})
    template = Path(__file__).with_name('explorer.html').read_text()
    safe = json.dumps(results, allow_nan=False).replace('<', '\\u003c')
    out.write_text(template.replace('__DATA__', safe))


if __name__ == '__main__':
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
