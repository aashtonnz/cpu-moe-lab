"""Score independent language probes separately from developer fixtures."""
import json
from pathlib import Path
import sys

from english import answer, Clarify


def run(path):
    for row in json.loads(Path(path).read_text()):
        try:
            d = answer(row['rules'], row['question'])
            value, reason = d.answer, d.reason
        except Clarify as e:
            value, reason = 'CLARIFY', str(e)
        yield dict(**row, value=value, reason=reason, correct=value == row['expected'])


if __name__=='__main__':
    print(json.dumps(list(run(sys.argv[1])),indent=2))
