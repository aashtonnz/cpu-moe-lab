# Reproduce the depth study

[Findings](README.md) · [Plan](plan.md) · [Inputs](questions.tsv) · [Manifest](lock.sha256) · [Counts](results.json) · [Error allowance](allowance.json)

Base commit a8751d3233dffa2f1fc4b1afe232e94d69cf20d8 on stage2-cpu-benchmark. The runner, inputs, build, baseline helper and study plan were hashed before inference. An earlier smoke check generated “OK” and the stop symbol on a separate prompt to check tensor capture. The analysis, sensitivity calculation, viewer and checks were developed later. The archive supplies the per-layer scores and token and time logs. It omits the original and shortened checkpoints and the intermediate state file. The launcher records their hashes.

## Model and hardware

[Unsloth Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) at a06e946bb6b655725eafa393f4a9745d460374c9, model SHA-256 `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`. Download the separate [common tokenizer](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) for visible-token accounting. The scorer verifies both the tokenizer digest and the model digest in the run metadata.

Linux AMD EPYC 9V74 cloud VM, four-CPU quota, 16 GiB memory limit, no GPU. Native llama.cpp b8180 from the pinned archive in bench/CMakeLists.txt. GCC, CMake, OpenMP, four inference threads, one sequence, 2,048 context, maximum batch 256. Python 3.12 and tokenizers 0.21.4. Background development on the same VM. One run in a fixed method order. No power measurements or thermal controls.

## What the program observes

The [launcher](launch95.py) shuffles the 12 analyst-written English questions once and uses that order for all three runs. A short discarded warmup comes first each time. For each request clear the context, apply the same chat format, process the prompt and take the highest-scoring token without a stop mask. Continue greedily until a natural end or 49 decisions including the one made from the prompt. Never execute generated code. These short text fragments target the mechanics of generation. They were not graded as complete answers.

1. **Baseline.** Time the ordinary model without tensor observation. Start the first timer before clearing state, applying the chat format and tokenizing. Measure subsequent steps from the single-token model call through choosing the next token and converting it into bytes. Exclude disk logging and preparing the next single-token input array between steps. This is application timing inside a process, excluding model loading, transport and display.
2. **Trace.** Use the public evaluation callback in a fresh context to copy the last position of every block output named l_out-0 through l_out-35. Store 2,560 float32 entries per block in generation order. Validate with a token and score comparison against the ordinary run. Never use the instrumented times to estimate speed.
3. **Fixed depth.** Create a temporary separate GGUF file through public metadata and tensor APIs. Copy shared tensors and all block tensors up to and including block index 23, preserving quantisation, vocabulary and final normalisation. Set qwen3.block_count to 24. Generate independently from the first prompt token. There is no retraining or kernel modification. The temporary file is discarded. Inspect differences only up to the first disagreement when comparing this run to individual probes, since later inputs can differ. This model never resumes later layers.
4. **Independent readouts.** The [application](depth.cpp) loads the original output_norm.weight and the shared token_embd.weight. Normalise each recorded state by the root mean square using the stored epsilon of 0.000001, multiply by the learned scale and apply the original Q6_K vocabulary matrix. Use the existing ggml operators on one vector at a time and four threads. Time the input copy, computation and two scans for the two largest logits with a reused graph. No model changes. Check each layer-36 winner against the traced output and report the largest absolute score difference. The separate readout includes a second scan absent from ordinary greedy decoding. Memory and scheduling conditions may also differ.

## Accounting and limits

The three generation TSV files have request index, zero-based step, prompt length, token ID, winner score, stop flag, milliseconds for that step, peak process KiB and output bytes in hex. Warmups have index -1. The probe TSV has zero-based decision index in generation order excluding warmups, one-based layer, top ID, top score, second ID, score gap and milliseconds. It includes the first decision and any stop. SHA-256 hashes in meta.json bind all four files.

The [measurement script](measure.py) decodes each reply, checks byte reconstruction and counts reference tokens. The first piece is checked against the first reference token. Generation rates divide the remaining visible tokens by the summed time of steps after the first. Stop decisions cost time and add no visible text. The first choice is excluded from stability and policy estimates. The separately measured truncated generation includes all of its own choices. Independent timing runs may generate different lengths.

For each original decision, the first matching depth is the earliest layer with the final top ID. The lasting depth is one after the last disagreement, or one when no disagreement occurs. Reversals are positions where these depths differ. They can include several switches. All observations use complete model history.

For each group let T be mean ordinary time per decision after the first, H the median standalone readout time across all single-token probes and F the mean first matching depth. The two projections cost T × F / 36 and (T − H) × F / 36 + H per decision. A tested rule reaching layer d and making c vocabulary checks costs (T − H) × d / 36 + c × H. Falling through to layer 36 includes paying for the earlier failed checks. Policy agreement counts exact matches with the original top ID. A request is preserved in replay only when all tested positions match. No actual layer skipping, rebuilding of missing key/value states, overlap or decision routing overhead is simulated. Costs outside the scans are optimistic. A score gap is the difference between the two largest raw logits. It is not a calibrated probability.

The [additional calculation](allowance.py) permits an error budget of floor(N × (100 − P) / 100) for N decisions and P percent target agreement. Give up on the positions with the latest first match and charge them a single layer. This minimises total layers on those recorded positions under the same favourable assumptions. It cannot predict the quality or state of a system that makes errors.

## Replay without the model

Run from the extracted archive root. Set T to the tokenizer above. The browser check needs Node, Playwright and Chromium.

```sh
set -e
C=research/depth
D=stage2-runs/depth
T=/path/to/tokenizer.json
sha256sum -c SHA256SUMS
sha256sum -c "$C/lock.sha256"
python "$C/measure.py" "$D" "$T" > /tmp/depth95.json
cmp /tmp/depth95.json "$C/results.json"
python "$C/allowance.py" "$D" "$T" > /tmp/budget95.json
cmp /tmp/budget95.json "$C/allowance.json"
python "$C/checks95.py" "$D" "$T"
python "$C/view95.py" "$D" "$T" /tmp/depth95.html
cmp /tmp/depth95.html "$C/lab.html"
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" /tmp/depth95.html "$C/results.json"
```

## Generate a fresh run

From the archive or checkout root with GCC, CMake, OpenMP and the exact checkpoint above. Use a new output directory. Allow several GB of extra space to compile and write the temporary model. The original file is opened read-only. The archive tests and viewer require the original results. Hardware and build changes can affect timings and exact agreement.

```sh
set -e
C=research/depth
D=rerun95
M=/path/to/Qwen3-4B-Instruct-2507-Q4_K_M.gguf
T=/path/to/tokenizer.json
sha256sum -c "$C/lock.sha256"
bash "$C/build.sh"
python "$C/launch95.py" "$M" "$D"
python "$C/measure.py" "$D" "$T" > "$D/results.json"
python "$C/allowance.py" "$D" "$T" > "$D/allowance.json"
```
