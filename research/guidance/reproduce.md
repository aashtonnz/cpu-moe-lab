# Reproduce Trial 106

[Report](README.md) · [Budget](budget.md) · [Plan](plan.md) · [Rubric](grade.md) · [Tasks](tasks.json) · [Ratings](review.tsv) · [Timings](recorded/live.jsonl) · [Run metadata](recorded/meta.json)

## Inspect from the repository or the archive

Start from the project or archive root, with Python 3.12, assertions enabled and unmodified line endings. The interactive HTML can also be opened directly offline.

```sh
C=research/guidance
python "$C/saved106.py"
python "$C/view106.py" "$C" replay.html
cmp replay.html "$C/lab.html"
# Optional with Chromium and Node with Playwright
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html "$C/results.json"
```

This checks the text, rating keys, timing totals, saved counts and manifests. It relies on the archived token counts. The numerical replay below also rebuilds those counts and runs the recurrent network again.

## Versions

Base revision b16ae75593b0ab858a6dae27489fb5b4c3f669b4. Linux x86-64, AMD EPYC 9V74 cloud VM, four CPU quota, 16 GiB memory limit. Native CPU build of [llama.cpp b8180](https://github.com/ggml-org/llama.cpp/tree/b8180), pinned by [CMake](../../bench/CMakeLists.txt), GCC C++17, OpenMP, four threads for the guide, one PyTorch thread. No GPU or kernel modifications. The VM also handled light development work. No frequency or cooling controls.

[Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) from Qwen, revision 23749fefcc72300e3a2ad315e1317431b06b590a under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). The weights and [Qwen3 30B A3B reference tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/tree/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe) are separate downloads. SHA-256 digests are checked in code. The run reused T-92's 48 completions and final states from [these prompts](../parallel/training.txt), generated using Qwen3 0.6B. No test data were used for fitting.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
C=research/guidance
D=stage2-runs/guidance
H=stage2-runs/parallel/hidden.bin
R=reference.json
M=Qwen3-0.6B-Q8_0.gguf
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install numpy==2.3.5 tokenizers==0.21.4 safetensors==0.8.0
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o "$R"
```

## Numerical replay from the extracted archive

The archive includes the training states, recurrent weights and evaluation states. No Qwen model is needed here. The training-only comparison takes every tenth valid training window, starting with the first. It was added for diagnosis during inference. Complete-cycle rates are a separate calculation added after reviewing the results. Floating point outputs can differ across builds. Exact comparisons below use the recorded software and CPU.

```sh
sha256sum -c SHA256SUMS
python "$C/probe106.py" "$D" "$H" > new-probe.json
cmp new-probe.json "$C/probe.json"
python "$C/cycles106.py" "$D" "$R" > new-cycles.json
cmp new-cycles.json "$C/cycles.json"
python "$C/score106.py" "$D" "$R" "$H" > new-results.json
cmp new-results.json "$C/results.json"
python "$C/check106.py" "$D" "$R" "$H"
```

## Fresh experiment

Use a fresh copy to keep the original manifests, reviews and results intact. The following assumes an empty run directory, the variables above and a matching T-92 hidden.bin. To regenerate that file from GitHub, use the optional collector below. It checks the original training manifest and uses greedy decoding. CPU differences can change the states or token choices. A different training file needs its own digest in cpu106.py and a new experiment identity.

```sh
curl -fLsS https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf -o "$M"
if ! test -f "$H"; then
  mkdir -p stage2-runs/parallel
  sha256sum -c research/parallel/train.sha256
  bash research/parallel/build.sh build-stage2 collect
  build-stage2/out/parallel-collect "$M" research/parallel/training.txt "$H"
fi
bash "$C/build.sh"
# Use an unused directory for this run.
D=stage2-runs/new106
mkdir -p "$D"
sha256sum "$C"/{budget.md,build.sh,guide.cpp,cpu106.py} research/parallel/{fit.py,train.sha256} > "$C/budget.sha256"
python "$C/cpu106.py" "$M" "$H" "$D"
sha256sum "$C"/{plan.md,learn106.py,budget.sha256} "$D/sweep.json" > "$C/train.sha256"
python "$C/learn106.py" "$H" "$R" "$D"
sha256sum "$C"/{train.sha256,grade.md,live106.py} research/writers/{score98,launch98}.py "$D/fit.json" > "$C/design.sha256"
sha256sum "$C"/{design.sha256,tasks.json} > "$C/lock.sha256"
python "$C/live106.py" "$M" "$H" "$R" "$D"
python "$C/score106.py" "$D" "$R"
```

Before reading method labels, grade distinct visible messages using the [rubric](grade.md). Replace review.tsv in the fresh copy, one line per key, three tab-separated fields with no header. Use the key, 1 for acceptable content or 0 for a miss, then a short explanation. Each pair uses consecutive zero-based case numbers. The output limit and stop rules are separate. Regenerate summaries.

```sh
sha256sum "$C/review.tsv" > "$C/review.sha256"
python "$C/probe106.py" "$D" "$H" > "$D/probe.json"
python "$C/cycles106.py" "$D" "$R" > "$D/cycles.json"
python "$C/score106.py" "$D" "$R" "$H" > "$D/results.json"
```

The viewer, archived assertions and accompanying narrative are specific to this recorded run with K=16. If a new timing sweep selects a different interval, use its JSON results directly and report the new interval. The original offline checks remain with the original archive.

## Procedure and audit trail

The [budget manifest](budget.sha256) preceded the sweep. The [training manifest](train.sha256) preceded fitting. The [design](design.sha256) was frozen before writing the requests and the [task manifest](lock.sha256) before inference. [Score and probe scripts](analysis.sha256) were fixed during the run before review. [Ratings](review.sha256) were hashed before looking at the labelled results. These are local integrity records. The grader authored the cases. Some methods are apparent from style.

The [writer](learn106.py) uses all complete windows within individual training replies, omitting the initial prompt token prediction as in T-92. It standardizes the state over training positions, clips it at six standard deviations and sets it to zero for 30% of training windows. A learned linear map followed by tanh initializes a 128-unit GRU with 64-dimensional token embeddings. It predicts one of 1,339 training tokens. Unknown inputs use a fixed zero embedding. Incomplete single-token UTF-8 pieces are excluded. Unknown targets are ignored in training and counted as misses at test. Twelve shuffled passes with seed 10611, batches of 128, AdamW learning rate 0.003 and gradient norm limit 1. Repeating training with the same recorded sweep and training states produced byte-identical writer weights. Training loss in [fit.json](recorded/fit.json) averages batch losses within each epoch.

The [application](live106.py) holds both models in memory, resets the guide for each prompt, uses Qwen chat with an empty thinking block and decodes greedily. The [CPU server](guide.cpp) uses a 2,048-token context and 256-token batch limit. Embedding mode requests states from llama.cpp and returns the last vector. Ordinary Qwen runs with embeddings disabled. No future tokens enter the guide. In the unrelated-state condition the replacement is selected deterministically using the request index and block position. Qwen still reads its own rollout. Two warmups, shuffled order with seed 10612, one live attempt per case and method. Cases were supplied as plain text strings with no keys.

Live time includes chat formatting, context reset, tokenization, prompt processing, all local model calls, transport, writing to a byte buffer and completion. It excludes reading the task file, joining the three request fields, model loading, warmup, log serialization and offline analysis. Each event records the token ID, cumulative bytes and nanoseconds since request start. Each guide call records previous output length, input count, total context length, chosen ID or -1 for stop, start and end nanoseconds and server peak KiB. [Scoring](score106.py) uses [the shared byte alignment](../writers/score98.py), assigns visible tokens to their final byte and counts leading spaces with the first visible text. Invalid UTF-8 would fail. All 40 streams were valid. A stream needs later tokens, deliveries no larger than eight tokens and gaps no longer than 250 ms through completion. Use nearest-rank percentiles with failures at zero. No pacing or artificial burst splitting.

The [probe](probe106.py) processes the direct answers only after timing. Before each starting token it records a vector using just the prompt and previous direct tokens. It scores the following 15 targets with the same starting token across controls. The loss is mean natural-log loss over known targets. Offset one means the prediction immediately after that first token. For the [cycle check](cycles106.py), include only intervals ending at the next visible Qwen token. This uses native IDs. In the guided condition all eight sequences retokenized identically with the reference tokenizer.
