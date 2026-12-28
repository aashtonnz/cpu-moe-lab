# Can compiler or thread settings speed up IQ3 generation?

**Keep the current CPU settings.** Both builds produced the same 32 output tokens on each of the six paired comparisons. The change in median speed was small, and the alternative lost both reasoning trials.

## Measured on the cloud CPU

| CPU backend | Median generation rate | Exact pairs |
|---|---:|---:|
| OpenMP, current default | 6.76 tokens/s | Reference |
| Persistent llama.cpp worker pool, OpenMP disabled | 6.78 tokens/s | 6/6 |

The pool won four of six pairs. The median of the individual speed ratios was 1.009 for generation and 1.003 including prompt processing. The reasoning ratios were 0.917 and 0.853. Pooling all 186 timed tokens per method gave 6.72 tokens/s for OpenMP and 6.54 for the worker pool. Scheduling and host load could account for small differences on this shared machine.

On 28 December 2026 we used a Linux AMD EPYC 9V74 VM with a four-CPU quota, four threads, 16 GiB RAM, GCC 14.2 and llama.cpp b8180. Both builds used the [Qwen3-30B-A3B-Instruct-2507 IQ3_XS reference](https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/tree/6c6e8692f43e4ca663f7ece8229a1361090d3a4c). Each trial started a fresh CPU process with a separate warm-up and an empty prompt cache. We reversed the order for each question on the second round. The test used the Stage 2 code, reasoning and prose prompts and greedy selection with end tokens suppressed. Decode rate counts the 31 tokens after the first. Request time adds prompt evaluation and first token selection. Both exclude process start, loading, tokenisation and warm-up.

### Reproduce the comparison

Use a Linux GCC build with GNU OpenMP, CMake and the [Stage 2 prerequisites](README.md). The first command verifies or downloads the target, about 11.86 GiB. Use a new output directory.

```sh
python -c 'from stage2 import ROOT, MODELS, prepare; prepare(ROOT / "models", MODELS[0], True)'
bash experiments/workers.sh
python workers.py stage2-runs/workers
python compare_workers.py stage2-runs/workers
```

### Separate compiler check

The exploratory single-thread test used the existing llama.cpp dot products with real expert weights, one synthetic input vector per shape and ten timed sweeps per build after warm-up. Each sweep used the first 64 experts in the first tensor of that format and row length. Every output float matched the default bit for bit. Values are median nanoseconds per row. Lower is faster.

| Format and row length | GCC 14 default O3 | GCC O2 | GCC O3 extra unrolling | Clang 19 O3 | Clang O3 unrolling off |
|---|---:|---:|---:|---:|---:|
| IQ3_XXS 2048 | 223.7 | 225.5 | 248.5 | 264.0 | 267.2 |
| IQ3_S 2048 | 255.0 | 268.9 | 267.1 | 256.1 | 247.9 |
| IQ3_S 768 | 99.8 | 105.8 | 99.6 | 96.7 | 95.0 |

No compiler setting won across all three shapes. The isolated measurements exclude routing, attention and worker coordination. They cannot establish the speed of complete responses.

## Independent review and decision

A separate AI reviewer checked the Stage 1 archive, individual previews, model tensor inventory, paired Stage 2 timings and output IDs. The original forecast overstated active expert weights, omitted draft latency and used hypothetical compression and acceptance to score speed. A numeric scoring error also let a fractional answer pass as an integer. The original archive retains just 200 characters per answer, so its quality scores remain historical and preliminary. The revised notebook retains full answers and finish reasons, checks complete final answers and flags category scores below 85% of the Q4 score for review. Future tests require the requested final-answer marker for reasoning prompts. Replies stopped by the length limit or content filter fail and are flagged for review. No old answer was rescored. A fresh second reviewer reproduced the worker timings, IQ3 sizes and forecast and identified the incomplete-response and formatting cases covered by the added checks.

The CPU evidence supports further tests of ordinary decoding. Defer a custom kernel. Speculation lost all nine exact longer pairs, and the observed expert overlap comes from NF4 traces. The experiment did not establish the memory traffic of the CPU IQ3 model. The next useful measurement is how many bytes the CPU fetches per generated token on representative hardware, alongside complete-answer quality checks.

### Corrected projection for the archived run

Using the actual IQ3 reference file, the 8 of 128 active experts account for 1.812 billion weights, down from the earlier assumption of 2.97 billion. Their share of the file is 736,100,352 bytes per token. The shared tensors add 819,181,568 bytes including the output head and excluding the input embedding table. These are tensor sizes. The amount read from RAM depends on caching and the implementation.

The revised experiment assumes one read per needed tensor, 256 MB of context traffic, 82 GB/s usable bandwidth on the nominal 100 GB/s profile and the notebook's assumed compute limit. For four drafts it uses the archived NF4 fan-out ratio of 2.7239 and yield of 2.231 tokens per pass.

| Scenario | Estimated tokens/s |
|---|---:|
| Ordinary generation | 45.27 |
| Four drafts with drafting time excluded | 59.39 |
| Four drafts assuming the cloud drafter cost | 16.87 |

The last row adds 94.66 ms per pass, measured on the Q8_0 drafter in the three exact 64-token code pairs (75 passes). The last pass can be shorter. Those CPU runs averaged 3.88 proposals and 2.52 output tokens per pass. The sensitivity calculation keeps the original GPU yield of 2.231 and varies only draft time. It mixes a cloud timing with a hypothetical laptop and a separate GPU routing trace to show sensitivity. None of these values is a measured laptop speed. The revised notebook leaves laptop speed unverified. The earlier 151.87 tokens/s scenario should be retired.
