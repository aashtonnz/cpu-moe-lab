# Reproduce the reader comparison

[Study](README.md) · [Original plan](plan.md) · [Secondary diagnostics](extra.md) · [Measurements](results.json) · [Cross-check](audit.json)

The base revision was ceb31a029e068317c4654ec5ef780ae2723a4c3c on stage2-cpu-benchmark. The [manifest](lock.sha256) was written before generation and its hash recorded with the raw runs. It includes the main plan, requests, inference, grading, old helpers and model driver. Additional length-based estimates were specified after launch and before inspecting model answers. The extra last-number check was added after seeing formatting problems. The full v1 benchmark is still reserved.

## Machine and models

The run used an AMD EPYC 9V74 cloud VM with four virtual CPUs and 16 GiB of RAM, Linux, Python 3.12.14, native CPU llama.cpp b8180 and no GPU. We have no control over the VM power profile. Model files were verified by SHA-256. Both models received one user message in their own chat format. Both settings start with the same instruction about using only supplied information and saying UNKNOWN when necessary. We changed both the generation cap and the invitation to give supporting information. The comparison does not isolate the causal effect of increasing a token cap.

| Reader | GGUF file and revision |
|---|---|
| [LiquidAI LFM2.5](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/8ed288026e23958ad9dfa92d53ed773a8eee7125) | LFM2.5-1.2B-Instruct-Q4_0.gguf at 8ed288026e23958ad9dfa92d53ed773a8eee7125 |
| [Qwen3 via Unsloth](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | Qwen3-4B-Instruct-2507-Q4_K_M.gguf at a06e946bb6b655725eafa393f4a9745d460374c9 |

The models differ in training, architecture, size, tokenizer and quantisation. No claim is made about any one cause. Use the registered files under their original names. Follow upstream licences. Hashes are in [run89.py](run89.py) and the [model register](../screen/models.json).

## Requests

The [builder](requests89.py) checks the two public data hashes and excludes public items from the earlier reader study, the v1 reservation and the preceding two architecture experiments as applicable. No paired examples were sent together. References, categories, filenames and IDs do not enter the model text. We inspected source material when choosing the questions. This is a small development test with a deliberately high proportion of missing facts and traps. Public data may have appeared during training.

- **Passages** use eight different articles in [SQuAD 2.0 development data](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json). Each passage has one supported question and one officially unanswerable question. We chose eight of the first twelve distinct topics after deterministic filtering and ranking. The original answer lists have limitations. For example, the labelled spans can omit valid variants such as Islamic Republic without the leading article.
- **Notices** use eight fictional pairs. Four change the current answer and four switch from evidence to an insufficient statement. An offer does not establish payment. A request for a desk does not establish assignment.
- **Maths** uses eight short [GSM8K test](https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl) questions and changes one quantity in each. The [tests](checks89.py) recalculate the keys using separate arithmetic.
- **Operations** include four lists where mean, median and mode are all different, four calendars with a one-minute boundary or a changed day, and four known failure modes with new numbers. Those traps are deliberately similar to T-88. Treat them as regression checks, not independent evidence of their frequency. We check the actual helper operation and arguments against a reference. For reader answers only the final result can be scored. The reader has no tools of its own.

The [existing rules](../handoff/selectors88.py) process only the request text. A local observer records arguments, including a repeat parse for successful calendar queries. This overhead is included. The same decision and time are used in each comparison. No external actions, model-produced code execution, real calendars, lookups or remote inference.

## Timing and scoring

The [driver](../screen/generate.cpp) clears the context between requests. One sequence, four threads, greedy decoding, 2,048 tokens of context, 256-token batches. Each process starts with a discarded warmup. The fixed order is LFM short, Qwen short, Qwen with more room and LFM with more room. Requests within each run have the same seeded shuffle. No repeated timings, simultaneous client requests or claims of controlled CPU frequency. Other lightweight analysis occurred on this VM. Reported elapsed time adds observed local decisions and necessary model calls, from tokenization through stop. It excludes model loading, file preparation, formatting the prompt, transport, analysis and eight extra reader calls in each setting that bypass helpers for diagnosis. These timings cover this machine and this mix only.

A [grader](grade89.py) accepts the final nonempty line of a normally completed response. We strip outer whitespace, one optional answer label, outer asterisks and a terminal period, and fold case. Numeric equality applies to maths, including correctly grouped commas. A helper must also use the intended inputs and operation. A cutoff, timeout or empty answer is incomplete. WRONG means a completed incorrect answer other than UNKNOWN. An unnecessary refusal is an UNKNOWN reply where an answer was available. Correct refusals count as successes. Strict whole-reply scores additionally require exact text after outer whitespace trimming, without case or number normalisation. Neither score validates optional explanations.

[Scoring code](score89.py) resamples paired changes 10,000 times within each model-only category with seed 891. These 95% percentile intervals reflect variation among these examples, excluding timing noise, model selection and distribution changes. The [second tally](audit89.py) joins raw outputs separately, reuses the frozen answer comparator and adds model-call times before and after the first token. Time through the first token includes prompt reading and the initial output decision. It is not pure prompt processing. The exploratory final-number check also counts a normal maths answer if its last written number matches. This can reward a coincidental number. It does not change the official scores.

## Commands

Run at the repository or archive root with NumPy installed. Save the two public downloads as squad and gsm under the directory named by S. The archive contains the measured response streams and metadata. The main results can be rebuilt from these without downloading model weights.

```sh
set -e
C=research/readers
D=stage2-runs/readers
S=/path/to/public-data
export PYTHONPATH=research/readers:research/handoff:research/review:memory/meetings:research/screen
sha256sum -c "$C/lock.sha256"
sha256sum -c "$D/extra.sha256"
python "$C/score89.py" "$S" "$D" > /tmp/reader-results.json
cmp /tmp/reader-results.json "$C/results.json"
python "$C/audit89.py" "$S" "$D" "$C/results.json" > /tmp/reader-audit.json
cmp /tmp/reader-audit.json "$C/audit.json"
python "$C/checks89.py" "$S" "$D"
python "$C/view89.py" "$S" "$D" /tmp/reader-lab.html
cmp /tmp/reader-lab.html "$C/lab.html"
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" /tmp/reader-lab.html "$C/results.json"
```

The final line needs Chromium, Node and Playwright. For a new measurement use the same paths and Python environment. Building requires CMake, GCC and OpenMP. Use a new output directory and point M to the directory containing both model files. Answers and elapsed times can vary across machines.

```sh
M=/path/to/models
D=rerun89
bash research/screen/build.sh
python "$C/run89.py" "$S" "$M" "$D"
python "$C/score89.py" "$S" "$D" > "$D/results.json"
python "$C/audit89.py" "$S" "$D" "$D/results.json" > "$D/audit.json"
python "$C/view89.py" "$S" "$D" "$D/lab.html"
```

## Optional input overlap check

After seeing the timing split we counted identical leading tokens on the 48 short Qwen requests. The [counter](overlap89.py) uses the [b8180 Linux x64 release](https://github.com/ggml-org/llama.cpp/releases/tag/b8180) tokenizer. It rebuilds each rendered prompt, separates chats with a special token and verifies every individual length against the main trace. No model weights enter the timing of this check. B is the extracted directory containing llama-tokenize and its libraries.

```sh
python "$C/overlap89.py" "$S" "$D" "$M" "$B" > /tmp/reader-overlap.json
cmp /tmp/reader-overlap.json "$C/overlap.json"
```

The count assumes that requests can be grouped by pair. One case keeps only the leading tokens shared across every request after paying for them once. A second also keeps any longer match between the first and second request of each pair. Perfect retention uses the longest match with any previous request in that grouped order. Never count a token beyond the first difference. These are opportunities to avoid repeated input processing. Neither latency nor correctness with a cache is measured in this diagnostic.
