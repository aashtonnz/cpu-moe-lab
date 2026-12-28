"""Run the same chat model on English instructions and on prewritten event records."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from cases import CASES, question

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/screen"))
from prompts import write
from run import MODELS, digest

POLICY = (
    "Route one item. Apply only rules for its labels and day. "
    "For each label the latest active assignment wins. A withdrawal clears earlier "
    "assignments for that label. The latest priority declaration replaces previous ones. "
    "If its label matches an active rule it outranks other labels. Use the default only "
    "when no specific assignment applies. Return UNKNOWN if top destinations disagree "
    "or there is no applicable rule."
)


def options(case):
    names = {event[2] for event in case.events if event[0] == 'set'} | {'UNKNOWN'}
    return sorted(names, key=lambda n: hashlib.sha256((case.name + '/' + n).encode()).digest())


def batch():
    prompts = []
    for i, case in enumerate(CASES):
        for j, (day, labels, _, _) in enumerate(case.questions):
            for style in ('plain', 'paraphrase', 'record'):
                if style == 'record':
                    body = ('Events in order. Set rows contain label, destination and day. '
                            'The * label is the default. Any day includes today and tomorrow.\n'
                            + json.dumps(case.events) + '\n'
                            + json.dumps(dict(day=day, labels=labels)))
                else:
                    body = getattr(case, style) + '\n' + question(day, labels, style)
                prompt = (POLICY + '\n\n' + body + '\n\nReturn exactly one of these names '
                          'and nothing else. ' + ', '.join(options(case)))
                key = hashlib.sha256(f"dispatch-v1/{i}/{j}/{style}".encode()).hexdigest()[:16]
                prompts.append((key, i, j, style, prompt))
    return sorted(prompts)


def run(path, out):
    entry = MODELS["lfm25"]
    if digest(path) != entry["sha256"]:
        raise ValueError("Wrong model file")
    driver = ROOT / "build-stage2/out/screen"
    out.mkdir(exist_ok=True, parents=True)
    output = out / "model.tsv"
    inputs = out / "model.in"
    if output.exists() or inputs.exists():
        raise FileExistsError("Use a new output directory")
    with inputs.open("xb") as f:
        write([(k, [p]) for k, _, _, _, p in batch()], "lfm", f)
    env = dict(model=entry, platform=platform.platform(), binary_sha256=digest(driver),
               prompts_sha256=digest(inputs), four_cpu_threads=True, llama_cpp="b8180",
               n_ctx=2048, n_batch=256, cap=32, gpu=False, decoding='greedy',
               base=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
    (out / "model.json").write_text(json.dumps(env, indent=2)+"\n")
    with (out / "model.log").open("xb") as log:
        subprocess.run([driver, path, inputs, output, "32"], stderr=log,
                       env=dict(os.environ, OMP_NUM_THREADS="4"), check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("model", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    run(a.model, a.out)
