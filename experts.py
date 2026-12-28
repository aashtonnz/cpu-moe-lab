"""Compare Qwen3 IQ3_XS with 8, 6 and 4 routed experts. Linux, GNU ld and OpenMP."""
import argparse
import json
import os
import subprocess
from pathlib import Path

from stage2 import ROOT, BUILD, MODELS, build, prepare, digest, host_info

ARMS = (8, 6, 4)
FIXTURE = json.loads((ROOT / "experiments/replay.json").read_text())
# Each tuple holds the group, question and expected answer. Only the question goes to the model.
QUESTIONS = {
    "fence": ("math", "Alice, Bob and Charlie can paint a fence alone in 6, 4 and 12 hours respectively. How many hours together? Reply with just the number.", "2"),
    "train": ("math", "A train goes 120 km at 60 km/h then returns 120 km at 40 km/h. Average speed in km/h? Reply with just the number.", "48"),
    "count": ("math", "How many times does the digit 7 appear when writing the integers 1 through 100 inclusive? Reply with just the number.", "20"),
    "seats": ("logic", "Ada, Ben, Cam and Di occupy seats 1 to 4. Di sits in 4. Ada is not in 1 or 4. Ben sits immediately left of Cam. Who is in 3? Reply with one name.", "Ada"),
    "order": ("logic", "Lee is taller than Jo but shorter than Ari. Pat is shorter than Jo. Who is second shortest? Reply with one name.", "Jo"),
    "day": ("logic", "Today is Thursday. What weekday will it be 17 days from today? Reply with one word.", "Sunday"),
    "sort": ("data", "Return only a JSON array of these integers in ascending order, preserving duplicates: 9, -3, 9, 0, 2.", [-3, 0, 2, 9, 9]),
    "object": ("data", "Mia bought 3 apples and ate one. Return only a JSON object with keys name and remaining. Use an integer for remaining.", {"name": "Mia", "remaining": 2}),
    "filter": ("data", "Return only a JSON array of the prime numbers from this list, in order: 1, 2, 9, 11, 15, 17.", [2, 11, 17]),
}


def schedule():
    for arm in ARMS:
        yield "warmup", 0, "warmup", arm, "Name a planet.", [11, 22, 33]
    for rep in range(3):
        for index, (name, item) in enumerate(FIXTURE.items()):
            for j in range(3):
                yield "replay", rep+1, name, ARMS[(index+rep+j) % 3], item["prompt"], item["tokens"][:-1]
    for index, (name, (_, question, _)) in enumerate(QUESTIONS.items()):
        for j in range(3):
            yield "answer", 1, name, ARMS[(index+j) % 3], question, []


def run(folder, exe, model):
    sources = ("experts.py", "experiments/experts.cpp", "experiments/experts.sh",
               "experiments/replay.json", "bench/model.hpp", "bench/CMakeLists.txt")
    info = dict(host=host_info(), gpu="none", threads=4, models=[MODELS[0]], llama_cpp="b8180",
                context=2048, replay_tokens=25, answer_limit=32, experts=ARMS, questions=QUESTIONS,
                executable_sha256=digest(exe), source_sha256={p: digest(ROOT / p) for p in sources})
    with (folder / "run.json").open("x") as f:
        json.dump(info, f, indent=2)
    with (folder / "trials.jsonl").open("x") as f, subprocess.Popen(
            [exe, model], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            env=dict(os.environ, OMP_NUM_THREADS="4")) as proc:
        try:
            for mode, rep, name, arm, prompt, ids in schedule():
                limit = len(ids)+1 if ids else info["answer_limit"]
                proc.stdin.write(f"{arm} {limit} {prompt}\t" + " ".join(map(str, ids)) + "\n")
                proc.stdin.flush()
                fields = proc.stdout.readline().rstrip("\n").split("\t")
                if len(fields) != 8 or int(fields[0]) != arm:
                    raise RuntimeError(f"Unexpected reply for {mode} {name} {arm}: {fields}")
                _, first, decode, reason, expert, shared, tokens, text = fields
                if mode == "warmup":
                    continue
                row = dict(mode=mode, repeat=rep, name=name, experts=arm, first_ms=float(first),
                           decode_ms=float(decode), stop=reason, expert_bytes=int(expert),
                           shared_bytes=int(shared), ids=list(map(int, tokens.split())),
                           response=bytes.fromhex(text).decode("utf8", errors="replace"))
                print(json.dumps(row), file=f, flush=True)
                print(mode, rep, name, arm, reason, round(float(decode)), flush=True)
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Expert benchmark failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=False)
    target = prepare(ROOT / "models", MODELS[0], args.download)
    build()
    subprocess.run(["bash", ROOT / "experiments/experts.sh"], check=True)
    run(args.folder, BUILD / "out/experts", target)
