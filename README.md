# CPU MoE Lab

Stage 1 tests whether a sparse language model can preserve quality at low bit widths while reducing memory traffic on a laptop CPU. The notebook measures model behaviour on a GPU and estimates laptop throughput.

## Stage 2 · CPU benchmark

[Run Stage 2 in Colab](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/stage2-cpu-benchmark/stage2_cpu_colab.ipynb) with a high-RAM CPU runtime. The notebook verifies the benchmark source, downloads the weights, builds the CPU backend, runs 27 trials and downloads the results ZIP. No local installation or Stage 1 outputs are required. A high-memory runtime may use Colab compute units.

### Optional local run

[Run the IQ3 benchmark](bench/README.md) on a laptop with Python 3.10+, CMake 3.20+ and a C++17 toolchain. The first run downloads about 12.46 GiB of model weights and builds the pinned llama.cpp CPU backend.

```sh
python stage2.py --download --threads 4 --tokens 64 --repeats 3
```

The benchmark measures ordinary decoding and two speculative draft lengths, checks token IDs and saves per-trial timings. For a short comparison use 16 tokens. Each run saves a `stage2_results.zip` under `stage2-runs/`. Check the paired speed ratios and token matches before choosing a mode.

Ordinary decoding won all nine exact-output pairs in the [64-token cloud CPU trial](bench/cloud.md#longer-cloud-run--64-tokens). These results describe a Linux cloud VM.

A [separate CPU experiment](bench/prefix.md) checks whether the model can start answering sooner when several questions share the same instructions. It tests output changes from splitting the prompt as well as the time saved by reuse.

## Stage 1 · Run on Colab Pro

[Open the Pro validation branch in Colab](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/stage1-colab-pro/stage1_cpu_llm_validation.ipynb) or [open main](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/main/stage1_cpu_llm_validation.ipynb). Prefer an A100 for memory headroom. An L4 also selects the Pro profile. Check the hardware summary for Qwen3-30B-A3B-Instruct-2507 and Qwen3-0.6B. A T4 selects the smaller OLMoE profile without a neural drafter.

Use a fresh runtime and run all cells. Keep the downloaded `stage1_results.zip` with the commit ID and GPU name. The archive contains compression and routing data, a forecast CSV, a dashboard and a verdict.

**Generated Python is off by default.** The preliminary run uses 15 prompts. The full 20-prompt run executes generated code with access to the runtime. Only enable `ALLOW_GENERATED_PYTHON` in a disposable, isolated environment without secrets or mounted storage. The subprocess timeout does not provide security isolation.

## Resume after a Test 2 loading failure

Keep the original runtime connected. Copy the updated Cell 6 into the existing notebook and run it, followed by Cells 7 and 8. This reuses Test 1 and the Hugging Face cache. If the kernel restarted but the files survived, set `RUN_TEST_1 = False` in Cell 2, run it, then run Cells 5–8. Check that Cell 5 reports cached results.

Cell 6 runs Transformers 4.57.6 in a separate process. This version exposes Qwen's expert projections as individual linear layers that bitsandbytes can quantise. The worker uses the runtime's PyTorch and bitsandbytes. It checks free GPU memory before loading and verifies the expert projections before tracing. The Pro estimate of 18 GiB free is a starting point. Peak usage depends on the runtime. If only the drafter runs out of GPU memory, the notebook keeps the traces and labels the forecast's acceptance rate as assumed.

On an L4, a load can run out of memory even when PyTorch reports several GiB reserved but unused. The worker now enables expandable CUDA segments, loads shards serially and skips the target loader’s initial bulk reservation. Look for `Target loaded` followed by `Verified 18432 four-bit expert projections` on the Pro profile. Wait for the Test 2 JSON to be saved before running Cell 7. If loading still fails, save the Test 1 JSON before changing runtimes.

## Interpret the results

- Compare each quantisation with Q4. A candidate must retain at least 85% of the Q4 pass rate with at most 10% loops. Check absolute scores too.
- The router trace estimates expert reads over five and seven positions for four and six draft tokens respectively. Actual speculative branches can differ.
- Scenario A uses observed output tokens per pass when available. Otherwise it assumes 55% conditional acceptance. Scenario B assumes 80% acceptance, 1.6 bits per expert weight and projected pruning savings. Both omit draft latency. GPU reference lines are illustrative.

## Offline checks

With Python 3.10+, pandas, NumPy and Matplotlib installed, run `MPLBACKEND=Agg python -m unittest -v`. Synthetic traces exercise the forecast and export path without downloading models.

See the [task board](TASKS.md) and [risks](RISKS.md).
