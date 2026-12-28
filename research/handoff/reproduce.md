# Checking the handoff experiment

[Study](README.md) · [Run plan](plan.md) · [Input hashes](lock.sha256) · [Counts](results.json) · [Stress examples](stress.json)

Base commit b521f2a67a54f8ea7b9b7578f0ea910dbae068e7, existing stage2-cpu-benchmark branch. The primary input manifest was written before launching the model. Its own SHA-256 is recorded in the run metadata. It covers generation, the fixture builder, helpers, grader and their dependencies. The analysis, viewer and stress check came later. The archive preserves original.sha256 and original-cases.py in the run directory. After recording, one CSV reader was changed to close the file promptly. The current lock reflects that change. The replay verifies the original lock, checks the single file substitution and verifies byte-identical inference inputs and identical labelled data. The extra test does not feed back into the frozen comparison.

## Requests and controls

Each group contains 25 pairs. Each pair has two different answers. The selector receives only the user text. There are no task labels, task-specific preambles, examples, chat history or source IDs in the inference prompts. Each direct prompt has the same [general answer convention](measure.py), including units, how to handle missing facts and half-hour bookings. This still gives clues about the possible tasks. The planner sees the text and a fixed menu. It can propose one letter only. Separate calls use empty contexts. The [case generator](cases.py) checks source hashes and keeps these public passages and maths questions apart from v1 and T-87.

- **Reading** selects 25 short passages from [SQuAD 2.0 dev](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json). One original question has an answer and one is labelled unanswerable. Exact listed spans or UNKNOWN. This changes the question, keeping the passage fixed.
- **Maths** uses 25 short [GSM8K test](https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl) problems selected manually and a second version changing one number. Numeric equality, allowing correctly grouped commas. The new keys have independent arithmetic checks. The public examples may have appeared in pretraining.
- **Calendar** shifts times by an hour on ten previously tested pairs from the [earlier sets](../../memory/meetings/README.md). Fifteen new analyst-written pairs include five with uncertainty, negation or quotation. The supplied-input diagnostic uses hand-structured events and a query, bypassing sentence parsing. UNKNOWN is the requested response to missing or uncertain information. Availability requires FREE or BUSY.
- **Python** contains 12 explicit calculation pairs, eight phrased as questions about lists and five where the second request needs something else. The analyst knew the operation set when writing these. Use exact short outputs, including Python representation for computed values. This covers a small part of Python. It does not test code generation.

The [adapter](selectors88.py) screens for supported syntax and risk words. It calls the [unchanged helpers](../review/compare.py) via their existing text interface. A model proposal is possible only after that same screen. For lists a model can choose among mean, median and mode. The validator takes arguments from the current input. It checks syntax, length, menu membership and input origin. These checks cannot guarantee the operation represents the whole request. The comparison with supplied inputs runs the existing calculation or calendar logic on a correct operation and its arguments. No planner is charged for this diagnostic. All methods fall back to the same model-alone output when no helper answers. External actions are impossible in this design. No generated program is executed.

## Measurements

Linux AMD EPYC 9V74 VM, four virtual CPUs, 16 GiB RAM, no GPU. Python 3.12.14 and NumPy. [LiquidAI LFM2.5-1.2B-Instruct Q4_0](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/8ed288026e23958ad9dfa92d53ed773a8eee7125), exact registered weights and hash in [models.json](../screen/models.json) under lfm25. Native CPU build of llama.cpp b8180, binary SHA-256 ed1d37be505616f047339424ba96f61e9ab4540afd4bdd303fb203239583c150. One sequence, four threads, batch 256, 2,048 context, greedy selection, 24 generated tokens maximum. Cleared state per request, one unrelated warm-up per process excluded. The [runner](../screen/generate.cpp) measures tokenization through end of generation, including the final stop decision. Only normal, nonempty, UTF-8 replies can pass.

The main run interleaves 200 direct calls and 88 planner calls in seeded order. One measurement per call on shared hardware, including some concurrent analysis. Replay adds local checks, helper execution, any planner call and any fallback call. It excludes loading, building prompts, preparing the benchmark, disk transport and user interface costs. It assumes identical model calls after a failed selection. First token is the first visible answer token or complete helper answer, excluding planner output. Time to useful result counts completion on correct replies only. Per-minute rates include all the time spent on mistakes too. Separate 95% descriptive intervals resample pairs within each group 10,000 times. They cannot adjust for author bias, class mix or model memorisation. Smaller filtered comparisons other than dropping the reused calendars are exploratory.

## Reproduce

From the archive or repository root, use the two public downloads linked above saved as files named squad and gsm. All source hashes are checked. The archive includes the raw call traces and recorded helper costs in stage2-runs/handoff. No weights, source downloads, binaries or generated prompt streams are bundled. To re-score the archive without inference, set S to the public data directory and run the following.

```sh
set -e
C=research/handoff
D=stage2-runs/handoff
export PYTHONPATH=research/handoff:research/review:memory/meetings:research/screen
sha256sum -c "$C/lock.sha256"
python "$C/handoff_score.py" "$S" "$D" > /tmp/recount.json
cmp /tmp/recount.json "$C/results.json"
python "$C/stress_run.py" "$D" > /tmp/stress.json
cmp /tmp/stress.json "$C/stress.json"
python "$C/checks.py" "$S" "$D"
python "$C/explore.py" "$S" "$D" /tmp/handoff.html
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" /tmp/handoff.html "$C/results.json"
```

The final browser check uses Node, Playwright and Chromium. For new measurements use the same environment variables, set M to a directory holding the registered model file, and use a fresh output directory. Building requires CMake, GCC and OpenMP. Runtime and answers can vary across machines.

```sh
D=rerun88
bash research/screen/build.sh
python "$C/measure.py" "$S" "$M" "$D"
python "$C/handoff_score.py" "$S" "$D" --record > "$D/results.json"
python "$C/stress_run.py" "$D" "$M" > "$D/stress.json"
python "$C/explore.py" "$S" "$D" "$D/lab.html"
```
