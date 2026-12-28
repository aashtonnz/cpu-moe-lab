# Reproduce the update test

[Findings](README.md) · [Plan](plan.md) · [Questions](cases.tsv) · [Bulletin](archive.txt) · [Inputs and runner hashes](lock.sha256) · [Reviews](review.tsv) · [Results](results.json)

Base commit 535a3eee39c103d88c8fca84f5ed1d365333e370 on stage2-cpu-benchmark. The manifest covers the model wrapper, build, study plan, runner and stimuli before inference. A separate preliminary check asked RWKV for the capital of France with and without an empty thinking block. Both responses gave the correct city with extra words. The study used the simple chat format. Scoring software and review were prepared separately from the locked inputs.

## Run conditions

One AMD EPYC 9V74 cloud VM with four CPUs of quota and a 16 GiB memory limit. Linux x86-64, Python 3.12.14, tokenizers 0.21.4, GCC and OpenMP, stock llama.cpp b8180 CPU build with native instructions, no GPU. Each model ran in a fresh process in the order shown. One sequence, four threads, 2,048 tokens of context, up to 256 input tokens per batch. Light development work on the same VM. No thermal controls or power measurements. The launcher verifies the files against the hashes in [launch96.py](launch96.py).

| File | Revision |
|---|---|
| [RWKV7-G1 0.4B Q8_0](https://huggingface.co/latestissue/rwkv7-g1-0.4b-gguf/tree/bedfa67c5d177b516aa173a1d1388a3f1b26bf3b) | bedfa67c5d177b516aa173a1d1388a3f1b26bf3b |
| [Qwen3 0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) | 23749fefcc72300e3a2ad315e1317431b06b590a |
| [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | a06e946bb6b655725eafa393f4a9745d460374c9 |
| [Common tokenizer from Qwen3 30B A3B Instruct 2507](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) | 0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe |

RWKV begins with token zero followed by the [plain chat prompt](https://huggingface.co/BlinkDL/rwkv7-g1) ending at the assistant colon. Stop on zero, an end marker, or the first blank line. A blank line could cut off a multi-paragraph response. Qwen uses its chat delimiters, an empty thinking block for the smaller checkpoint, and normal end markers. Limit all three to 96 native token decisions. One warmup each. Clear model state on every request. Shuffle with seed 9601 and preserve the order of common requests. The model receives only the record, follow-up, optional bulletin and question.

## Recount the archived run

Use the extracted archive root. The tokenizer is a separate download. These commands verify the hashes, reconstruct the hidden labels, recompute the results and rebuild the interactive view. The project checkout contains the final measurements and text. Raw traces are in the companion archive.

```sh
python -m pip install tokenizers==0.21.4
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o tokenizer.json
C=research/recurrent
D=stage2-runs/recurrent
sha256sum -c SHA256SUMS
sha256sum -c "$C/lock.sha256"
python "$C/score96.py" "$D"
python "$C/score96.py" "$D" tokenizer.json > recount.json
cmp recount.json "$C/results.json"
python "$C/checks96.py" "$D" tokenizer.json
python "$C/view96.py" recount.json replay.html
cmp replay.html "$C/lab.html"
# Optional with Node, Playwright and Chromium installed
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

## New inference

From the archive or repository root, use a new output directory. The pinned model downloads require roughly 3.7 GB free plus space to build. Confirm the license terms of each model before use.

```sh
C=research/recurrent
bash "$C/build.sh"
PYTHONPATH="$C" python - <<'PY'
from launch96 import MODELS,sha,Path
from urllib.request import urlretrieve
for m,(repo,rev,file,digest) in MODELS.items():
    path=Path(m+'.gguf')
    if not path.exists():
        urlretrieve(f'https://huggingface.co/{repo}/resolve/{rev}/{file}',path)
    assert sha(path)==digest
PY
python "$C/launch96.py" new-run r.gguf q.gguf b.gguf
python "$C/score96.py" new-run
```

The last command groups replies by question and opaque key without showing model or length. Grade before linking to performance. The key uses the question index and response bytes without outer whitespace. A changed response requires a fresh judgement. In a separate copy replace review.tsv with one line per key, tab-separated key, verdict (ok, stale or fail) and reason, then score the new directory with the tokenizer. Only use checks96.py for the original recorded measurements. Inference can vary with compiler and hardware.

## Accounting

Trace fields are job ID, input token count, stop condition, elapsed milliseconds, peak process KiB so far, output bytes in hex, then comma-separated native token ID, cumulative byte length and cumulative milliseconds for each piece. Warmups have a separate label. The metadata binds input streams, models, executable and trace hashes. Timings inside the runner start before clearing memory and tokenizing. They include reading, greedy selection, byte conversion and deciding to stop. They exclude chat string assembly, disk logging, startup, transport and display. The metadata also records separate full process wall times with warmup and model startup.

For first text use the earliest emitted piece with a complete non-whitespace character. For writing, divide all subsequent common tokens by summed seconds after first text. Omit any reference token overlapping that first piece. Native writing counts remaining native pieces including any blank-line stop, for diagnosis only. Overall rate divides all common visible tokens by summed request time. Remove outer whitespace before common tokenization. No filtering by correctness. These are pooled short-answer rates. The long bulletin changes subject matter and length together. It is repeated identically across tasks. The difference cannot identify a memory mechanism on its own.
