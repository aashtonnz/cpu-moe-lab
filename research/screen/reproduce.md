# Reproduce the CPU screen

The [plan](plan.md) specifies a 60-case diagnostic. It covers the exact-answer portion of [v1](../benchmark/README.md). Any of the following outcomes rules out a pass on these replies, even if all remaining work were perfect.

- Fewer than 24 of the 30 complete pairs, since writing could contribute only six more.
- Fewer than four of six complete pairs within any family.
- Any reply to a missing-evidence case other than the exact word UNKNOWN.

The stricter format can obscure whether a model understood the problem. Inspect the raw replies. This diagnostic excludes the 300 public cases, 12 writing cases, independent review of writing and the sustained laptop speed test. Models run in separate processes. Their results cannot establish full qualification.

## Installation and input files

Use the Linux build prerequisites in the [CPU benchmark](../../bench/README.md), a recent Python 3 and the Hugging Face tokenizers package at version 0.21.4. The CPU build uses llama.cpp b8180 at the source hash pinned in [CMake](../../bench/CMakeLists.txt). A fresh build needs network access unless the sources are cached. No inference server is required.

[models.json](models.json) pins all seven repositories, revisions, filenames, sizes and SHA-256 digests. Read the original model terms before downloading. Place each file under its given name in models/. The model files total about 20.6 decimal GB. Use the URL pattern below with values from the manifest.

```text
https://huggingface.co/{repo}/resolve/{revision}/{filename}
```

Place the [reference tokenizer](../benchmark/sources.md#shared-token-unit-and-speed-prompts) at models/tokenizer.json. All inference is local. Each entry starts with a verified file digest. Keep benchmark keys out of any model-accessible context.

## Run from the repository root

```sh
bash research/screen/build.sh
python research/screen/checks.py
out=stage2-runs/screen-new
python research/screen/run.py models "$out" qwen30 qwen06 lfm07 lfm25 lfm25qad lfm12 lfm8
python research/screen/score.py "$out" models/tokenizer.json
python research/screen/diagnosis.py "$out"
python research/screen/coverage.py "$out"
python research/screen/explore.py "$out" "$out/report.html"
```

The wrapper accepts a subset of model keys for separate runs. The scoring command expects all seven complete files in one directory. Keep each attempt in its own directory and archive failures. Save system details and the source revision with the results.

## Recorded run

The first run used the bench support code from commit 928512481e4ddc6e8229bed4460f1baef51b04d0 plus this screen's C++ driver and prompt builder. The run archive includes plan.sha256 with their pre-run hashes. We launched the Qwen files directly with the same binary after verifying their hashes. The wrapper launched the Liquid AI files. The three input formats were checked against the chat templates embedded in all seven GGUFs, including the fixed OK turns. Optional thinking was disabled on the small Qwen. There were no added system instructions, examples or tools.

One request at a time, four threads, maximum prompt batch 256, context 2,048, greedy choice, normal stopping. The driver clears memory before each request. One unrelated warmup per file is excluded. The timing starts before tokenizing the rendered conversation and ends after end-token selection or the stop condition. It excludes model loading, chat rendering, state clearing and file output. The first-piece timestamp measures generation inside the process. No response streaming was attempted. Do not derive a laptop or streaming rate from these data.

Each raw TSV line has eight tab-separated fields in order. They are the case ID, native prompt token count, stop reason, elapsed milliseconds, cumulative peak process RSS in KiB, hex-encoded UTF-8 output, native output token IDs and milliseconds from request start for each output token. Comma lists end with a comma. Logs include a warmup line. The reference tokenizer counts visible pieces on the final decoded text. The screen applies a 512-native-token safety limit at generation and marks any response over 512 reference tokens ineligible at scoring. This differs from enforcing a reference-token ceiling online. Do not infer how a truncated answer would end.

## Secondary analyses

[diagnosis.py](diagnosis.py) was written after inspecting some Qwen answers. It counts completed replies that end with the gold line or block after stripping a small set of heading marks, labels and wrappers. The script cannot establish semantic correctness. A wrong explanation may still end with the right value. Other valid phrasings may be missed. This analysis never changes the exact score.

[coverage.py](coverage.py) asks what an ideal selector with the answer key could recover without rewriting any output. It considers both requiring the same model on a pair and allowing a different model for each variant. This is a hindsight ceiling for these recorded outputs. It does not describe a functioning router. Combining evidence, computing a new result or asking a different question falls outside that ceiling.

The benchmark is public, English only and small. Two model files from the same family share training and most cases share structure with another case. Treat counts as descriptive. Hardware, precision, tokenization and training differ across entries. A model comparison cannot isolate an architectural cause.

[evidence.csv](evidence.csv) is a separate, unblinded manual transcription of the final conclusions on all 12 evidence cases for each file. It was made after observing the strict scores. Ignore extra prose, unit labels and formatting when the final value is clear. Record UNKNOWN for a clear conclusion that the requested detail is unavailable. Mark inconclusive replies AMBIGUOUS and native output-limit failures TRUNCATED. A completed response over the reference limit is OVERLIMIT. None receives credit. In E5b the 700M model assumed a discount, suggested zero and qualified its guess. That was marked ambiguous. The table checks only the conclusion, so a correct value may still have faulty reasoning. Review the actual answers before relying on this diagnostic. Recompute these counts with `python research/screen/evidence.py`.
