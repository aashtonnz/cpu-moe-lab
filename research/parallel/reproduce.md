# Reproduce the parallel writing study

[Findings](README.md) · [Plan](plan.md) · [Training prompts](training.txt) · [Test prompts](test.tsv) · [Counts](results.json)

Base revision c5fe87606898a6b782f83a9afcfa9bcdd95a00d0 on stage2-cpu-benchmark. The [training manifest](train.sha256) was recorded before collecting states. The [test manifest](lock.sha256) was recorded while training data were being generated and before test inference. The scorer, the vocabulary analysis, the viewer and the checks were built afterwards.

## Setup

Linux x86-64, AMD EPYC 9V74 cloud VM, four CPUs of quota, 16 GiB RAM limit, no GPU. The VM also handled light development work. Native CPU build of [llama.cpp b8180](https://github.com/ggml-org/llama.cpp/tree/b8180) via the repository CMake file, C++17, GCC, OpenMP, four model threads, context length 2,048, prompt batch limit 256. The application uses public inference calls without modifying the model or kernels. Python 3.12, NumPy 2.3.5 and tokenizers 0.21.4. The model is [Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a), SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`. The [shared tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) is checked by SHA-256. All the output text in this run retokenizes to exactly the recorded model IDs.

## Learning

The [collector](collect.cpp) renders each training question in Qwen chat format with an empty thinking block, resets memory and decodes greedily up to 128 tokens. It records the final 1,024-dimensional state used to choose each token after the first, excluding the stop symbol. The file starts with the dimension as a little-endian int32, followed by the question number, token ID and float32 state for each record. Training sequences omit the first token because its state belongs to prompt processing. The overlap diagnostic uses these recorded sequences.

The [fit](fit.py) uses 5,895 states from 48 completions. There are 5,751 positions with three later tokens in the same answer. Each head learns a linear map from standardised features to a vector of 384 scores by ridge regression. Each target is one-hot if present in the common vocabulary, otherwise all zero. The penalty is 0.25 times the sample count, excluding the intercept. The fit is in double precision. We fold standardisation into the weights and save float32 coefficients. The file contains 384 int32 vocabulary IDs followed by three arrays of 384 rows, each row containing 1,024 weights and an intercept. Each head independently selects its largest score. This is a small training trial with a fixed vocabulary.

## Timed run

The [launcher](launch.py) creates a fixed shuffled order for the 60 timed jobs. The [application](run.cpp) discards two warm-ups and records 15 ordinary reference completions (R) first. S is ordinary writing. L uses learned guesses. A and B draw up to three or seven tokens from R at the corresponding positions. Only A and B receive access to the reference array. No reuse of model context across requests. Single sequence, greedy, at most 128 generated tokens or a natural stop. Training, loading, reference preparation, log serialisation and transport are excluded.

Start the timer before clearing memory, formatting and tokenizing the request. Emit the first token and process it alone. Every round begins with the already confirmed next token. Process it with guesses in one causal batch, requesting outputs at every position. After each matching token, move to the next batch row. At the first mismatch, remove discarded positions from model memory. Reuse the logits and, for L, the state from the last valid row. Near the cap, leave one final position for the next confirmed token. Include conversion to bytes and stop handling. The individual component timers omit prompt processing and the first standalone decode. They are subsets of total time. The application records an in-process buffer, without measuring client streaming.

Rows in trace.tsv contain request index, method, prompt tokens, stop reason, milliseconds to first token, total milliseconds, prediction milliseconds, loop model and checking milliseconds, process high-water KiB, output bytes in hex, token IDs and events. Events record the zero-based confirmed position, consecutive guesses accepted, cumulative milliseconds and offered IDs. A round with no guesses is included in model rounds and excluded from proposal attempts. The [scorer](score.py) checks order, accepted prefixes, the first mismatch, byte reconstruction, stop type, timing and reference hints. A five-token match uses exact IDs and permits overlapping sequences. For the [additional calculation](limits92.py), work backwards over the fixed answer. Each round advances by one plus zero to three consecutive available tokens. Minimise the total remaining rounds. The initial and final positions follow the timed loop.

## Recount from the extracted study archive

Set T to the shared tokenizer above. The archive includes both the training states and the fitted weights. The original model is unnecessary for these checks. Use the archive root as the working directory. The optional browser check needs Node, Playwright and Chromium.

```sh
set -e
C=research/parallel
D=stage2-runs/parallel
T=/path/to/tokenizer.json
export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=4
sha256sum -c SHA256SUMS
sha256sum -c "$C/train.sha256"
sha256sum -c "$C/lock.sha256"
python "$C/score.py" "$D" "$T" > /tmp/measurement92.json
cmp /tmp/measurement92.json "$C/results.json"
python "$C/limits92.py" "$D" "$T" > /tmp/coverage92.json
cmp /tmp/coverage92.json "$C/coverage.json"
python "$C/checks.py" "$D" "$T"
python "$C/view.py" "$D" "$T" /tmp/view92.html
cmp /tmp/view92.html "$C/lab.html"
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" /tmp/view92.html "$C/results.json"
```

## Train and run again from the repository or archive root

Use the model file linked above, CMake, GCC and OpenMP. Use a fresh run directory. Preserve the original reference files. Floating-point results can vary between builds, so compare new outputs before using timings. The checks and interactive viewer above deliberately require the archived results.

```sh
set -e
C=research/parallel
D=rerun92
T=/path/to/tokenizer.json
M=/path/to/Qwen3-0.6B-Q8_0.gguf
export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=4
mkdir "$D"
sha256sum -c "$C/train.sha256"
sha256sum -c "$C/lock.sha256"
bash "$C/build.sh" build-stage2 collect
bash "$C/build.sh" build-stage2 run
build-stage2/out/parallel-collect "$M" "$C/training.txt" "$D/hidden.bin" > "$D/training.log" 2> "$D/collect.log"
python "$C/fit.py" "$D"
python "$C/launch.py" "$M" "$D"
python "$C/score.py" "$D" "$T" > "$D/results.json"
python "$C/limits92.py" "$D" "$T" > "$D/coverage.json"
```
