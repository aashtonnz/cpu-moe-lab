"""Tabulate a separate manual reading of the final conclusion on evidence tasks."""
import csv
from pathlib import Path
from prompts import read
from run import MODELS


def counts():
    with Path(__file__).with_suffix('.csv').open() as f:
        table = list(csv.DictReader(f))
    gold = {r['pair']+r['variant']:r['expected'] for r in read('rubric')
            if r['pair'].startswith('E')}
    if table[0] != dict(model='gold', **gold):
        raise ValueError('Reference key mismatch')
    if sorted(row['model'] for row in table[1:]) != sorted(MODELS):
        raise ValueError('Missing or duplicate entries')
    for row in table[1:]:
        present = sum(row[k] == v for k, v in gold.items() if v != 'UNKNOWN')
        absent = sum(row[k] == v for k,v in gold.items() if v == 'UNKNOWN')
        pairs = sum(all(row[f'E{i}{v}'] == gold[f'E{i}{v}'] for v in 'ab')
                    for i in range(1,7))
        yield row['model'], present, absent, pairs


if __name__ == '__main__':
    for values in counts():
        print(*values)
