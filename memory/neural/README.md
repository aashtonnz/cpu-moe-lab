# Can a small CPU model read a change of plan?

**Yes, for some short instructions.** A neural reader and a rule engine answered 22 of 32 routing questions correctly. The earlier hand-written reader and the same engine answered 14. The neural reader asked for clarification on the other ten. A decision took about half a millisecond on one cloud CPU thread.

Imagine that posters go to Turin, everything else goes to Milan, and you later cancel the posters rule. The new reader understood “Please cancel the routing rule for posters.” The engine then chose Milan and kept a separate rule for banners going to Genoa. The earlier reader asked for clarification on both questions.

This is a narrow simulated task. The system cannot write a reply, carry out a delivery or handle arbitrary conversation. The result says nothing yet about sustaining 100 generated tokens per second on a laptop.

## What changed

The network reads one sentence at a time. It predicts the kind of instruction and marks words for the category, destination, day and any excluded category. The software copies those words from the sentence and keeps their positions. Hand-written checks can reject the whole request. The [existing engine](../engine.py) applies the resulting rules in order, including cancellations, temporary changes and priority. The neural reader never generates a destination from scratch.

UNKNOWN means the accepted rules give no unique answer. CLARIFY means the system refused to interpret the request. A clarification counts as a miss on every ordinary question. The test also includes separate cases where asking for clarification is required.

## Measured results

Two independent AI reviewers wrote different sets before seeing the implementations. Each pair changes something that should change the answer. A pair earns credit only if both answers are correct. Each version and its thresholds were frozen before opening its own set. These small, constructed examples give limited evidence about everyday language.

**First test.** On [36 questions](independent.json), the original neural reader got 16 right and completed 8 of 18 pairs. The grammar got 18 right and completed 9 pairs. Trying the neural reader when the grammar declined gave 20 correct and 10 pairs. All three rejected 12 of 12 controls and named no wrong destination. The neural reader missed the [original target](plan.md). See the [first scores](first-summary.json).

**Second test.** After examining the first failures, we generated broader training examples and ran a [second comparison](second-plan.md) on [32 new questions](second.json). Every method below saw the same inputs. All correct decisions also matched the expected records, supporting instructions and applicable priority rule. Feeding the supplied records directly to the engine reproduced all 32 expected answers.

| Reader | Correct / 32 | Pairs / 16 | Clarifications / 32 | Controls rejected / 12 | Median CPU time |
|---|---:|---:|---:|---:|---:|
| Original grammar | 14 | 7 | 18 | 11 | 0.036 ms |
| First network | 19 | 9 | 13 | 12 | 0.410 ms |
| First network with second checks | 19 | 9 | 13 | 12 | 0.424 ms |
| Second network | 22 | 11 | 10 | 12 | 0.461 ms |
| Grammar first, second network if needed | 24 | 12 | 8 | 11 | 0.170 ms |

The second network named 17 of 26 destinations and correctly identified 5 of 6 cases with no unique destination. It named no wrong destination in this set. It gained three complete pairs and lost one compared with the first network. Ten refusals included questions using “today’s uniforms” and a revised priority. The grammar and the combined method accepted an unclear “they” and returned UNKNOWN. The demo uses the second network with its checks.

The second network met the small study target of more complete pairs than the grammar, zero wrong destinations, rejection of every control and median time below 5 ms. Only 16 pairs and one training seed contributed to this comparison. The extra training and wider variety changed together. A fresh replication is needed. See the [second scores](second-summary.json).

## What review caught

The first prototype could ignore “if approved” and could merge the labels return and returns. We revised those checks before the second test. The comparison grammar remains unchanged.

Outside the second test, reviewers found cases where the reader silently dropped a category in “books as well as pens”, guessed at “the latter” or treated “this evening” and “on request” as permanent instructions. It also rejected a valid “If no rule matches use Oslo.” Further probes showed that even “for now” could be ignored.

The delivered version rejects the tested unsupported phrases and asks for clarification if it would skip an unfamiliar word outside a copied field. It accepts the explicit no-match fallback. The fixes preserved all 44 second-set answers, with some different reasons for refusal. The delivered median was 0.514 ms. On the earlier set, now development data, the same second model fell from 32 to 28 correct out of 36. It rejected “Our” and “assignments” in two pairs. These checks can still miss other conditions. Keep the system disconnected from real actions.

The next useful test is to change a single condition in fresh instructions from another domain, such as meeting scheduling. Check whether the reader shows evidence for every condition and whether the answer changes when it should. Track unnecessary refusals alongside incorrect actions.

## Measurement and reproduction

Run date 2026-12-28 UTC. Base commit `144e4c16ae118b3a65d9de68e00287d29c1ebf1c`. AMD EPYC 9V74 cloud VM, one CPU thread, no GPU. Python 3.12, PyTorch 2.8.0+cpu and NumPy 2.3.5. Timing includes tokenization, inference, checks, decision and trace construction. We took the median of 31 warm repetitions per request, then the median across ordinary requests. Control medians were 0.019 ms for the grammar and 0.191 ms for the frozen second network. The browser demo was tested separately.

Both networks used 16-dimensional word embeddings, four word features and two layers of 40 units over five-word windows. Both used AdamW, ten epochs, seed 42 and training data seed 538. The minimum model scores were 0.72 for the operation and 0.65 for every word role. These scores are heuristics. Version 1 had 15,308 parameters and trained on 16,000 generated clauses in 11.35 s including checks. Version 2 had 17,244 parameters and used 40,000 clauses in 30.68 s. Its compressed weights occupy 66,127 bytes.

The training checks matched 1,000 and 991 of 1,000 synthetic clauses respectively. They reuse the generators, include 271 and 244 exact training texts and omit word scoring for rejection cases. The independent paired comparisons are the evidence for reading new instructions.

### Using the supplied archive

Open `Neural-route-lab.html` in a browser. Change the day, try a cancellation or edit the rules. The model runs offline. The colors show which words it copied. No installation is needed for the demo.

From the extracted archive root with NumPy installed, run the following checks. The archive includes the trained weights, raw answers and frozen snapshots under `stage2-runs/neural`. The repository contains the source, questions and score summaries.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python memory/neural/checks.py
python memory/neural/replay.py
python memory/neural/reader.py stage2-runs/neural/delivery \
  'Send seeds to Luma. Today only, send seeds to Rota.' \
  'Where should seeds go tomorrow?'
```

The replay checks both source manifests, reruns all methods, compares saved predictions and recomputes the scores. The first experiment is at the run root. The folders `v1-repeat` and `v1-newchecks` compare the original weights on the second set. The frozen second run is in `v2`. The post-review run is in `delivery`. Timings are machine dependent. If Playwright and Chromium are installed, run `node memory/neural/browser-check.cjs` from the archive root. Set CHROMIUM to the browser executable if using system Chromium.

### Training from the repository

Use a fresh output directory. The evaluator writes answers and a summary into its model folder. The current reader includes the later checks. The archive preserves historical readers for exact replay.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python memory/neural/train.py stage2-runs/retrain/first
python memory/neural/train_diverse.py stage2-runs/retrain/second
python memory/neural/checks.py stage2-runs/retrain/second
python memory/neural/evaluate.py memory/neural/second.json stage2-runs/retrain/second
python memory/neural/export.py stage2-runs/retrain/second Neural-route-lab.html
```
