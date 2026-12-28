"""Strict separation replay. Compare raw traces and decisions, excluding the clock."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

import study
import variety
from generate import generate

HERE = Path(__file__).resolve().parent


def restricted(teacher):
    def make(row, graphs):
        return teacher({'kind': row['kind'], 'rules': row['rules']}, graphs)
    return make


def read(path):
    return map(json.loads, path.read_text().splitlines())


def compare(folder):
    for first in (True, False):
        mod = study if first else variety
        manifest = 'lock.sha256' if first else 'followup.sha256'
        source = (generate if first else variety.cases)((HERE / manifest).read_bytes())
        root = folder / ('run' if first else 'variety')
        inputs = read((folder if first else root) / 'subjects.jsonl')
        baseline = read(root / 'results.jsonl')
        extras = [variety.extra(i) for i in range(4)]
        tables = [variety.Space(g, True) for g in extras]
        results = []
        for raw, case, original in zip(source, inputs, baseline, strict=True):
            if json.loads(json.dumps(raw)) != case:
                raise ValueError('Data regeneration mismatch')
            for k in ('train', 'test'):
                case[k]['nodes'] = [k+str(i) for i in range(len(case[k]['nodes']))]
            if first:
                fresh = study.evaluate(case)
            else:
                with patch.object(variety, 'teacher', restricted(variety.teacher)):
                    fresh = variety.evaluate(case, extras, tables)
            for rec in (fresh, original):
                for v in rec['methods'].values():
                    del v['ms' if first else 'selection_ms']
            if json.loads(json.dumps(fresh)) != original:
                raise ValueError(case['name'])
            results.append(fresh)
        summary = mod.summarize(results)
        if summary != json.loads((root / 'scores.json').read_text()):
            raise ValueError('Score mismatch')
        print(root.name, len(results), 'subjects reproduced with neutral names and restricted inputs', flush=True)


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
