# Reproduce Trial 108

[Report](README.md) · [Calibration](fit.md) · [Design](plan.md) · [Scoring](analysis.md) · [Matched timing](pace.md) · [Raw live replies](recorded/live.jsonl) · [Timing data](recorded/speed.txt) · [Observer check](recorded/paired.json)

## Verify recorded answers

Run from the repository or extracted archive root with assertions enabled. The run used Linux x86-64, Python 3.12.14, NumPy 2.3.5 and tokenizers 0.21.4. The replay needs the reference tokenizer but no model weights. The offline viewer itself only needs a browser.

```sh
set -e
C=research/channels
D="$C/recorded"
R=reference.json
H=stage2-runs/channels
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=research/writers
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for name in fit design lock pace analysis review; do sha256sum -c "$C/$name.sha256"; done
python -m pip install numpy==2.3.5 tokenizers==0.21.4
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o "$R"
python "$C/audit108.py" "$D" > anonymous.txt
python "$C/score108.py" "$D" "$R" > results-new.json
cmp results-new.json "$C/results.json"
python "$C/detail108.py" > diagnostic-new.json
cmp diagnostic-new.json "$C/diagnostic.json"
python "$C/check108.py" "$D" "$R"
python "$C/view108.py" replay.html
cmp replay.html "$C/lab.html"
```

The script checks the reference file hash, request order, prompt hashes, output integrity, timestamps and ratings. Message keys are the first 12 hexadecimal characters of a SHA-256 over the trial number, case number and stripped reply. The two figures in [review.tsv](review.tsv) are factual compliance and prose quality. The final column records the judgement. The opening and later-step diagnostics were exploratory. Optionally install Node.js and Playwright, make Playwright discoverable and run the browser check with an installed Chromium executable.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html "$C/results.json"
```

## Check raw channel observations in the archive

GitHub contains the summarized observations and [original run metadata](recorded/meta.json). The accompanying archive also contains the large arrays, masks and runtime logs. The first check above skips one test without the arrays. Run all seven with the archive.

```sh
python "$C/restore108.py" "$D" "$H"
python "$C/energy108.py" "$D" "$H" > energy-rebuilt.json
cmp energy-rebuilt.json "$C/energy.json"
python "$C/check108.py" "$D" "$R" "$H"
```

The original observer stored the following step instead of the preceding step. The original source remains intact. The [corrected build](build_pairs.sh) changes only the recording predicate. The corrected trace contains 126 matrices. Another 38 records unique to the first observer allow reconstruction of the exact original byte stream and verification against its recorded hash. The historical initial-analysis.sha256 records the superseded activity script digest. The active analysis.sha256 verifies that historical manifest and the current implementation.

## Run new inference in a disposable copy

Use a fresh copy, as these steps replace local manifests and summary files. Start with the variables and Python packages above. Use CMake 3.20 or later and a C++17 compiler with OpenMP. [CMake](../../bench/CMakeLists.txt) fetches the pinned b8180 source. The GGUF check imports its Python reader. Download models from the specified revisions under the publishers' terms. The code checks both file hashes. No model files are included.

```sh
python -m pip install requests tqdm pyyaml
M=LFM2-700M-Q4_0.gguf
Q=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
curl -fLsS "https://huggingface.co/LiquidAI/LFM2-700M-GGUF/resolve/fd39e80d7a5ac61494ffff577e61bbbfddbd0d02/$M" -o "$M"
curl -fLsS "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/$Q" -o "$Q"
bash "$C/build.sh"
bash "$C/build_speed.sh"
bash "$C/build_pairs.sh"
N=new-run
mkdir "$N"
python "$C/fit108.py" "$M" "$N"
python "$C/weights108.py" "$M" "$N" > "$N/weights.json"
cp "$N/fit.json" "$N/weights.json" "$D/"
sha256sum "$C/fit.sha256" "$D/fit.json" "$D/weights.json" "$C/plan.md" "$C/weights108.py" "$C/live108.py" research/writers/launch98.py research/writers/score98.py > "$C/design.sha256"
sha256sum "$C/design.sha256" "$C/tasks.json" > "$C/lock.sha256"
python "$C/live108.py" "$M" "$Q" "$N"
python "$C/audit108.py" "$N" > new-anonymous.txt
build-stage2/out/pace108 "$M" "$N/75.gguf" "$N/25.gguf" "$C/passage.txt" > "$N/speed.txt"
python "$C/pairs108.py" "$N" "$M" "$N"
python "$C/restore108.py" "$N" "$N" split
python "$C/energy108.py" "$N" "$N" > "$C/energy.json"
```

The runtime uses four CPU threads, greedy choice, a 2,048-token context, one warmup per method, no system prompt, fresh memory per case and a fixed shuffle with seed 10802. [Prompt construction](fit108.py) includes the Liquid start token. [Live instructions](live108.py) and the [questions](tasks.json) determine the exact input. Timings are expected to vary. Binary hashes and predictions may also vary with the machine and toolchain. The base revision in the code records the parent of this study.

Before looking up model names, rate the distinct messages in new-anonymous.txt using the [rubric](analysis.md). Keep the original ratings only for identical replies. Use one tab-separated row per key, two binary flags and a short reason, without a header. Then recompute the results.

```sh
sha256sum "$C/review.tsv" > "$C/review.sha256"
python "$C/score108.py" "$N" "$R" > "$C/results.json"
python "$C/detail108.py" > "$C/diagnostic.json"
python "$C/view108.py" new-run.html
python "$C/check108.py" "$N" "$R" "$N"
```

The final checks include exact correspondence of the original and instrumented paths. Investigate any disagreement on another build before using the activity measurements.
