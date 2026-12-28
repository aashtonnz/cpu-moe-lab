# How to check the reuse study

[Findings](README.md) · [Plan](plan.md) · [Counts](results.json) · [Trace reader](analyse.py)

The base revision was ecb67717216614e37a055161eeb18ed3d4d324b3. The main plan and driver were locked before launch. This is a CPU application using the existing llama.cpp public API. The model and numerical kernels are unchanged.

One AMD EPYC 9V74 cloud VM, four CPU threads, 16 GiB RAM, Linux, no GPU. Native llama.cpp b8180 from the [pinned build](../../bench/CMakeLists.txt). One model process with greedy decoding, 2,048-token context, 256 maximum batch, automatic flash attention, 24-token generation cap. [Unsloth Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) is checked by file hash. Respect upstream terms.

The [generator](study.py) supplies all variants with identical Qwen chat text, using the T-89 short-answer instruction. Each fictional session has five independent snapshots. No earlier question or response is part of the next visible input. The only kept state is a prefix of the immediately previous prompt within a session. Never retain the last input token on a complete match. This forces a fresh output distribution. The [runner](session.cpp) verifies the last retained position after every trim. It never looks ahead at the next input.

Time begins immediately before tokenization, including prefix comparison, clearing or trimming, prompt evaluation and all generation until the stop decision. It excludes process and model loading, request construction, file reads and writing the trace. One unrelated warmup is excluded. The first request is charged to each session. The six possible method orders appear once each to limit order bias. Only one run per session, shared VM with some concurrent analysis, no controlled power or frequency, no long-form speed inference. Results include time spent on any failed answer.

In trace.tsv, tab-separated columns are opaque ID, method, input length, adjacent common token count, retained input count, stopping reason, elapsed milliseconds, process peak KiB, reply bytes in hex, generated token IDs and cumulative token timestamps in milliseconds. The last two columns contain comma-delimited sequences. Peak memory is cumulative within the process. The separate release tokenizer produces tokens.json with the 30 input token arrays. Token IDs, rendered input hash, ordering and every trim length are checked on replay.

## Rescore the archive

From the archive root with Python 3.12, use the following commands. All synthetic requests are included. The final optional UI test uses Node, Playwright and Chromium.

```sh
set -e
C=research/reuse
D=stage2-runs/reuse
export PYTHONPATH=research/screen
sha256sum -c "$C/lock.sha256"
python "$C/analyse.py" "$D" >/tmp/recount90.json
cmp /tmp/recount90.json "$C/results.json"
python "$C/checks.py" "$D"
python "$C/view.py" "$D" /tmp/reuse90.html
cmp /tmp/reuse90.html "$C/lab.html"
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" /tmp/reuse90.html "$C/results.json"
```

## New run

Set M to the folder containing the registered GGUF file. B holds the [b8180 Linux x64 release](https://github.com/ggml-org/llama.cpp/releases/tag/b8180) with llama-tokenize and its libraries. Build with CMake, GCC and OpenMP. Keep the Python path above. Use a fresh output folder. Elapsed times and replies can differ across machines.

```sh
D=rerun90
bash "$C/build.sh"
python "$C/study.py" "$M" "$D"
python "$C/analyse.py" "$M" "$B" > "$D/tokens.json"
python "$C/analyse.py" "$D" > "$D/results.json"
python "$C/view.py" "$D" "$D/lab.html"
```

## Additional control

After the main comparison showed that 768 of 1,344 retained tokens were common to every input, we ran a separate process that kept at most the first 32 tokens. The [script](intro.py) builds the same driver with that one cap and runs only the reuse sessions, preserving their input order. It checks the weights and records new hashes. The [comparison](compare_intro.py) checks that all prompts have the same first block, verifies the trim decisions and compares generated token IDs and timings. It was run later, so a time difference can include VM variation. The extra control is outside the original decision rule.

For an archive replay, run the last two commands only. For a new run, build the primary runner and record the main timing and token files first. Use the D directory from that run and omit the final comparison with archived timings.

```sh
python "$C/intro.py" "$M" "$D"
python "$C/compare_intro.py" "$D" >/tmp/intro90.json
cmp /tmp/intro90.json "$C/intro-results.json"
```
