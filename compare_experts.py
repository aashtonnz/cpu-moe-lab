"""Compare matched replay timings and evaluate free answers separately."""
import json
import math
import sys
from pathlib import Path
from statistics import median

from experts import ARMS, FIXTURE, QUESTIONS, schedule
from stage2 import ROOT, digest


def unique_object(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def grade(expected, response, stop):
    if stop != "eog":
        return False
    if isinstance(expected, str):
        return response.strip().casefold() == expected.casefold()
    try:
        actual = json.loads(response, object_pairs_hook=unique_object)
    except ValueError:
        return False
    # Canonical JSON distinguishes booleans and floats from integer answers.
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def analyse(rows):
    index = {}
    for row in rows:
        key = row["mode"], row["repeat"], row["name"], row["experts"]
        if key in index:
            raise ValueError("Duplicate trial")
        index[key] = row
    required = {(m, r, d, k) for m, r, d, k, _, _ in schedule() if m != "warmup"}
    if set(index) != required:
        raise ValueError("Missing or unexpected trial")

    results = {}
    for arm in ARMS:
        records, choices, answers = [], {}, {}
        for name, fixture in FIXTURE.items():
            reference = fixture["tokens"]
            for rep in (1, 2, 3):
                row = index["replay", rep, name, arm]
                base = index["replay", rep, name, 8]
                ids = row["ids"]
                if (row["stop"] != "replay" or len(ids) != len(reference) or min(ids) < 0 or
                        row["expert_bytes"] != 92012544 * arm or row["shared_bytes"] != 819182448 or
                        not all(math.isfinite(row[k]) and row[k] > 0 for k in ("first_ms", "decode_ms"))):
                    raise ValueError("Bad replay measurements")
                if base["ids"] != reference:
                    raise ValueError("Eight-expert baseline differs from original run")
                if choices.setdefault(name, ids) != ids:
                    raise ValueError("Predicted IDs changed between repeats")
                records.append(dict(name=name, repeat=rep,
                                    decode_tps=(len(ids)-1)*1000/row["decode_ms"],
                                    decode_ratio=base["decode_ms"]/row["decode_ms"],
                                    request_ratio=(base["first_ms"] + base["decode_ms"]) /
                                                  (row["first_ms"] + row["decode_ms"])))
        for name, (group, _, expected) in QUESTIONS.items():
            row = index["answer", 1, name, arm]
            if (row["stop"] not in {"limit", "eog"} or len(row["ids"]) > 32 or
                    (row["stop"] == "limit") != (len(row["ids"]) == 32)):
                raise ValueError("Invalid answer length or stop reason")
            answers[name] = dict(group=group, expected=expected, response=row["response"], stop=row["stop"],
                                 passed=grade(expected, row["response"], row["stop"]))
        matches = {name: sum(a == b for a, b in zip(ids, FIXTURE[name]["tokens"], strict=True))
                   for name, ids in choices.items()}
        weight = index["replay", 1, "code", arm]
        results[arm] = dict(weight_bytes=weight["expert_bytes"] + weight["shared_bytes"],
                            replay=records, faster=sum(r["decode_ratio"] > 1 for r in records),
                            medians={k: median(r[k] for r in records)
                                     for k in ("decode_tps", "decode_ratio", "request_ratio")},
                            top1_matches=matches, positions=sum(map(len, choices.values())),
                            passed=sum(a["passed"] for a in answers.values()), answers=answers)
    return results


def validate_manifest(info):
    if (info["questions"] != json.loads(json.dumps(QUESTIONS)) or info["experts"] != list(ARMS)
            or info["answer_limit"] != 32 or info["replay_tokens"] != 25):
        raise ValueError("Run settings or questions differ from this grader")
    for name in ("experts.py", "experiments/replay.json", "experiments/experts.cpp",
                 "experiments/experts.sh", "bench/model.hpp", "bench/CMakeLists.txt"):
        if digest(ROOT / name) != info["source_sha256"].get(name):
            raise ValueError(f"Use the original experiment sources. Different hash for {name}")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    validate_manifest(json.loads((folder / "run.json").read_text()))
    with (folder / "trials.jsonl").open() as f:
        results = analyse(json.loads(line) for line in f)
    (folder / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    for k, r in results.items():
        print(k, r["medians"], r["faster"], r["top1_matches"], r["passed"])
        for name, answer in r["answers"].items():
            if not answer["passed"]:
                print(name, answer)
