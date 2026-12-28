"""Measure the effect of reusing instructions across three different questions."""
import argparse
import csv
import json
import math
import os
import subprocess
import time
from pathlib import Path
from statistics import median

from stage2 import ROOT, MODELS, DOMAINS, build, digest, host_info, prepare

MODES = ("whole", "split", "reuse")


def first_difference(a, b):
    return next(i for i, (x, y) in enumerate(zip(a, b), 1) if x != y)


def analyse(rows, tokens, repeats):
    data = {}
    prefix = None
    sizes = {}
    for r in rows:
        rep, pos, mode = int(r["repeat"]), int(r["position"]), r["mode"]
        key = rep, pos, mode
        if (key in data or not 1 <= rep <= repeats or pos not in (1, 2, 3)
                or mode not in MODES or r["domain"] != DOMAINS[(pos + rep - 2) % 3]):
            raise ValueError("Unexpected trial or order")
        shared, size = int(r["prefix_tokens"]), int(r["prompt_tokens"])
        if prefix is None:
            prefix = shared
        used = shared if mode == "reuse" and pos > 1 else 0
        if (not 0 < shared < size or shared != prefix or int(r["reused_tokens"]) != used
                or sizes.setdefault(r["domain"], size) != size):
            raise ValueError("Unexpected prompt or cache state")
        ids = tuple(map(int, r["token_ids"].split()))
        first, decode = float(r["first_ms"]), float(r["decode_ms"])
        if len(ids) != tokens or min(ids) < 0 or not all(math.isfinite(x) and x > 0 for x in (first, decode)):
            raise ValueError("Invalid output or timing")
        data[key] = (ids, first, first + decode)
    if len(data) != repeats * 9 or not data:
        raise ValueError("Incomplete trial set")

    results = {"shared_tokens": prefix, "requests": 3 * repeats}
    for reference in ("whole", "split"):
        hits, sessions, mismatches = [], [], []
        for rep in range(1, repeats + 1):
            pairs = [(data[rep, pos, reference], data[rep, pos, "reuse"]) for pos in (1, 2, 3)]
            for pos, (a, b) in enumerate(pairs, 1):
                if a[0] != b[0]:
                    mismatches.append({"repeat": rep, "position": pos,
                                       "first_difference": first_difference(a[0], b[0])})
                elif pos > 1:
                    hits.append((a[1], b[1]))
            if all(a[0] == b[0] for a, b in pairs):
                sessions.append((sum(a[2] for a, b in pairs), sum(b[2] for a, b in pairs)))
        results[reference] = dict(mismatches=mismatches, exact_requests=3 * repeats - len(mismatches),
                                  followup_first_ms=compare(hits), session_ms=compare(sessions))
    return results


def compare(pairs):
    if not pairs:
        return {"pairs": 0}
    return dict(pairs=len(pairs), faster=sum(b < a for a, b in pairs),
                reference_median=median(a for a, b in pairs), reuse_median=median(b for a, b in pairs),
                median_fraction_saved=median(1 - b/a for a, b in pairs), measurements=pairs)


def metadata(exe, threads, tokens, repeats):
    sources = ("bench/prefix.cpp", "bench/model.hpp", "bench/CMakeLists.txt")
    return dict(host=host_info(), threads=threads, tokens=tokens, repeats=repeats, models=[MODELS[0]],
                llama_cpp="b8180", context=2048, sampling="greedy, EOG suppressed",
                executable_sha256=digest(exe), source_sha256={p: digest(ROOT / p) for p in sources})


def save(dest, tokens, repeats):
    with (dest / "trials.csv").open(newline="") as f:
        result = analyse(csv.DictReader(f), tokens, repeats)
    (dest / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    for mode in ("whole", "split"):
        stats = result[mode]
        print(f"{mode} vs reuse  {stats['exact_requests']}/{result['requests']} exact outputs")
        for name in ("followup_first_ms", "session_ms"):
            group = stats[name]
            if group["pairs"]:
                print(f"  {name}  {group['pairs']} exact pairs  {group['reference_median']:.1f} → "
                      f"{group['reuse_median']:.1f} ms  median time saved {group['median_fraction_saved']:.1%}")
        if stats["mismatches"]:
            print("  WARNING  Token mismatch. See summary.json for details.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=ROOT / "models")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--tokens", type=int, default=24)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not (1 <= args.threads <= 256 and 2 <= args.tokens <= 1792 and args.repeats >= 1):
        parser.error("Use 1–256 threads, 2–1792 tokens and at least one repeat.")
    dest = args.output or ROOT / "stage2-runs" / time.strftime("prefix-%Y%m%d-%H%M%S")
    dest.mkdir(parents=True, exist_ok=False)
    target = prepare(args.models, MODELS[0], args.download)
    exe = build("cpu-prefix")
    settings = args.threads, args.tokens, args.repeats
    (dest / "run.json").write_text(json.dumps(metadata(exe, *settings), indent=2) + "\n")
    print(f"Writing {dest}", flush=True)
    with (dest / "trials.csv").open("w", newline="") as out:
        subprocess.run([exe, target, *map(str, settings)], check=True, stdout=out,
                       env=dict(os.environ, OMP_NUM_THREADS=str(args.threads)))
    save(dest, args.tokens, args.repeats)


if __name__ == "__main__":
    main()
