"""Export trained models to a batch-one CPU runner. Verify the resulting probabilities."""
import argparse
import csv
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
from pathlib import Path
from statistics import median

import numpy as np
import torch

from model import make_model, WideModel
from train import SEEDS, MODELS, dataset, SHA

HERE = Path(__file__).resolve().parent


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(folder, seed, variant):
    path = folder / f"seed{seed}_{variant}"
    model = make_model(variant)
    model.load_state_dict(torch.load(path.with_suffix(".pt"), weights_only=True, map_location="cpu"))
    return model.eval()


def export(model, path):
    # Keep fixed binary offsets. The unused slow section is zero padding in the fast-only export.
    params = model.state_dict()
    with path.open("wb") as f:
        for block in ("fast", "head", "slow", "project", "embed"):
            if isinstance(model, WideModel) and block in ("slow", "project"):
                continue
            if block in ("slow", "project") and not model.stride:
                padding = 3*192*(128+192+2) if block == "slow" else (192+1)*48
                f.write(bytes(padding*4))
            elif block in ("fast", "slow"):
                for side in ("ih", "hh"):
                    for name in ("weight", "bias"):
                        params[f"{block}.{name}_{side}_l0"].numpy().tofile(f)
            else:
                params[block+".weight"].numpy().tofile(f)
                if block != "embed":
                    params[block+".bias"].numpy().tofile(f)


@torch.no_grad()
def reference(model, test):
    # Non-overlapping 64-input segments, plus the final partial segment.
    values = []
    for start in range(0, len(test)-1, 64*64):
        x = test[start:start+4096+1]
        n = len(x)-1
        padded = torch.nn.functional.pad(x[:-1], (0, (-n) % 64), value=256)
        prob = model(padded.view(-1,64)).flatten(0,1)[:n].softmax(-1)
        values.append(prob[torch.arange(n), x[1:]])
    return torch.cat(values).numpy()


def check(folder, test):
    errors = {}
    for seed in SEEDS:
        for variant in MODELS:
            name = f"{seed}_{variant}"
            actual = np.fromfile(folder / f"{name}.prob", dtype=np.float32)
            expected = reference(load(folder, seed, variant), test)
            np.testing.assert_allclose(actual, expected, atol=2e-5, rtol=2e-4)
            errors[name] = float(np.max(np.abs(actual - expected)))
            if variant in ("stride1","stride8"):
                np.testing.assert_array_equal(actual, np.fromfile(folder / f"{name}_stress.prob", np.float32))
    return errors


MODES = ("lookup", *MODELS, *(v+"_lookup" for v in MODELS), "stride1_stress", "stride8_stress")
ROUNDS = 2*len(MODES)


def validate_keys(scores, timings):
    expected = {(str(seed), mode) for seed in SEEDS for mode in MODES}
    keys = {(r["seed"], r["mode"]) for r in scores}
    if len(scores) != len(expected) or keys != expected or len(timings) != ROUNDS*len(expected):
        raise ValueError("Missing, duplicate or unexpected measurements")


def check_mix(blend, neural, lookup, alpha):
    if not 0 <= alpha <= 1 or abs(20*alpha-round(20*alpha)) > 1e-5:
        raise ValueError("Invalid mixture weight")
    np.testing.assert_allclose(blend, (1-alpha)*neural+alpha*lookup, atol=1e-7, rtol=1e-5)


def summarise(folder):
    with (folder/"scores.csv").open() as f:
        scores = list(csv.DictReader(f))
    with (folder/"timing.csv").open() as f:
        timings = list(csv.DictReader(f))
    validate_keys(scores, timings)
    results = []
    for s in scores:
        key = s["seed"], s["mode"]
        samples = [r for r in timings if (r["seed"], r["mode"]) == key]
        times = [float(r["ns_per_byte"]) for r in samples]
        raw = np.fromfile(folder / f"{key[0]}_{key[1]}.prob", dtype=np.float32)
        if not (np.all(raw>0) and np.all(raw<=1.00001)):
            raise ValueError(f"Invalid probabilities for {key}")
        if key[1].endswith("_lookup"):
            base = key[1].removesuffix("_lookup")
            check_mix(raw, np.fromfile(folder / f"{key[0]}_{base}.prob", np.float32),
                      np.fromfile(folder / f"{key[0]}_lookup.prob", np.float32), float(s["alpha"]))
        elif float(s["alpha"]) != int(key[1] == "lookup"):
            raise ValueError("Unexpected mixture weight")
        bpb = -np.log2(raw.astype(np.float64)).mean()
        if (sorted(int(r["round"]) for r in samples) != list(range(ROUNDS))
                or not all(math.isfinite(x) and x>0 for x in times)
                or len(raw)!=55769 or not math.isclose(bpb,float(s["bits_per_byte"]),abs_tol=1e-6)):
            raise ValueError(f"Invalid measurements for {key}")
        results.append(dict(seed=int(key[0]), mode=key[1], alpha=float(s["alpha"]),
                            bits_per_byte=float(bpb), median_us=median(times)/1000))
    return results


def main(folder):
    torch.set_num_threads(1)
    train, val, test = dataset(folder/"corpus.txt")
    sizes = {}
    for seed in SEEDS:
        for variant in MODELS:
            m = load(folder,seed,variant)
            sizes[variant] = sum(p.numel() for p in m.parameters())
            export(m,folder/f"seed{seed}_{variant}.bin")
    lib = Path(torch.__file__).resolve().parent/"lib"
    exe = folder/"stream"
    subprocess.run(["g++","-O3","-march=native","-std=c++17",str(HERE/"stream.cpp"),
                    "-L"+str(lib),"-Wl,-rpath,"+str(lib),"-ltorch_cpu","-o",str(exe)], check=True)
    subprocess.run([str(exe), str(folder)], check=True,
                   env=dict(os.environ, MKL_NUM_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1"))
    results = summarise(folder)
    errors = check(folder, test)
    cpu = next(line.split(":",1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    meta = dict(cpu=cpu, arch=platform.machine(), gpu="none", inference_threads=1, torch=torch.__version__,
                numpy=np.__version__, python=sys.version, gcc=subprocess.getoutput("g++ --version").splitlines()[0],
                corpus_sha256=SHA, splits=[len(train),len(val), len(test)], parameters=sizes,
                sources={p.name:digest(p) for p in HERE.iterdir() if p.suffix in (".cpp",".py",".sh")},
                checkpoints={p.name:digest(p) for p in folder.glob("*.pt")}, executable_sha256=digest(exe),
                max_abs_error=errors)
    (folder/"run.json").write_text(json.dumps(meta,indent=2)+"\n")
    (folder/"summary.json").write_text(json.dumps(results,indent=2)+"\n")
    for r in results:
        print(r["seed"], r["mode"], round(r["alpha"],2), round(r["bits_per_byte"],4), round(r["median_us"],2))
    print("Max reference error",max(errors.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    main(p.parse_args().folder.resolve())
