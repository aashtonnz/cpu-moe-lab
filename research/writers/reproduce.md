# Reproduce the planner and writer trial

[Report](README.md) · [Inputs and answer keys](tasks.json) · [Plan](plan.md) · [Manifest](lock.sha256) · [Judgements](review.tsv) · [Live plans](plans.tsv) · [Results](results.json)

Based on commit 5482e5306f6ea3b81beb08da3632d787ab0c2368. The model wrapper, build, launcher, plan and writing requests were hashed before the evaluation run. A separate smoke test used a greeting. Analysis scripts, review and viewer came later. The companion archive includes the measured byte streams, native token IDs and client arrival times. All weights and the common tokenizer are separate downloads.

## Hardware and models

One AMD EPYC 9V74 Linux cloud VM, four CPUs of quota, 16 GiB RAM limit, no accelerator. Four inference threads, one sequence, 2,048-token context, 256-token prompt batches, native llama.cpp b8180 from the pinned CMake archive. C++17, GCC and OpenMP. Python 3.12.14 and tokenizers 0.21.4. Light development on this VM. No power or thermal controls. One run per case and method.

| Model | Revision |
|---|---|
| [SmolLM2 135M Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c) | 09816acd5d99df7be770d85ea30822623dab342c |
| [LFM2.5 350M QAD Q4_0](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/tree/657e078c94084481950a2d555a941481f715536b) | 657e078c94084481950a2d555a941481f715536b |
| [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | a06e946bb6b655725eafa393f4a9745d460374c9 |
| [Common tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) | 0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe |

The [launcher](launch98.py) verifies the downloaded models by SHA-256. All three stay resident. Each model receives one warmup. All 42 jobs run one at a time in a common seeded shuffle. Clear memory on each invocation including a transition from planner to writer. Use greedy decisions through natural end, 384 decisions for the message or 96 for a plan. No retry for an invalid plan. Smol receives its default system message. Liquid uses its beginning-of-sequence token. All three use the chat start and end markers from the model files.

## What the writer receives

In the direct condition, the writer sees the brief, writing constraints and original facts. With a supplied plan the brief and constraints are identical, but an analyst-written record replaces the original facts. These plans contain conclusions and are ineligible for system claims. In the live condition Qwen sees the brief, planning instructions and original facts. Only the resulting record accompanies the brief and writing constraints to the writer. No access to supplied records, answer keys or previous responses. A new Qwen call is made for each live attempt, even when it gives the same text. Generated text stays inside the evaluation. No model-generated commands are executed.

## Replay the recorded experiment

Run from the extracted archive root. A checkout alone contains summaries, replies and code. The package adds the raw traces.

```sh
C=research/writers
D=stage2-runs/writers
python -m pip install tokenizers==0.21.4
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o reference.json
sha256sum -c SHA256SUMS
sha256sum -c "$C/lock.sha256"
python "$C/score98.py" "$D"
python "$C/score98.py" "$D" plans
python "$C/score98.py" "$D" reference.json > recount.json
cmp recount.json "$C/results.json"
python "$C/checks98.py" "$D" reference.json
python "$C/view98.py" recount.json replay.html
cmp replay.html "$C/lab.html"
# Optional with Chromium, Node and Playwright
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

## Run new inference

Start from the archive or project root. Check the applicable model terms first. Use CMake 3.20 or newer, GCC and curl. The three model files take about 2.83 GB combined. The build requires additional space.

```sh
C=research/writers
bash "$C/build.sh"
PYTHONPATH="$C" python - <<'PY'
from launch98 import Path,MODELS,sha
import subprocess
folder=Path('weights')
folder.mkdir(exist_ok=True)
for repo,revision,name,digest in MODELS.values():
    p=folder/name
    if not p.exists():
        subprocess.run(['curl','-fsSL','--retry','2',f'https://huggingface.co/{repo}/resolve/{revision}/{name}','-o',p],check=True)
    assert sha(p)==digest
PY
python "$C/launch98.py" weights new-writer-run
python "$C/score98.py" new-writer-run
python "$C/score98.py" new-writer-run plans
```

Review the distinct messages by opaque key before inspecting method identities. In a working copy, prepare review.tsv and plans.tsv with one tab-separated line per key, the verdict and a short explanation. The labels ok, facts, prose and both mean no substantive issue, incorrect or missing facts, failure of the writing itself, or both kinds of failure. Use the separate plan review to check facts and the proposed action. Score with the reference tokenizer. Checks comparing to the archived results are for the original run. New timing and output can vary.

## Accounting

The [CPU application](write.cpp) flushes each token as an ID and hex bytes. The client records elapsed nanoseconds on receipt of each line, before parsing. The user-visible output starts at the first complete non-whitespace character. The elapsed clock starts before building the request, includes planning and both directions of transport, and ends with the stop line. It excludes disk logging, display, model load and warmup. Report load time separately. Each trace line contains the optional planning call and the response. Both calls use the same clock. Within a call, events are triples of token ID, cumulative byte count and elapsed nanoseconds. Each call logs input length and hash, output bytes, stop condition, finish time and process peak KiB so far.

The [scorer](score98.py) reconstructs every prompt and response. It inverts the common byte-level vocabulary and asserts that all reference tokens concatenate to the exact original bytes. Assign each token to the delivery containing its final byte. Combine simultaneous arrivals and count leading whitespace in the first visible delivery. Include pauses through termination. Do not credit hidden plan text. Raw streaming divides all tokens after the first burst by the time after that burst. Overall divides all visible tokens by total request time. The summary includes both pooled and per-message measures. Credit requires a passing reply, at most eight reference tokens per burst, no gap over 250 milliseconds after first text, and more than one delivery. The joint count additionally requires at least 100 credited tokens/s and at most two seconds to first text on that request. With six cases the nearest-rank tenth and 95th percentiles are the minimum and maximum.

Count words by splitting on whitespace. Count repetition as the number of four-word windows after the first occurrence of each lowercased sequence, ignoring punctuation. Repetition counts are descriptive. A reviewer judges whether repetition impairs the message. The viewer trims outer whitespace only for display.
