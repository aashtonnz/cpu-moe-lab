# Reproduce Trial 107

[Report](README.md) · [Design](plan.md) · [Cases](tasks.json) · [Rubric](grade.md) · [Ratings](review.tsv) · [Primary data](recorded/live.jsonl) · [Secondary replay](replay.md)

## Check from the archive or repository root

The [viewer](lab.html) opens offline. Rebuilding just the viewer needs Python 3.12. To rebuild the scores, use tokenizers 0.21.4 and the [reference tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/tree/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe). The audit checks the file digest and reconstructs model tokens, all ordered deliveries and client timestamps. Keep assertions enabled and line endings unchanged. No model weights are needed for these checks.

```sh
set -e
C=research/sections
D="$C/recorded"
R=reference.json
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for name in calibrate design lock analysis review replay; do sha256sum -c "$C/$name.sha256"; done
python -m pip install tokenizers==0.21.4
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o "$R"
python "$C/audit107.py" "$D" "$R" > anonymous.txt
python "$C/score107.py" "$D" "$R" > results-new.json
cmp results-new.json "$C/results.json"
python "$C/check107.py" "$D" "$R"
python "$C/compare107.py" "$D" "$R" "$D/replay.json" > replay-new.json
cmp replay-new.json "$C/comparison.json"
python "$C/view107.py" "$D" replay.html
cmp replay.html "$C/lab.html"
# Optional with Chromium and Node with Playwright
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html "$C/results.json"
```

## Repeat inference

Use Linux with GCC, OpenMP, CMake 3.20 or later and curl. Read each model's terms before downloading. Use a fresh working copy and the variables and Python dependency above. The two [builds](build.sh) call the public API of the same pinned [llama.cpp b8180](../../bench/CMakeLists.txt). There are no inference kernel modifications.

```sh
D=new-sections
mkdir "$D"
M=Qwen3-0.6B-Q8_0.gguf
B=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
curl -fLsS "https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/$M" -o "$M"
curl -fLsS "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/$B" -o "$B"
bash "$C/build.sh"
python "$C/engine107.py" "$M" "$B" "$D"
python "$C/live107.py" "$M" "$B" "$D"
python "$C/audit107.py" "$D" "$R"
```

Review before inspecting method labels. Give every distinct stripped reply within each request one rating. Replace review.tsv in the working copy using the [six flags](grade.md). Printed case indices are zero-based, two consecutive cases per scenario. Then score and, if desired, run the separate replay. Timing and generated content can change across builds. Checks that require archived results apply only to the original trial.

```sh
sha256sum "$C/review.tsv" > "$C/review.sha256"
python "$C/score107.py" "$D" "$R" > "$C/results.json"
python "$C/view107.py" "$D" new-view.html
bash "$C/build_replay.sh"
python "$C/compare107.py" "$D" "$R" "$M" "$D"
python "$C/compare107.py" "$D" "$R" "$D/replay.json" > new-comparison.json
```

## Machine, models and procedure

Base revision 215d17ec3da584b6066e9592af16f77b330d1b7b. One shared AMD EPYC 9V74 Linux VM, four CPU quota, 16 GiB memory limit, no GPU. Four threads, native CPU build, Python 3.12.14. Concurrent light development work, uncontrolled frequency and cooling. [Metadata](recorded/meta.json) includes weight hashes, build, timestamps for setup and platform. The [small model](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) used Qwen3 chat with an empty thinking block. The [4B model](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) used the Instruct 2507 chat format. No system message or supplied plan. Both resident models used a 4,096-token unified context, up to 512 input tokens per batch. The small model can support 16 branches, the larger one uses a single sequence.

The [calibration](calibrate.md) and engine were fixed before the width test. The [design](design.sha256) was frozen before the cases, then the [case manifest](lock.sha256) before live generation. [Analysis and grading details](analysis.sha256) were written during inference before looking at replies. The AI author graded by opaque key and froze [ratings](review.sha256) before inspecting labels and live scores. This cannot hide telltale writing styles. All hashes are local integrity records. The [additional replay](replay.sha256) was specified after the primary results were known.

[Each live request](live107.py) starts with a prejoined scenario and update. Time starts before rendering the shared writing instructions, focus instructions and chat template. Include all local process transfers, model tokenization, clearing context, prefix processing, selection, assembly and delivery. End after receiving the server's final status. Exclude model verification and loading, unrelated warmups, logs, display and offline analysis. One warmup each for direct, concurrent and larger model. Greedy generation with a fixed shuffle, seed 10704. The [backend](sections.cpp) processes the longest token prefix shared by the four prompts once, assigning each position to all four sequences. It then decodes each private suffix and subsequent tokens separately or together. Positions advance only in the relevant branch. No other requests are in the batch.

Each line of live.jsonl is one attempt. The rounds record client arrival time in nanoseconds, then branch index, greedy token ID and raw bytes in hexadecimal for each active branch. An ID of -1 denotes a stop. Capped sections are released with their last token. Events record the zero-based round, cumulative visible bytes and delivery time. At most one release per round includes all newly available text in order. A blank line joins nonempty sections. Preserve every partial section. The [audit](audit107.py) independently rebuilds the visible prefix each round. It verifies prompt hashes and token counts, exact text, monotone times and active branches. A token is held if it must wait at least one additional round.

[Scoring](score107.py) applies the [shared byte alignment](../writers/score98.py). Each reference token arrives with its final byte. Leading spaces count in the first visible delivery. Include finalization in pauses and the streaming denominator. All rates retain mistakes. Percentiles use nearest ranks. A repetition counts each four-word window beyond the first occurrence, ignoring case and punctuation. The [extra delay calculation](delay.md) assumes an ideal reader consuming one token every 10 ms. No simulated timing counts toward the benchmark.

The [secondary replay](compare107.py) uses the small model alone. Supply the complete serial token histories to both schedules. Use one warmup pair, then shuffle scenario order using seed 10721 and alternate which schedule goes first. Both schedules compute scores at every supplied position, including natural stops. The internal timer includes cache reset, common prefix processing, suffixes, subsequent tokens and score inspection. Exclude tokenization, prior history collection, interprocess output, detokenization and delivery. The signed difference is the original serial choice's logit minus the live batch choice's logit at the first mismatch, using the best stop score for an end decision. A positive difference favours the original serial token. This comparison measures sensitivity to the schedule and the time for a fixed workload. It cannot establish the cause of a score change or measure useful writing.
