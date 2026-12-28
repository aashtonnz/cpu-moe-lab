# Reproduce the routing experiment

All paths start at the repository root. For the memory and English reader only, use Python 3.10 or later and the standard library.

```sh
python memory/checks.py
python memory/english.py 'Use Taupo for fragile. Today only, send fragile to Picton.' 'Where should fragile go tomorrow?'
python memory/probe.py memory/independent.json
```

The examples use one-word categories and one-word destinations. Each assignment has a label, value and validity period. The asterisk means fallback. The period can be any, today or tomorrow. A withdrawal clears prior assignments for the specified category, even if they would have taken effect later. A priority event replaces the prior priority. Label matches are exact after lowercasing and the supported parcel normalization. The engine does not infer a hierarchy of categories.

The reader recognizes selected forms such as “Use Ash for books”, “Today only, send books to Elm”, “Books take priority”, “Withdraw books” and “Default to Oak”. Separate sentences with periods. Make queries like “Where should books go tomorrow?” or “Where should books and gifts go today?” The grammar is deliberately narrow. A message that fails to parse cannot partially update an existing session. The reader cannot reliably detect every ambiguous or misleading input. Do not use it to carry out real deliveries.

## Measure all conditions

The [model manifest](../research/screen/models.json) gives the pinned file and digest for lfm25. Use the ordinary Q4_0 file. The Linux build prerequisites are in the [CPU benchmark notes](../bench/README.md). llama.cpp uses b8180 with no accelerator. The model driver now accepts a final optional output limit. The default remains 512 for the previous screen. This experiment uses 32 for a single name.

```sh
bash research/screen/build.sh
out=stage2-runs/routing-new
model=models/LFM2.5-1.2B-Instruct-Q4_0.gguf
python memory/compare.py "$model" "$out"
python memory/measure.py "$out"
python memory/holdout.py "$out" --model "$model"
python memory/explore.py "$out" "$out/demo.html"
```

For offline scoring of the archived run, set out to stage2-runs/memory, omit compare.py and run holdout.py without the model argument. Run measure.py and explore.py as above. Make a copy first to preserve original timing results. The demo contains precomputed decisions for both days, available label combinations and every prefix of each instruction history. No language model or internet access is needed to view it.

## Timing and scoring

- Source base 73efa06bfeaa66a37f4417ac4bbf2f22305ec2dd plus the driver and files in this change. The model metadata records the binary and prompt digests. The research archive includes the frozen plan and input digests, model inputs, raw TSV files, outputs and earlier parser versions.
- The language model used four CPU threads, greedy decoding, one sequence at a time, context 2,048 and prompt batch 256. Each condition got the same general policy and candidate names for a scenario. A single process interleaved the 72 primary requests in hashed order with cleared state. A separate exploratory run used 12 new prompts and manually enumerated choices. Each run excludes one unrelated warmup. Timing starts at tokenization of the rendered prompt and ends at termination. It excludes model loading and building the chat template.
- Python times are the median of the 24 per-question medians, each with 101 warm repetitions. Text paths parse and validate the full message, construct memory and decide on every repetition. These timings exclude file access, displaying the trace and any human clarification. The numbers describe this implementation and machine. Very small timings include interpreter and clock overhead.
- Count a completed single permitted choice ignoring case for decision accuracy. Format compliance requires a literal allowed option after trimming outer whitespace. No response hit the cap. Four model replies in the record condition fell outside the allowed choices. A pair needs both decisions correct. A parse failure counts as a miss even if the correct decision would have been UNKNOWN.
- Scoring changed during review. The original unique-mention rule could credit “Not Lima” or “Lima or Madrid” when Madrid was absent from the options. The revised scorer requires a complete single name. All 72 primary replies were single words. Comparing the archived results before and after the change confirmed identical choices. The fallback check used the revised rule.

## Independent reviews

The first reviewer wrote [six pairs](probes.json) before seeing the code. The original reader accepted only one pair. We preserved those outcomes in the archive. The reviewer found that cancelling the default left it active and that vague cancellations such as “Cancel it” could be ignored. Regressions reproduced both. The reader now clears the correct fallback or asks for clarification on vague or unrecognized withdrawals. We expanded the grammar after seeing the first pairs. Their replay is a regression test.

A different reviewer froze [six other pairs](independent.json) before reading the implementation. The reviewer verified the fixes, checked a sample of raw model replies, matched all 24 reference decisions and support sets, and reported matching 20,000 additional event and day combinations against a reverse-scan check. The checked-in tests separately enumerate 8,192 sequence and day combinations. The second reviewer flagged pronouns as possible destinations. We reproduced that issue, added a rejection and verified unchanged decisions on the original and review sets. The reviewers did not independently time the model or test a laptop.
