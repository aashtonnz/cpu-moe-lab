# Reproduce the editing study

[Findings](README.md) · [Design](plan.md) · [Requests](tasks.json) · [Rubric](grade.md) · [Ratings](review.tsv) · [Results](results.json)

## What runs

The [editor](engine105.py) is a Python CPU application that processes literal text. A model can output ordered lines like `2|Meet at the station.`, delete a sentence with `4|-` or replace the entire paragraph with `0|...`. Sentence numbers refer to the original draft. Unmentioned sentences are kept. An edit to sentence two commits both the untouched first sentence and the new second sentence. A complete line is released as one delivery. The last record and any suffix are released at the stop signal. Earlier text cannot be taken back. Invalid, duplicated or out-of-order positions fail. No generated text is executed.

The [launcher](run105.py) gives both model conditions the same numbered draft, update, task and output constraints. Direct generation produces the paragraph token by token. The patch instruction instead asks for the script and gives one format example. The copy baseline joins the original sentences with spaces. No analyst-provided edits or previous answers enter the benchmark. Both arms use the same model per comparison. Each request starts from cleared context. The [backend](../writers/write.cpp) uses the existing public llama.cpp API. There are no changes to inference kernels.

We fixed [the design and inference code](design.sha256) before writing the cases. We then fixed the [tasks and run](lock.sha256). The [review details and analysis](analysis.sha256) were written during inference, before grading. The [idealized reuse calculation](bound.md) is exploratory. The hashes are local integrity records. The base commit was 8d6c722832320b350d5b90b84441a2838fd6a8c5. The four paired examples are fictional, authored for this trial. They share structure within pairs. The grader and experiment designer are the same AI. It reviewed distinct visible answers with method labels removed. Style, repeated phrasing and malformed output can reveal a method. There was no independent human panel.

## Machine and models

One shared AMD EPYC 9V74 Linux cloud VM with a four-CPU quota, 16 GiB RAM, no GPU. Python 3.12.14 and tokenizers 0.21.4. Native llama.cpp b8180 with four threads, 2,048-token context, 256-token prompt batches, greedy generation, 384 decisions maximum. One warmup per active model. One timed pass, one request at a time, shuffled using seed 10501. Light concurrent development, no controlled cooling or frequency. A third model is resident because this reuses T-98's process. It receives no requests or warmup.

| Model or file | Revision |
|---|---|
| [LiquidAI LFM2.5 350M QAD Q4_0](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/tree/657e078c94084481950a2d555a941481f715536b) | 657e078c94084481950a2d555a941481f715536b |
| [Unsloth Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | a06e946bb6b655725eafa393f4a9745d460374c9 |
| [Resident SmolLM2 135M Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c) | 09816acd5d99df7be770d85ea30822623dab342c |
| [Qwen3 30B A3B Instruct 2507 reference tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) | 0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe |

Check applicable terms. Weights and reference tokenizer are separate downloads. The backend uses native tokenization with BOS for Liquid and no BOS for Qwen, and each model's chat delimiters. The [model registry](../writers/launch98.py) checks file hashes. Runtime and binary details are in [meta.json](recorded/meta.json).

## Timing and grades

Time starts at receipt of a structured in-memory draft and request. Sentence boundaries are supplied in the same input for both modes. The interval includes prompt construction, local transfers, prompt processing, all model decisions, parsing and actual writes to the visible byte buffer through completion. Model loading, warmup, reading the test file, writing the trace, retokenizing and grading are excluded. No network calls during inference. The trace stores native token IDs, cumulative byte counts and client times, visible byte boundaries and timestamps, raw and visible UTF-8, edits and stop reason. Times use a monotonic nanosecond clock.

[Replay](audit105.py) validates prompt digests, positions, byte boundaries, source references, timing order and final text. [Scoring](score105.py) reuses the [T-98 byte alignment](../writers/score98.py). A visible reference token arrives with its final byte. Leading whitespace belongs to the first nonblank delivery. Raw streaming divides later tokens by time from the first visible delivery through completion. The whole rate includes the initial wait. An empty response has no visible start and is charged through completion. A one-burst reply, a gap above 250 ms including finalization, a burst above eight reference tokens or a quality failure earns zero qualifying speed. Nearest-rank percentiles include failures. The 128-token test is an evaluation constraint. The prompt explicitly specified 95 to 160 words. Quality and speed gates are separate. Words outside matched runs can be ordinary reused vocabulary. Do not interpret them as verified novel content.

## Replay the recorded run

Use the repository or unpacked archive root. The HTML works without a network connection. For the calculations, use Python 3.12 with assertions enabled. Keep the original newline conventions.

```sh
C=research/patches
D="$C/recorded"
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for name in design lock analysis review; do sha256sum -c "$C/$name.sha256"; done
python -m pip install tokenizers==0.21.4
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o reference.json
python "$C/audit105.py" "$D"
python "$C/score105.py" "$D" reference.json > recount.json
cmp recount.json "$C/results.json"
python "$C/bound105.py" "$D" reference.json > paths.json
cmp paths.json "$C/bound.json"
python "$C/check105.py" "$D" reference.json
python "$C/view105.py" "$D" reference.json replay.html
cmp replay.html "$C/lab.html"
# Optional if Chromium and Node with Playwright are available
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

## Run new inference

Work in a separate copy. Use Linux, GCC with OpenMP, CMake 3.20 or newer, curl, Python and the tokenizer above. Allow about 2.83 GB for the model files plus the build directory. The [build](../writers/build.sh) uses [the pinned llama.cpp archive](../../bench/CMakeLists.txt).

```sh
C=research/patches
bash research/writers/build.sh
PYTHONPATH=research/writers python - <<'PY'
from launch98 import Path,MODELS,sha
import subprocess
folder=Path('weights')
folder.mkdir(exist_ok=True)
for repo,revision,name,digest in MODELS.values():
    p=folder/name
    if not p.exists():
        subprocess.run(['curl','-fsSL','--retry','2',f'https://huggingface.co/{repo}/resolve/{revision}/{name}','-o',p],check=True)
    assert sha(p)==digest
PY
python "$C/run105.py" weights new-run
python "$C/audit105.py" new-run
python "$C/audit105.py" new-run list
```

Before seeing the scripts or method labels, follow [the rubric](grade.md) and fill a replacement review.tsv in the separate copy. Use one tab-separated row per distinct key with no header. Fields are key, facts (0 or 1), prose (0 or 1) and a short reason. The printed case index starts at zero. Adjacent cases form each pair in [task order](tasks.json). Hash the new review and regenerate results for the new timing and messages. Original byte comparisons apply only to the archived experiment.

```sh
sha256sum "$C/review.tsv" > "$C/review.sha256"
python "$C/score105.py" new-run reference.json > "$C/results.json"
python "$C/bound105.py" new-run reference.json > "$C/bound.json"
python "$C/check105.py" new-run reference.json
python "$C/view105.py" new-run reference.json new.html
```
