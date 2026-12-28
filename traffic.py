"""Profile logical weight use in a single run of the pinned Linux CPU benchmark."""
import argparse
import csv
import itertools
import json
import math
import os
import subprocess
from collections import Counter
from pathlib import Path
from statistics import mean

from stage2 import BUILD, DOMAINS, MODELS, ROOT, WIDTHS, build, digest, host_info, prepare

THREADS, OUTPUTS = 4, 64
TARGET, DRAFT = 48, 28
TOP, EXPERTS = 8, 128


def check(condition, message):
    if not condition:
        raise ValueError(message)


def locality(steps, width):
    """Mean distinct IDs and exact expectation under uniform permutation of steps."""
    n = len(steps)
    check(1 <= width <= n, "Invalid window")
    observed = mean(len(set.union(*steps[i:i+width])) for i in range(n-width+1))
    counts = Counter(itertools.chain.from_iterable(steps))
    # A random window misses an expert iff all positions come from steps without it.
    shuffled = sum(1 - math.comb(n - c, width)/math.comb(n, width) for c in counts.values())
    return observed, shuffled


def routes(row, n):
    raw = list(map(int, row["ids"].split()))
    check(len(raw) == TOP*n and min(raw) >= 0 and max(raw) < EXPERTS, "Bad expert IDs")
    groups = [tuple(raw[i:i+TOP]) for i in range(0, len(raw), TOP)]
    check(all(len(set(group)) == TOP for group in groups), "Duplicate expert at one position")
    return groups


def footprint(batch, ops):
    """Count distinct weight bytes in this call. Only IQ3 dot inputs also count repeated rows."""
    n = int(batch["tokens"])
    target = int(batch["layers"]) == TARGET
    check(len(ops) == (579 if target else 311), "Incomplete operation trace")
    seen, selected, projections = set(), {}, set()
    shared, expert, embedding = 0, 0, 0
    dots = Counter()
    for row in ops:
        name, op, size = row["tensor"], row["op"], int(row["bytes"])
        check((op, name) not in seen and size > 0, "Duplicate or empty tensor")
        seen.add((op, name))
        kind = row["type"]
        if op == "GET_ROWS":
            check(name == "token_embd.weight", "Unexpected embedding table")
            # The drafter uses the same entire matrix again for the output head.
            if target:
                embedding += size // int(row["rows"]) * len(set(batch["input_ids"].split()))
        elif op == "MUL_MAT_ID":
            check(target and int(row["experts"]) == EXPERTS and size % EXPERTS == 0, "Bad expert shape")
            _, layer, projection, suffix = name.split(".")
            layer = int(layer)
            check(name == f"blk.{layer}.{projection}.weight" and 0 <= layer < TARGET
                  and projection in ("ffn_gate_exps", "ffn_up_exps", "ffn_down_exps"), "Bad projection")
            ids = routes(row, n)
            check(selected.setdefault(layer, ids) == ids, "Expert projections disagree")
            projections.add((layer, projection))
            expert += size // EXPERTS * len(set().union(*ids))
            dots[kind] += size // EXPERTS * TOP * n
        else:
            check(op in ("MUL_MAT", "MUL"), "Unexpected weight operation")
            shared += size
            if op == "MUL_MAT":
                dots[kind] += size * n
    check(len(projections) == (144 if target else 0), "Incomplete projection set")
    check(shared == (819181568 if target else 633495552), "Unexpected shared footprint")
    check(target or ("MUL_MAT", "token_embd.weight") in seen, "Missing tied output head")
    check(dots["iq3_s"] == int(batch["s_bytes"]) and dots["iq3_xxs"] == int(batch["xxs_bytes"]),
          "Observed IQ3 row calls differ from the traced model operations")
    return dict(shared=shared, embedding=embedding, expert=expert,
                iq3_dot=dots["iq3_s"] + dots["iq3_xxs"]), selected


def read_groups(folder):
    with (folder / "batches.csv").open() as f:
        batches = list(csv.DictReader(f))
    groups = []
    # The three fixed prompts exceed five tokens. No verification pass can exceed five.
    with (folder / "operations.csv").open() as f:
        grouped = itertools.groupby(csv.DictReader(f), lambda r: r["batch"])
        for i, (batch, (key, rows)) in enumerate(zip(batches, grouped, strict=True), 1):
            check(key == batch["batch"] == str(i), "Batch alignment error")
            n, layers = int(batch["tokens"]), int(batch["layers"])
            check(layers in (TARGET, DRAFT) and n == len(batch["input_ids"].split()) and n > 0,
                  "Invalid input shape")
            if n > 5 and layers == TARGET:
                groups.append([])
            check(groups, "Missing prompt")
            # Ignore the nine short warm-ups and all prompt evaluation.
            size, ids = footprint(batch, list(rows)) if n <= 5 and len(groups) > 9 else ({}, {})
            groups[-1].append((batch, size, ids))
    check(len(groups) == 18, "Expected nine warm-ups and nine trials")
    return groups[9:]


def check_draft_inputs(draft_inputs, tokens):
    # After full acceptance the first draft call can also catch up on the last proposal.
    # Its final input is still the first verification token.
    check(draft_inputs == tokens[:-1], "Draft history or proposal count mismatch")


def analyse(folder):
    with (folder / "trials.csv").open() as f:
        trials = list(csv.DictReader(f))
    baseline = {t["domain"]: t["token_ids"].split() for t in trials if int(t["k"]) == 0}
    expected = [(d, WIDTHS[(j+i) % 3]) for i, d in enumerate(DOMAINS) for j in range(3)]
    check([(t["domain"], int(t["k"])) for t in trials] == expected, "Unexpected trial order")
    records, windows = [], {}
    for trial, calls in zip(trials, read_groups(folder), strict=True):
        domain, k = trial["domain"], int(trial["k"])
        out = trial["token_ids"].split()
        check(len(out) == OUTPUTS and calls[0][0]["tokens"] == trial["prompt_tokens"], "Bad trial length")
        if k:
            check(calls[1][0]["input_ids"] == calls[0][0]["input_ids"]
                  and int(calls[1][0]["layers"]) == DRAFT, "Missing draft prompt")
        amount, steps = Counter(), [[] for _ in range(TARGET)]
        draft_inputs = []
        pos, passes, proposed = 0, 0, 0
        for batch, size, ids in calls[1+int(bool(k)):]:
            tokens = batch["input_ids"].split()
            check(size, "Unexpected prompt inside generation")
            if int(batch["layers"]) == DRAFT:
                check(k and len(tokens) <= 2, "Unexpected draft call")
                draft_inputs.append(tokens[-1])
                amount["draft"] += size["shared"]
                continue
            check_draft_inputs(draft_inputs, tokens)
            draft_inputs.clear()
            check(tokens[0] == out[pos] and len(tokens) == min(k+1, OUTPUTS-1-pos), "Wrong target history")
            for field, count in size.items():
                amount[field] += count
            if not k:
                for layer in range(TARGET):
                    steps[layer].append(set(ids[layer][0]))
            # One correction or bonus follows the matching draft prefix.
            accepted = 0
            for token in tokens[1:]:
                if token != out[pos+1+accepted]:
                    break
                accepted += 1
            pos += accepted + 1
            passes += 1
            proposed += len(tokens)-1
        check(not draft_inputs and pos == OUTPUTS-1 and passes == int(trial["passes"]) and proposed == int(trial["proposed"])
              and pos-passes == int(trial["accepted"]), "Inconsistent proposal accounting")
        if not k:
            windows[domain] = {}
            for width in (2, 5, 6, 7):
                observed, shuffled = zip(*(locality(layer, width) for layer in steps))
                windows[domain][width] = dict(actual=mean(observed), shuffled=mean(shuffled))
        target = amount["shared"] + amount["expert"] + amount["embedding"]
        records.append(dict(domain=domain, k=k, exact=out == baseline[domain], passes=passes,
                            evaluated_positions=passes+proposed, emitted=pos,
                            distinct_target_bytes_per_token=target/pos,
                            distinct_expert_bytes_per_token=amount["expert"]/pos,
                            distinct_draft_bytes_per_token=amount["draft"]/pos,
                            iq3_dot_bytes_per_token=amount["iq3_dot"]/pos))
    return dict(trials=records, ordinary_distinct_experts=windows)


def metadata(exe):
    pmu = Path("/sys/bus/event_source/devices")
    cache = Path("/sys/devices/system/cpu/cpu0/cache/index3/size")
    sources = ["bench/main.cpp", "bench/model.hpp", "bench/CMakeLists.txt",
               "experiments/trace.cpp", "experiments/trace.sh"]
    return dict(host=host_info(), pmu_devices=sorted(p.name for p in pmu.iterdir()) if pmu.is_dir() else None,
                cpu0_cache_index3=cache.read_text().strip() if cache.is_file() else None,
                gpu="none", threads=THREADS, tokens=OUTPUTS, repeats=1, models=MODELS,
                llama_cpp="b8180", context=2048, sampling="greedy, EOG suppressed",
                executable_sha256=digest(exe), source_sha256={p: digest(ROOT / p) for p in sources},
                quantity="Logical bytes of distinct weights per call and repeated IQ3 dot inputs. No DRAM counters.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--analyse", action="store_true", help="reuse a completed trace")
    parser.add_argument("--download", action="store_true", help="fetch the pinned weights if missing")
    args = parser.parse_args()
    if not args.analyse:
        args.folder.mkdir(parents=True, exist_ok=False)
        models = [prepare(ROOT / "models", m, args.download) for m in MODELS]
        build()
        subprocess.run(["bash", ROOT / "experiments/trace.sh"], check=True)
        exe = BUILD / "out/cpu-trace"
        (args.folder / "run.json").write_text(json.dumps(metadata(exe), indent=2))
        with (args.folder / "trials.csv").open("x") as out:
            subprocess.run([exe, *models, str(THREADS), str(OUTPUTS), "1"], cwd=args.folder,
                           env=dict(os.environ, OMP_NUM_THREADS=str(THREADS)), stdout=out, check=True)
    result = analyse(args.folder)
    (args.folder / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    for r in result["trials"]:
        print(r["domain"], "k", r["k"], "exact" if r["exact"] else "different output",
              "target GB/token", round(r["distinct_target_bytes_per_token"]/1e9, 3),
              "draft GB/token", round(r["distinct_draft_bytes_per_token"]/1e9, 3))


if __name__ == "__main__":
    main()
