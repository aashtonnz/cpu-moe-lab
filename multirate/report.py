"""Recalculate the paired comparisons and transfer losses from saved measurements offline."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median

import numpy as np

from evaluate import MODES, ROUNDS, digest, summarise
from train import MODELS, SEEDS
from transfer import SOURCES, bpb


def report(folder):
    results = summarise(folder)
    meta = json.loads((folder/"run.json").read_text())
    for name, expected in meta["checkpoints"].items():
        if digest(folder/name) != expected:
            raise ValueError(f"Changed checkpoint {name}")
    for seed in SEEDS:
        for name in ("stride1", "stride8"):
            if digest(folder/f"{seed}_{name}.prob") != digest(folder/f"{seed}_{name}_stress.prob"):
                raise ValueError("Stress control changed predictions")
    print("Mode, mean bits/byte, median microseconds/byte per seed")
    for name in MODES:
        rows = [r for r in results if r["mode"] == name]
        print(name, round(mean(r["bits_per_byte"] for r in rows),5),
              *(round(r["median_us"],3) for r in rows))
    with (folder/"timing.csv").open() as f:
        times = {(int(r["seed"]),r["mode"],int(r["round"])):float(r["ns_per_byte"])
                 for r in csv.DictReader(f)}
    print("Baseline, candidate, median paired speedup, faster pairs out of", ROUNDS*len(SEEDS))
    for a,b in [("stride1","stride8"),("stride1_stress","stride8_stress"),
                ("stride1","stride0_lookup"),("stride1_lookup","stride0_lookup"),
                ("stride1_lookup","stride8_lookup"),("stride8_lookup","wide_lookup"),
                ("stride8","wide"),("stride0","stride0_lookup"),("stride1_stress","stride1")]:
        ratios = [times[s,a,r]/times[s,b,r] for s in SEEDS for r in range(ROUNDS)]
        print(a,b,round(median(ratios),4),sum(t>1 for t in ratios))
    alpha = {(r["seed"], r["mode"]): r["alpha"] for r in results}
    with (folder/"transfer.csv").open() as f:
        saved = list(csv.DictReader(f))
    expected = {}
    for label in SOURCES:
        lookup = np.fromfile(folder/f"{label}_lookup.prob", np.float32)
        expected[label,"","lookup"] = (1,bpb(lookup))
        for seed in SEEDS:
            for name in MODELS:
                raw = np.fromfile(folder/f"{label}_{seed}_{name}.prob", np.float32)
                w = alpha[seed, name+"_lookup"]
                expected[label,str(seed),name] = (0,bpb(raw))
                expected[label,str(seed),name+"_lookup"] = (w,bpb((1-w)*raw+w*lookup))
    for row in saved:
        w, value = expected.pop((row["sample"], row["seed"], row["mode"]))
        if w != float(row["alpha"]) or not math.isclose(value,float(row["bits_per_byte"]),abs_tol=1e-6):
            raise ValueError("Transfer scores disagree")
    if expected:
        raise ValueError("Missing transfer scores")
    print("Mean bits/byte by sample", *SOURCES)
    for name in MODES:
        if not name.endswith("_stress"):
            print(name, *(round(mean(float(r["bits_per_byte"]) for r in saved
                         if r["sample"]==label and r["mode"]==name),5) for label in SOURCES))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    report(p.parse_args().folder.resolve())
