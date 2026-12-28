"""Does a suffix match add anything beyond smoothing with global byte frequencies?"""
import argparse
import csv
from pathlib import Path

import numpy as np
import torch

from evaluate import load, reference, summarise
from train import SEEDS, MODELS, dataset
from transfer import SOURCES, bpb, N


def tune(neural, prior):
    losses = [bpb((1-w)*neural+w*prior) for w in np.arange(21)/20]
    return int(np.argmin(losses))/20


def scores(folder):
    alphas = {(r["seed"], r["mode"]): r["alpha"] for r in summarise(folder)}
    prior = {label: np.fromfile(folder/f"{label}_prior.prob", np.float32)
             for label in ("validation", "test", *SOURCES)}
    rows = []
    for seed in SEEDS:
        for name in MODELS:
            val = np.fromfile(folder/f"validation_{seed}_{name}.prob", np.float32)
            w = tune(val, prior["validation"])
            a = alphas[seed,name+"_lookup"]
            for label in ("test", *SOURCES):
                prefix = "" if label=="test" else label+"_"
                neural = np.fromfile(folder/f"{prefix}{seed}_{name}.prob", np.float32)
                path = f"{seed}_lookup.prob" if label=="test" else f"{label}_lookup.prob"
                lookup = np.fromfile(folder/path, np.float32)
                rows.append([label,seed,name,w,bpb((1-w)*neural+w*prior[label]),
                             a,bpb((1-a)*neural+a*prior[label]),bpb((1-a)*neural+a*lookup)])
    return rows


def main(folder, offline):
    torch.set_num_threads(1)
    path = folder/"ablation.csv"
    if not offline:
        train, val, test = dataset(folder/"corpus.txt")
        prior = (np.bincount(train.numpy(), minlength=256)+1).astype(np.float32)
        prior /= prior.sum()
        for label, sample in [("validation", val.numpy()), ("test", test.numpy())] + [
                (k, np.fromfile(folder/(k+".sample"), np.uint8)) for k in SOURCES]:
            if len(sample)!=N+1:
                raise ValueError("Incorrect input length")
            prior[sample[1:]].tofile(folder/f"{label}_prior.prob")
        for seed in SEEDS:
            for name in MODELS:
                reference(load(folder,seed,name),val).tofile(folder/f"validation_{seed}_{name}.prob")
    rows = scores(folder)
    if offline:
        with path.open() as f:
            saved = list(csv.reader(f))[1:]
        for a,b in zip(rows,saved,strict=True):
            if list(map(str,a[:3])) != b[:3]:
                raise ValueError("Wrong row")
            np.testing.assert_allclose(a[3:],list(map(float,b[3:])),atol=1e-6,rtol=0)
    else:
        with path.open("w",newline="") as f:
            out = csv.writer(f,lineterminator="\n")
            out.writerow(["sample","seed","model","prior_alpha","prior_bpb",
                          "lookup_alpha","prior_at_lookup_alpha_bpb","lookup_bpb"])
            out.writerows(rows)
    for label in ("test", *SOURCES):
        for name in MODELS:
            subset = [r[3:] for r in rows if r[0]==label and r[2]==name]
            print(label,name,np.mean(subset,axis=0).round(5))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--offline",action="store_true")
    args = p.parse_args()
    main(args.folder.resolve(), args.offline)
