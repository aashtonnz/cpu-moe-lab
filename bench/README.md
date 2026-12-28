# Stage 2 · Does speculative decoding save CPU time?

The benchmark compares greedy decoding with two and four draft tokens on the same three prompts used by the Stage 1 draft probe. It uses llama.cpp on CPU with no GPU layers. It never runs the text the model generates.

## Run in a browser

[Open the Stage 2 notebook in Colab](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/stage2-cpu-benchmark/stage2_cpu_colab.ipynb). Select a CPU runtime with high system RAM. Run all cells. The first checks require at least 16 GiB total RAM, 14 GiB available and space for missing weights plus 3 GiB for the build. No GPU, Drive access, account token or local installation is needed. Colab may charge compute units for high-memory sessions.

The notebook verifies five source files from the [pinned CPU benchmark](https://github.com/aashtonnz/cpu-moe-lab/tree/aba53097826ee43ddd6758d9608c82782aa622c2). It uses up to four threads, limited by the runtime's CPU quota. If a weight download stops, rerun the benchmark cell in the same session. If the browser misses the final ZIP, rerun just the results cell. Cloud measurements characterise the assigned VM.

## Optional local run

Use Python 3.10 or later, CMake 3.20 or later, a C++17 toolchain and a native build tool. On macOS use Xcode Command Line Tools, on Linux use GCC or Clang with Make, and on Windows use Visual Studio with the C++ workload. Run from the repository root. Allow 16 GiB of free disk and preferably at least 16 GiB of available RAM. The model files alone total 12.46 GiB. Close memory-intensive applications and keep the machine plugged in.

```sh
python stage2.py --download --threads 4 --tokens 64 --repeats 3
```

The first run downloads missing weights from Hugging Face and builds [llama.cpp b8180](https://github.com/ggml-org/llama.cpp/tree/b8180) from a pinned source archive. If interrupted during a download, repeat the same command to resume from the partial file. If the final digest fails, check the named file and move it aside before retrying. Subsequent runs can omit `--download`. The script verifies full file sizes and SHA-256 hashes before every run. You can supply an existing folder with `--models PATH`. Keep the original file names.

| Role | Model | Format | Source |
|---|---|---|---|
| Target | Qwen3-30B-A3B-Instruct-2507 | IQ3_XS | [bartowski GGUF](https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/tree/6c6e8692f43e4ca663f7ece8229a1361090d3a4c) |
| Drafter | Qwen3-0.6B | Q8_0 | [Qwen GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) |

For a shorter comparison use `--tokens 16 --repeats 3`. For a more stable decision, try 128 tokens and six repeats. Keep thread count, power mode and other workloads fixed. Compare different CPU thread counts in separate runs. Watch for swapping and thermal throttling.

## Separate test for repeated instructions

[See the CPU results and method](prefix.md). This test uses only the target. It runs separately from the speculative decoding notebook.

```sh
python prefix.py --download --threads 4 --tokens 24 --repeats 3
```

The script verifies the same IQ3_XS file and builds the CPU executable. Each run produces `run.json`, `trials.csv` and `summary.json` in a new folder under `stage2-runs/`. Follow-up timings include only exact output matches. The full session comparison also requires a match on the first question. A missing timing group means no pair qualified. The summary records the first different output position, counting from one.

## Read the results

Each run creates a new folder under `stage2-runs/`. A custom `--output PATH` must be a new directory. The script bundles the following files into `stage2_results.zip` for review. The archive contains hardware details, timings and generated token IDs. It excludes the models.

- **report.md** summarises the timing comparison.

- **run.json** records the host, settings, model revisions and hashes. Record the machine's power mode alongside it.
- **trials.csv** contains each timed run, including token IDs for exact comparison and the process high-water memory mark in KiB where supported. Both models stay loaded throughout. Memory is process-wide and cumulative.
- **summary.json** reports medians, ranges, paired speed ratios, mean stage times per target pass, accepted fraction and output tokens per pass. A paired ratio of 1.10 means 10% faster than ordinary decoding for that comparison. The median of the ratios can differ from the ratio of the medians.

**Check token matches first.** Each speculative output should match the ordinary greedy tokens for the same prompt and repeat. Investigate any discrepancy before relying on the speed result. Floating-point differences between single-token and batched evaluation can change the highest logit. The script flags mismatches and keeps the raw evidence.

Use the paired request ratio for short requests and the paired decode ratio for sustained generation. Keep ordinary decoding if speculation consistently takes longer. Look at the per-prompt samples and repeat the test if a small apparent gain could be timing noise. Check quality and sustained CPU measurements before considering a custom kernel.

## Measurement details

- Each mode gets a short untimed warm-up for each of code, reasoning and prose. Timed runs rotate the three modes across prompts and repeats. Three repeats give every mode each position once per prompt.
- The prompts are raw text as in the draft probe. The context capacity is 2,048 tokens. Every trial clears both KV caches. Greedy generation masks end tokens for equal lengths. These are short fixed workloads and do not measure long-context behaviour or answer quality.
- Prefill covers target prompt processing and first-token selection, plus draft prompt processing in speculative modes. Decode times every subsequent token, including proposal generation, verification, greedy selection and cache rollback. The final proposal can be shorter to fit the remaining token budget. The target emits one correction or bonus per pass.
- Decode rate is (tokens − 1) divided by decode seconds. Request rate is tokens divided by prefill plus decode seconds. Model loading, tokenisation and file I/O are excluded. The draft and verification timers exclude some loop overhead. After model inference finishes, a separate process reads a 512 MiB buffer using the same number of threads, sums its contents and verifies the sum. The log records seven timed scans after one warm-up in decimal GB/s. This measures sequential application throughput, which includes thread startup, cache effects and summation. It cannot establish the actual model bandwidth or the hardware peak.
- The CPU drafter is Q8_0. Stage 1 used a floating-point drafter and NF4 target for its router experiment. The CPU trial measures the actual paired GGUF models directly.

Run `python -m unittest test_stage2 -v` for offline summary and integrity checks. The full repository test suite also requires the Stage 1 Python packages.
