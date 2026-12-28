# Reproduce the CPU block generation trial

[Findings](README.md) · [Study plan](plan.md) · [Cases and keys](tasks.tsv) · [Manifest](lock.sha256) · [Results](results.json) · [Judgements](review.tsv) · [Block timing](budget.json)

Built on CPU MoE Lab commit 573813ec6227fdd222457db122b9baa0dbe216d5. The manifest covers the inputs, plan, conversion, build, runner, budget probe and validation. It was frozen before the 48 evaluation replies, after the initial block validation and timing probe. The review and analysis scripts came later. Commands assume the repository or extracted package root. The companion package includes the full event trace and logs. Model files and tokenizers are separate downloads.

## Models and system

| Checkpoint | Hugging Face revision | Packed GGUF SHA-256 |
|---|---|---|
| [Fast-dLLM v2 1.5B](https://huggingface.co/Efficient-Large-Model/Fast_dLLM_v2_1.5B/tree/25093b6f63300adfd57f72145083c8a528fe4f16) | 25093b6f63300adfd57f72145083c8a528fe4f16 | df3de75aef3a9f3c85a8d4b49ca302f5c3abb35e6186732cb8bf4d6f1c8b9fb8 |
| [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306) | 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 | be0b84dbc2849bba4fac77955a922b28111caefc17b44170ecea5cfc952d2521 |

One Linux x86-64 VM, AMD EPYC 9V74, quota of four CPUs and 16 GiB RAM. No GPU. Four inference threads, one sequence, 2,048-token context, maximum batch 256. GCC C++17 with OpenMP and native stock llama.cpp b8180 compiled from the pinned CMake archive. Python 3.12.14, NumPy 2.3.5 and tokenizers 0.21.4. Light development work on this VM. The preliminary timing probe overlapped a download. No thermal or power controls. One run per policy and task. Durations vary between runs.

[Conversion](convert97.py) verifies the two original BF16 safetensors and tokenizer files by SHA-256. Both have the same tensor layout. Use stock gguf-py Q4_0 quantisation for each matrix except the tied embedding and output matrix, which uses Q8_0. Keep vectors in float32. Each file occupies 985,544,032 bytes. These files expect an external tokenizer. Use the supplied runner because conventional autoregressive decoding gives the block model the wrong attention pattern. No downloaded Python code is executed.

## Replay the archive

The archive contains the measured traces. Scoring imports gguf-py from the pinned llama.cpp sources. To avoid a build for replay, unpack the same pinned source archive directly. Use these commands in a fresh directory after extracting the package.

```sh
C=research/blocks
D=stage2-runs/blocks
W=weights
mkdir -p "$W" runtime97
sha256sum -c SHA256SUMS
sha256sum -c "$C/lock.sha256"
python -m pip install numpy==2.3.5 tokenizers==0.21.4 pyyaml tqdm requests packaging
curl -fLsS https://codeload.github.com/ggml-org/llama.cpp/tar.gz/refs/tags/b8180 -o runtime97.tar.gz
echo "0124dc939abf3a7c24a14daf1671ea095eff48d3e1728b37c0e0e3bf9bfd3a9a  runtime97.tar.gz" | sha256sum -c -
tar xzf runtime97.tar.gz --strip-components=1 -C runtime97
export PYTHONPATH="runtime97/gguf-py:$C"
python - <<'PY'
from convert97 import MODELS,fetch,Path
for name,(repo,rev,_,_) in MODELS.items():
    Path('weights',name+'.json').write_bytes(fetch(f'https://huggingface.co/{repo}/resolve/{rev}/tokenizer.json'))
PY
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o "$W/reference.json"
python "$C/score97.py" "$D"
python "$C/score97.py" "$D" "$W" "$W/reference.json" > recount.json
cmp recount.json "$C/results.json"
python "$C/budget97.py" "$D" > budget.json
cmp budget.json "$C/budget.json"
python "$C/delivery97.py" "$D" "$W" "$W/reference.json" > delivery.json
cmp delivery.json "$C/delivery.json"
python "$C/checks97.py" "$D" "$W" "$W/reference.json"
python "$C/view97.py" recount.json "$W" "$D" replay.html
cmp replay.html "$C/lab.html"
# Optional with Node, Playwright and Chromium
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

## Run fresh inference

Use the Python dependencies above, CMake 3.20 or later, curl and a GCC toolchain. Install gguf-py dependencies from the pinned package if needed. We pulled the two original weight files separately, using the optional local input for the block model. The commands below fetch each file in memory. Check the model terms before use.

```sh
C=research/blocks
W=weights
D=new-block-run
mkdir -p "$D"
bash "$C/build.sh"
export PYTHONPATH="build-stage2/_deps/llama_cpp-src/gguf-py:$C"
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
python "$C/convert97.py" "$W" block
python "$C/convert97.py" "$W" serial
python "$C/validate97.py" "$W" "$D" block
python "$C/validate97.py" "$W" "$D" serial
python "$C/budget97.py" "$W" "$D"
python "$C/launch97.py" "$W" "$D"
python "$C/score97.py" "$D"
```

The last command displays distinct answers grouped by scenario and variant without labels. Grade against the study plan. If the outputs have changed, prepare a fresh review.tsv in a working copy with one line per key, verdict (ok or miss) and explanation separated by tabs. Use the tokenizer and scoring commands above on that directory. The exact comparisons in checks97.py target the recorded run.

## Decoder and controls

The [reference implementation](https://huggingface.co/Efficient-Large-Model/Fast_dLLM_v2_1.5B/blob/25093b6f63300adfd57f72145083c8a528fe4f16/modeling.py) defines visibility by block index. Each token may attend to any token in its own block and all earlier blocks. We implement this using one noncausal llama.cpp call per 32-position block, retaining the key and value memory of earlier completed blocks. An incomplete block is recomputed from scratch each pass. The serial parent uses ordinary causal attention. Both use the same short system instruction from the model card, user and assistant delimiters, with identical prompt IDs on all 12 requests.

1. Process complete prompt blocks. When a block ends exactly on the prompt boundary, the final prediction seeds the next block. If the last block is partial, fill the empty positions with mask ID 151665.
2. Use the scores at position i minus one to predict position i. Within the active group select each blank's most likely token. Accept predictions above the threshold and always accept the most confident one. Evaluate softmax across the vocabulary only at needed rows. A later guess is withheld until every earlier position is known.
3. When the block is complete and more output is needed, run it again with its final text to store the right history and obtain one token for the next block. Count these cache updates. End when a continuous prefix reaches ID 151645 or the 64-piece budget. The implementation enforces a strict limit even on a partial block. It may compute additional positions before noticing the stop or limit. Give no display credit for them.
4. The [independent calculation](validate97.py) dequantises the same weights and evaluates all 28 layers in NumPy using a full square mask and no stored prefix. The runner retains stock quantised matrix operations, so scores can differ. On the test about Canada's capital we also overwrote and restored the second block to check that removing a provisional block does not change the predictions. This validates representative forward passes, not every output of the publisher's pipeline.

The [launcher](launch97.py) shuffles the cases with seed 9701 and shuffles the three block policies per request. The serial parent follows in its own process, in the same case order. No model sees another output or the answer keys. Prompt formatting, tokenization, clearing cache, process communication, prediction, selection, repeated passes, stop detection and token decoding count toward total time. Model loading, warmup, disk logging, display and offline grading are excluded. The metadata records loading plus warmup. The clock starts in Python before formatting. The per-pass forward timer in C++ covers cache maintenance and inference through synchronisation, excluding selection and transport.

## Reading the data

Each trace line contains the case, method, prompt length, final IDs, text, stop reason, total milliseconds and pass events. Each event lists the input position, number of processed positions, committed predictions (absolute position, ID and, for fills, probability), forward milliseconds, peak process KiB, continuous output length and cumulative milliseconds. Words after a gap may remain invisible. The scorer replays assignments and checks prefix consistency, final bytes, pass ordering and stop behaviour. Frames in results.json contain rounded time in milliseconds, continuous native token count and cumulative assignments.

Rates pool displayed text using the separate reference tokenizer after removing outer whitespace. Overall divides by total time. Writing excludes the first visible burst and its wait from both numerator and denominator. For that calculation a reference token overlapping the initial burst is excluded. Bursts make this statistic sensitive to which text arrives first. Use total time and quality together. This screen cannot qualify a model under the full streaming benchmark.

The additional delivery check assigns each reference token to the pass that completed its last character. It counts bursts above eight and any gap above 250 ms after the first token through completion. No client or smoothing queue was present. These internal timestamps indicate where buffering or pauses would matter. They cannot measure actual client delivery.

## Supplementary diagnostics

After the primary run, we counted runs of four or more identical consecutive model tokens in each reply. This mechanical measure can flag legitimate repetition. Inspect the examples as well. Separately, we gave the nine capped baseline requests 256 decisions. This was a baseline sensitivity check with the same prompts and default greedy decoding. The script verifies every first 64-token prefix. There is no corresponding extended block trial, so the extension cannot establish a relative quality difference. To verify the recorded extension and count repetitions in the archive use the following commands.

```sh
python "$C/repetition97.py" "$D" > repetition.json
cmp repetition.json "$C/repetition.json"
python "$C/extend97.py" "$D"
```

For new inference use the extension command with the weights directory as its second argument after the new evaluation run. Keep a separate judgement file for changed replies. Both checks were added after seeing the short run.
