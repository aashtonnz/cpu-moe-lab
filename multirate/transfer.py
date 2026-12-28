"""Stress the frozen Shakespeare predictors on new writing styles, without tuning or timing."""
import argparse
import csv
import hashlib
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
import torch

from evaluate import load, reference, summarise
from train import MODELS, SEEDS, dataset

SOURCES = {
    "alice": ("https://www.gutenberg.org/files/11/11-0.txt",
              "a3a27f8edbf7fcd9b8ba8435494440e24952deaa3e2f2d65192d4cb7ca403754"),
    "python": ("https://raw.githubusercontent.com/python/cpython/v3.12.0/Lib/argparse.py",
               "97e4748d9dd71994c979ddd3245bc84a209cf18e683a6c5a663886224f01d752"),
}
N = 55769


def bpb(p):
    if not (p.shape == (N,) and np.all(p>0) and np.all(p<=1.00001)):
        raise ValueError("Invalid probabilities")
    return float(-np.log2(p.astype(np.float64)).mean())


def main(folder):
    torch.set_num_threads(1)
    dataset(folder/"corpus.txt")
    alphas = {(r["seed"], r["mode"]): r["alpha"] for r in summarise(folder)}
    rows = []
    for label, (url, expected) in SOURCES.items():
        path = folder / (label+".dat")
        raw = path.read_bytes() if path.exists() else urllib.request.urlopen(url, timeout=60).read()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError(f"Source changed for {label}")
        sample = raw[10000:10000+N+1]
        x = torch.tensor(list(sample), dtype=torch.long)
        samplefile = folder/(label+".sample")
        samplefile.write_bytes(sample)
        probs = folder/(label+"_lookup.prob")
        subprocess.run([str(folder/"stream"),str(folder),str(samplefile),str(probs)],check=True)
        lookup = np.fromfile(probs, np.float32)
        rows.append([label,"","lookup",1,bpb(lookup)])
        for seed in SEEDS:
            for name in MODELS:
                alpha = alphas[seed, name+"_lookup"]
                raw_p = reference(load(folder, seed, name), x)
                raw_p.tofile(folder/f"{label}_{seed}_{name}.prob")
                rows.append([label,seed,name,0,bpb(raw_p)])
                rows.append([label,seed,name+"_lookup",alpha,bpb((1-alpha)*raw_p+alpha*lookup)])
    with (folder/"transfer.csv").open("w", newline="") as f:
        out = csv.writer(f,lineterminator="\n")
        out.writerow(["sample","seed","mode","alpha","bits_per_byte"])
        out.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    main(p.parse_args().folder.resolve())
