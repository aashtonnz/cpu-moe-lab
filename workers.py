"""Compare OpenMP with the built-in llama.cpp worker pool on a Linux CPU."""
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

from stage2 import ROOT, MODELS, BUILD, digest, host_info, prepare

PROMPTS = {
    "code": "Write a Python binary search function on a sorted list returning the index or -1, with docstring and edge cases.",
    "reasoning": "A train travels 120 km at 60 km/h and returns the same 120 km at 40 km/h. Derive the average speed step by step.",
    "prose": "Write a vivid opening paragraph about an observatory perched above a quiet winter coastline before dawn.",
}
MODES = ("openmp", "pool")
THREADS, TOKENS, REPEATS = 4, 32, 2


def run(folder):
    target = prepare(ROOT / "models", MODELS[0], False)
    bins = {k: BUILD / "out" / k for k in MODES}
    info = dict(host=host_info(), threads=THREADS, tokens=TOKENS, repeats=REPEATS, models=[MODELS[0]],
                llama_cpp="b8180", gpu="none", context=2048, sampling="greedy, EOG suppressed",
                prompts=PROMPTS, executable_sha256={k: digest(v) for k, v in bins.items()},
                source_sha256={p: digest(ROOT / p) for p in ("bench/model.hpp", "experiments/workers.cpp",
                                                            "experiments/workers.sh", "workers.py")})
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "run.json").open("x") as f:
        json.dump(info, f, indent=2)
    with (folder / "trials.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["repeat", "domain", "mode", "first_ms", "decode_ms", "token_ids"])
        for rep in range(REPEATS):
            for index, (domain, prompt) in enumerate(PROMPTS.items()):
                for mode in MODES[::-1] if (rep + index) % 2 else MODES:
                    row = subprocess.check_output([bins[mode], target, str(THREADS), str(TOKENS), prompt],
                                                  text=True, env=dict(os.environ, OMP_NUM_THREADS=str(THREADS)))
                    first, decode, ids = row.strip().split(",")
                    writer.writerow([rep + 1, domain, mode, first, decode, ids])
                    f.flush()
                    print(rep + 1, domain, mode, decode, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
