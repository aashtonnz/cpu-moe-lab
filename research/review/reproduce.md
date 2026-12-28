# Audit and reproduction

[Architecture review](README.md) · [Plan](plan.md) · [Source manifest](lock.sha256) · [Measured counts](results.json) · [Paired resampling](paired.json)

The base was ab39d5d524a94b64a7e1c05f1671ec552d7cf178. Work was done on the existing stage2-cpu-benchmark branch. Generation ran locally on an AMD EPYC 9V74 Linux VM with four virtual CPUs and 16 GiB RAM. No GPU, network inference or user machine was involved. Native CPU and release builds both identify as llama.cpp b8180. The separate speed probe used the [Linux x64 release](https://github.com/ggml-org/llama.cpp/releases/tag/b8180) and its Zen 4 backend, default attention settings and 128 generated tokens per repetition. The task runner used the project's [CPU build](../../bench/CMakeLists.txt) and [screen driver](../screen/generate.cpp). Flash attention was automatic in the task runner. Never divide one run's answers by the other run's time.

## What was tested

The data are short **development** examples. We inspected source material while designing the checks. The calendar set was used in previous research. Pretraining exposure to public tasks is unknown. Within each of four formats, 16 solved examples were available for retrieval. Those 64 examples are separate from the 96 test items. There are no updates from test answers. Cases, references and selection logic are in [work.py](work.py). The scoring rules are mechanical.

- **Reading** uses 12 supported and 12 unsupported questions from [SQuAD 2.0 dev](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json). No two selected questions share a passage. The prior reader and v1 passage hashes were excluded. Accept any exact listed answer or the single word UNKNOWN for missing evidence. This stricter exact comparison differs from v1 token F1.
- **Arithmetic** uses 24 word problems from [GSM8K test](https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl) outside the 100 reserved questions. Accept the same numeric value as the answer after the final ####. Check grouping commas and decimal grammar. Prose receives zero.
- **Python** uses 24 short, self-contained examples extracted from the installed CPython 3.12.14 standard library docstrings. Return the exact interactive representation. This tests predicting the output of small expressions. Writing, editing and debugging programs are untested. The analyst saw the example pool before freezing the narrow numerical helper. That favours it. The extractor reads docstrings without running them.
- **Scheduling** uses 12 ordinary pairs from the [second set](../../memory/meetings/second.json) with examples from the [first](../../memory/meetings/independent.json). The fixed two-turn format supplies a 30-minute calendar policy and schedule, an OK acknowledgment and a question. Six pairs ask when a meeting starts, six ask about availability. Score only the exact answer. The original study also required correct supporting records. Unsupported and adversarial instructions are excluded, so the results do not validate any real action.

Every answer is stripped of outer whitespace. A capped, malformed, timed-out, empty or declined reply earns zero. There is no execution of model outputs. The public v1 prompts and their grading protocol remain unchanged.

## What each alternative sees

Each neural call starts with an empty context and the same LFM chat wrapper, using greedy decoding, a 2,048-token native context, batches of 256, four threads and a 40-token short-answer cap. We verified GGUF contents using their file hashes in the [model register](../screen/models.json). The project screen executable's SHA-256 was ed1d37be505616f047339424ba96f61e9ab4540afd4bdd303fb203239583c150. Rebuilding on another CPU may change outputs. The 1.2B variants were interleaved in a deterministic shuffled order. The smaller control ran after them. One unrelated warmup per process is excluded. Only rendered text reaches the decoder. Prompt files include opaque IDs for the host.

The [comparison code](compare.py) gives all methods the same task wording. The common first instruction identifies the format for the example store. It chooses the closest example by cosine similarity on token and adjacent-token counts, after normalising numbers and clock times. The random control draws from the same format and may choose the nearest example by chance. The store learns by adding labelled examples with no gradient updates. Used alone it transfers labels, a matching time or number by position, or an answer seen in both texts. Otherwise it declines. This deliberately simple baseline cannot assess the potential of all non-neural learning algorithms.

The hybrid first tries [the existing calendar reader](../../memory/meetings/clock_score.py) on a schedule or a small list of standard functions on literal values. The latter reads the Python syntax tree and passes values to allowlisted functions. Nested calls, methods, assignments and arbitrary code are outside its interface. No generated code or calendar operations are run. The API-like formatting gives routing a strong hint. Query type and authoritative source recognition from free-form requests remain open.

For a helper hit we use its answer even if wrong. For a miss we use the matching recorded fallback. This is offline replay, with identical cleared contexts. Replaying saved calls assumes the same fallback behavior and timings. The elapsed cost includes the measured local decisions, any needed model call and one construction of the store spread over the 96 requests that use that design. It excludes loading the program or model, sourcing earlier answers, preparing the evaluation fixtures, prompt formatting and transport. One timing per quality call, shared VM, no simultaneous user queries. Brief checks and analysis also ran on the VM. A median across short answers can hide uneven work. Report total time, coverage and paired wins too. The answer rate is correct responses divided by total time including failures. It is particularly misleading for cheap abstentions.

[diagnose.py](diagnose.py) independently rejoins raw output IDs and recounts all eight rows. It computes descriptive 95% percentile intervals on changes in the number correct, sampling 10,000 times with replacement within each task, keeping both members of each meeting pair together. These intervals describe sensitivity to this sample. They cannot remove design bias, source overlap or potential memorisation.

## Run from the repository or extracted archive root

Use Linux, Python 3.12.14 and NumPy. The installed standard library docstrings are part of the input. Put the two public datasets above in a local directory as files named `squad` and `gsm`. Their SHA-256 hashes and the assembled fixtures are checked. No question text from those downloads is included in the source tree. Use the archive's recorded TSVs to re-score without models.

```sh
set -e
C=research/review
S=/path/to/public-files
D=stage2-runs/review
export PYTHONPATH=research/review:memory/meetings:research/screen
sha256sum -c "$C/lock.sha256"
python "$C/checks.py" -v
python "$C/analyze.py" "$S" "$D" > "$D/recount.json"
cmp "$D/recount.json" "$C/results.json"
python "$C/diagnose.py" "$S" "$D" > "$D/paired.json"
cmp "$D/paired.json" "$C/paired.json"
python "$C/explore.py" "$D" "$D/review.html"
```

To regenerate, place the two Q4_0 files for lfm07 and lfm25 from the model register under their registered names. Follow upstream terms. Use the [build script](../screen/build.sh) with CMake, GCC, OpenMP and the pinned source. In a new folder run the commands below after exporting the same Python path. Timing varies, so compare scores and raw answers separately. The optional visual checks need Node, Playwright and Chromium.

```sh
M=/path/to/models
B=/path/to/llama-b8180
D=rerun
mkdir "$D"
bash research/screen/build.sh
bash "$C/speed.sh" "$B" "$M" "$D"
python "$C/compare.py" "$S" "$M" "$D/quality"
python "$C/analyze.py" "$S" "$D" > "$D/results.json"
python "$C/diagnose.py" "$S" "$D" > "$D/paired.json"
python "$C/explore.py" "$D" "$D/review.html"
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" "$D/review.html" "$D/results.json"
```

## Post-run checks

For the reading cases we noticed replies about the content of a previous example. The exploratory overlap check in diagnose.py lowercases and trims the response. It flags non-UNKNOWN replies of four or more characters when the whole response appears in the example passage or question but is absent from the current passage and question. It omits the repeated task instruction. This finds suspicious overlaps. It cannot prove why the model produced the string, or detect all paraphrases. It has no effect on scoring.

The weights in the interactive transfer calculator are rounded to decimal MB. The two small model sizes come from llama-bench model_size, excluding container metadata. The 30B active weight estimate comes from the earlier trace. No memory bandwidth measurements from these two small model runs are implied.
