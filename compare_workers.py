"""Summarise exact output pairs from workers.py."""
import csv
import json
import math
import sys
from pathlib import Path
from statistics import median

from workers import MODES, PROMPTS, REPEATS, TOKENS


def compare(rows):
    data = {}
    for row in rows:
        key = int(row["repeat"]), row["domain"], row["mode"]
        first, decode = float(row["first_ms"]), float(row["decode_ms"])
        ids = tuple(map(int, row["token_ids"].split()))
        if (key in data or not 1 <= key[0] <= REPEATS or key[1] not in PROMPTS or key[2] not in MODES
                or len(ids) != TOKENS or min(ids) < 0 or not all(math.isfinite(t) and t > 0 for t in (first, decode))):
            raise ValueError("Invalid or duplicate worker trial")
        data[key] = ids, decode, first + decode
    if len(data) != len(PROMPTS) * REPEATS * len(MODES):
        raise ValueError("Missing trials")
    matched, mismatches = [], []
    for rep in range(1, REPEATS + 1):
        for domain in PROMPTS:
            base, pool = (data[rep, domain, m] for m in MODES)
            if base[0] != pool[0]:
                mismatches.append((rep, domain))
                continue
            matched.append(dict(repeat=rep, domain=domain, decode_ratio=base[1] / pool[1],
                                request_ratio=base[2] / pool[2], openmp_tps=(TOKENS - 1)*1000/base[1],
                                pool_tps=(TOKENS - 1)*1000/pool[1]))
    return dict(exact_pairs=matched, mismatches=mismatches,
                pool_decode_wins=sum(pair["decode_ratio"] > 1 for pair in matched),
                medians={k: median(r[k] for r in matched)
                         for k in ("openmp_tps", "pool_tps", "decode_ratio", "request_ratio")} if matched else {})


if __name__ == "__main__":
    with (Path(sys.argv[1]) / "trials.csv").open(newline="") as f:
        print(json.dumps(compare(csv.DictReader(f)), indent=2))
