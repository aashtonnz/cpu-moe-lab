# Reproduce the arithmetic study

[Report](README.md) · [Plan](plan.md) · [Question pairs](cases.tsv) · [Review approach](review.md) · [Unique answers graded](review.tsv) · [Wording check](extra.md)

Base commit 3ad231385838989ab18c485d6297357027917cc6 on stage2-cpu-benchmark. The [engine manifest](engine.sha256) fixed the CPU helper and application before the test cases were written. The [main manifest](lock.sha256) fixed the cases, scoring plan and launcher before inference. The experimenter knew how the helper worked when designing the test. The [extra manifest](extra.lock) was recorded during the main trial, after seeing repeated option lists and before the separate wording run. Analysis scripts, browser checks and reporting came later.

## Setup

Linux x86-64 on an AMD EPYC 9V74 cloud VM with a four-CPU quota, 16 GiB memory limit and no GPU. Background development work on the same VM. CMake, GCC, OpenMP, native llama.cpp b8180 CPU build. Four threads, single sequence, fresh context per request, 2,048 context limit and prompt batch limit 256. Python 3.12 and tokenizers 0.21.4. Both model files are checked by SHA-256 in the [launcher](launch94.py).

- [LiquidAI LFM2.5-1.2B-Instruct Q4_0](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/8ed288026e23958ad9dfa92d53ed773a8eee7125) at 8ed288026e23958ad9dfa92d53ed773a8eee7125. Use LFM2.5-1.2B-Instruct-Q4_0.gguf.
- [Unsloth Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) at a06e946bb6b655725eafa393f4a9745d460374c9. Use Qwen3-4B-Instruct-2507-Q4_K_M.gguf.
- Download the [common tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) to T. The scorer checks its digest and verifies the visible text round trip. Native tokens differ between the two models.

## Data flow and timing

[Job preparation](jobs94.py) expands the two alternatives in each question. No test label, supplied evidence, grading rubric or pair metadata goes to the live methods. Direct methods S and B see the same question and instructions with their own chat format. A runs the [arithmetic helper](quantities.py) on the question text and appends its output if nonempty. Three diagnostic methods supply the correct conclusion (D), a hand-written calculation or missing fact (G), or the note belonging to the other variant (X). Some notes contain decisive facts. Supplied inputs cannot count towards real performance. X often changes a quantity as well as the implied decision. It is a test of conflicting context.

The helper uses bounded regular expressions and decimal arithmetic. It recognises dollar amounts, measurements and times, normalises units and multiplies simple quantity phrases. For three quantities sharing a dimension, it adds the two smallest and offers the largest for comparison. For two clock readings it computes the same-day gap. It can decline to provide a note. It never chooses the final conclusion and does not know semantic roles. Wrong relationships can survive correct arithmetic. Cases are indexed from zero. The relevance classification in the plan was made after seeing the notes and before seeing replies.

The [C++ program](write.cpp) loads both models and waits on a local pipe. Each request is processed from a clean model context. The common instruction asks for an explanation before the conclusion, with no forced token. The application emits greedy tokens up to a natural stop or 96 native tokens. Neither the inputs nor replies are executed. Main jobs run in fixed shuffled order after one discarded warmup per model. [Extra jobs](extra94.py) run separately with a changed instruction and a fresh order. Only the small model is used for the latter after one discarded warmup.

Python measures from just before preparing a request through receipt of the entire C++ result line, including any extraction, rendering, pipes, tokenization, model work, text conversion and event serialization. Excludes loading, warmups, selecting the next test job, preparing privileged notes, saving logs and grading. The inner C++ clock measures model work through answer preparation. Event times describe internal token completion. The Python client receives the whole line together. Pooled visible rates count every final token including failures and include all prompt time. They cannot establish sustained streaming.

The trace JSONL stores an opaque job tag, supplied or computed note, SHA-256 of prompt bytes, setup and total nanoseconds and a raw tab-delimited line. That line contains the tag, prompt token count, stop type, internal elapsed milliseconds, peak process KiB, answer bytes in hexadecimal and comma-separated events with native token ID, cumulative byte count and milliseconds. The [scorer](score94.py) rebuilds all inputs, checks order and timing, applies one review per question and output hash and recounts the metrics. Primary success is full answers and pairs, with all failures charged. The additional [wording trial](plain.json) reuses the same grading where output bytes match. It cannot validate a new policy on unseen tasks.

## Recount the supplied archive

Use the extracted archive root. No model weights are needed for this step. The last command is optional and requires Node, Playwright and Chromium.

```sh
set -e
C=research/workpad
D=stage2-runs/workpad
T=/path/to/tokenizer.json
sha256sum -c SHA256SUMS
sha256sum -c "$C/engine.sha256"
sha256sum -c "$C/lock.sha256"
sha256sum -c "$C/extra.lock"
python "$C/score94.py" "$D" "$T" /tmp/recount94
cmp /tmp/recount94/results.json "$C/results.json"
cmp /tmp/recount94/plain.json "$C/plain.json"
python "$C/checks94.py" "$D" "$T"
python "$C/view94.py" /tmp/arithmetic94.html
cmp /tmp/arithmetic94.html "$C/lab.html"
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" /tmp/arithmetic94.html "$C/results.json" "$C/plain.json"
```

## Rerun the models from the archive or checkout

Use the exact two model filenames above in M and a fresh output directory D. The review file is tied to the question and exact output bytes. If a different build gives different answers, review new unique outputs by the same criteria before scoring. Combine both runs in one review file with a single entry per distinct key. The viewer uses the archived results unless those files are replaced.

```sh
set -e
C=research/workpad
D=rerun94
M=/path/to/models
T=/path/to/tokenizer.json
export OMP_NUM_THREADS=4
bash "$C/build.sh"
python "$C/launch94.py" "$M" "$D"
python "$C/extra94.py" "$M" "$D"
python "$C/blind94.py" "$D" > "$D/review.txt"
python "$C/blind94.py" "$D/plain" >> "$D/review.txt"
python "$C/score94.py" "$D" "$T" "$D/scores" /path/to/review.tsv
```
