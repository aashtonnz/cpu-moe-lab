# Reproduce the single-bit transfer trial

[Report](README.md) · [Plan](plan.md) · [Training prompts](train.tsv) · [Held-out prompts and criteria](test.tsv) · [Review notes](decisions.tsv) · [Scores](results.json)

Base revision 2040f76c529e28d1ef4ca69e8e46c1cf1e140f15 on stage2-cpu-benchmark. The [training manifest](train.sha256) fixes the examples and state collection before collection. The [test manifest](lock.sha256) includes the training manifest and fixes fitting, test examples, design, runner and launch order before testing. The review, analysis scripts and viewer came later.

## Models and hardware

Four CPU threads on a Linux AMD EPYC 9V74 cloud VM with four CPUs of quota and 16 GiB RAM limit. No GPU. The VM also handled light development work. Native C++17 build of llama.cpp b8180 via the repository CMake file, GCC and OpenMP. Both models were resident throughout. Single sequence, 2,048-token context, maximum prompt batch 256. Python 3.12, NumPy 2.3.5 and tokenizers 0.21.4.

- [Unsloth Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9), SHA-256 `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`.
- [Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a), SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`.
- [Common tokenizer for visible output](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json). The scorer verifies its SHA-256 and checks the recorded token IDs against the output bytes.

## One reading and a forced opening

[Data preparation](data93.py) expands the two alternatives between braces in each line. A first field of Y means the first variant is yes. The other variant has the opposite label. Neither the labels nor grading instructions are included in the model prompts. The C++ [prompt function](base.hpp) adds identical instructions to all methods. The smaller checkpoint gets an empty thinking block. Both see a Decision cue. The colon ending the cue is processed by itself to extract the last hidden state and scores without collecting all the preceding states. This is one causal reading, split into two calls. No tokens of an answer are read by the large model before sending the decision.

[Collection](collect.cpp) records 48 training examples in pair order. Per row, save the large model's score for Yes minus its score for No as a little-endian float64, then its 2,560 float32 state entries, then the corresponding float64 score and 1,024 float32 entries for the small model. The [fit](fit.py) uses only the hidden states and the signed training labels. Centre and scale features with a 0.000001 floor on standard deviation. Centre the labels. For each model solve ridge regression in the dual, adding 0.1 times the hidden width to the diagonal of the Gram matrix. Convert the fit to weights on unscaled features and an intercept. Store the big vector followed by the small vector as float64, each with its intercept last.

The [live runner](run.cpp) resets each context before use. After prefill, S and B choose the larger of the two scores for the first token, W and L use the sign of the linear prediction on the smaller and larger states respectively. Ties give No. Yes is token 7414 and No is 2308, both include a leading space. The decision token starts the visible answer. The writer receives this token in context, then makes unconstrained greedy choices for the remaining tokens until a natural end or 64 generated tokens in total. It never sees the answer key. It can contradict the forced opening. All models use this same restricted opening and all extract states, including the controls. There is no unconstrained chat baseline.

The [launcher](launch.py) schedules four discarded warm-ups and 96 shuffled live jobs. Each L request pays for sequential prefill by both models. Timings start before formatting and clearing the context and finish after the last piece or end symbol. They include projection and converting tokens to bytes, excluding model loading, training, disk writes, post-run evaluation and transport. First token time records the initial choice in memory. Descriptive generation rates pool visible tokens after the initial choice and divide by pooled time from first token to finish. No client event times or sustained performance claim.

## Intervention and grading

A separate 48 jobs generate both continuations from the small writer for every prompt. No answer labels are given to this stage. Y and N deliberately select the two possible opening tokens. The [scorer](score93.py) requires the observed S, W and L continuations to match the same branch token for token, including the stop reason and bytes. X substitutes the bit learned on the other member of the pair. F substitutes the large model's native first decision. C selects the correct opening from the rubric after generation. C is the most full answers possible by changing that one bit while keeping these exact deterministic continuations. All three controls are untimed replays.

The [review tool](blind.py) groups identical replies per question. Its identifiers are hashes of the zero-based question index and exact answer bytes. The same analyst who wrote the study reviewed distinct answers in batches while later jobs ran, with method, timing, score, signal and stop labels hidden. Wording may reveal a model. The reviewer could see the question and the rubric. A restatement of the requested conclusion without the deciding fact was insufficient. A reply that contradicts its initial decision also fails. The scorer independently rejects cutoffs and wrong choices. One reviewer and small related tasks limit generalisation. The test is held out from training these readouts. We cannot establish the original models' pretraining exposure.

Each trace row records question index, method, large and small prompt lengths, decision score, time after the large reading if present, time after all reading, first token time, total time, stop type, process peak KiB, output bytes in hex and native token IDs. Times are cumulative milliseconds. The archive includes the training states and the L states in run order, including the warm-up. The scorer independently checks the fitted and native scores against those recorded states.

## Sensitivity to judgement

An [exploratory analysis](sensitivity.py) added during review flips each distinct reasoning judgement once, affecting every method that produced that same answer for that question. It also removes the explanation test entirely while keeping the stop rule and opening decision. Neither changes the planned thresholds. This checks the dependence of the decision on scoring, without estimating agreement between reviewers.

## Replay from the archive root

Set T to the downloaded common tokenizer. No model checkpoint is needed to refit the projections, recount the scores or regenerate the viewer. Use a fresh output folder. The last optional command uses Node, Playwright and Chromium.

```sh
set -e
C=research/transfer
D=stage2-runs/transfer
T=/path/to/tokenizer.json
export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=4
sha256sum -c SHA256SUMS
sha256sum -c "$C/train.sha256"
sha256sum -c "$C/lock.sha256"
mkdir refit93
cp "$D/states.bin" "$D/train.in" refit93/
python "$C/fit.py" refit93
cmp refit93/readout.bin "$D/readout.bin"
python "$C/score93.py" "$D" "$T" > /tmp/transfer93.json
cmp /tmp/transfer93.json "$C/results.json"
python "$C/sensitivity.py" "$D" "$T" > /tmp/sensitivity93.json
cmp /tmp/sensitivity93.json "$C/sensitivity.json"
python "$C/checks93.py" "$D" "$T"
python "$C/view.py" /tmp/view93.html
cmp /tmp/view93.html "$C/lab.html"
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" /tmp/view93.html "$C/results.json"
```

## Generate new measurements from the archive or repository

Use the model files above, CMake, GCC and OpenMP. Floating-point scores and continuations may change across builds. The review file must cover exactly the new responses. Review changed replies before scoring. The regression tests and viewer above are for the archived results.

```sh
set -e
C=research/transfer
D=rerun93
B=/path/to/Qwen3-4B-Instruct-2507-Q4_K_M.gguf
S=/path/to/Qwen3-0.6B-Q8_0.gguf
T=/path/to/tokenizer.json
export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=4
mkdir "$D"
bash "$C/build.sh" build-stage2 collect
bash "$C/build.sh" build-stage2 run
python "$C/data93.py" > "$D/train.in"
build-stage2/out/transfer-collect "$B" "$S" "$D/train.in" "$D/states.bin" > "$D/train.log" 2> "$D/collector.log"
python "$C/launch.py" "$B" "$S" "$D"
python "$C/blind.py" "$D" > "$D/review.txt"
python "$C/score93.py" "$D" "$T" /path/to/decisions.tsv > "$D/results.json"
```

## Additional calculation after grading

The [routing calculation](routing.py) uses the measured time and full-answer grade of every live call. For each successive request, keep the smallest cumulative time for every attainable count of accepted answers. Try each allowed method once for the new request. The [output](routing.json) lists the resulting exact counts and the chosen method letters in test-file order. This uses knowledge of grading and elapsed times in advance, including run-to-run noise. It charges one call per request with no routing or inspection cost. It cannot describe a real assistant’s speed. It does not constrain which pairs succeed.

```sh
python "$C/routing.py" "$C/results.json" > /tmp/routing93.json
cmp /tmp/routing93.json "$C/routing.json"
```
