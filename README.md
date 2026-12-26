# cpu-moe-lab

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/main/stage1_cpu_llm_validation.ipynb)

First-principles validation lab for running GPU-class sparse Mixture-of-Experts (MoE) LLMs on typical laptop CPUs.

## Stage 1 Tests (`stage1_cpu_llm_validation.ipynb`)

Before building custom SIMD kernels, Stage 1 measures the three core assumptions inside a single Colab GPU notebook:

1. **Test 1 — The Compression Cliff (4-bit vs. 3-bit vs. 2-bit):** Runs a 20-prompt adversarial stress suite (logic/math, executable Python coding unit tests in an isolated sandbox, strict JSON schema adherence, and repetition-loop traps) via `llama-server` to locate the lowest safe bits-per-weight before quality cracks.
2. **Test 2 — MoE Router Fan-Out & Router-Aware Speculative Pruning:** Traces real `output_router_logits=True` activations across Code, Reasoning, and Prose to measure unique experts loaded per speculative verification window `F(k)` vs. the independent-random bound, tests draft acceptance, and quantifies how much expert-overlap tree pruning (`log(p) - λ · ΔE_new / top_k`) cuts wasted RAM reads.
3. **Test 3 — Laptop CPU Roofline Forecast & Go/No-Go Scorecard:** Feeds the measured safe bit-width, fan-out, and acceptance rates into a memory-bandwidth + Vec-LUT compute roofline model across four laptop classes (`68 GB/s` M1, `100 GB/s` x86 ultrabook, `153 GB/s` M5/Ryzen AI, `200 GB/s` M1 Pro) alongside RTX 5070 Ti reference bands, outputting a 3-panel dashboard and downloading `stage1_results.zip`.

## Quick Start (3 Steps)

1. Click the **Open In Colab** badge above to open `stage1_cpu_llm_validation.ipynb`.
2. Select **Runtime -> Change runtime type**, choose **T4 GPU** (Free tier: `OLMoE-1B-7B-0125-Instruct`) or **L4 / A100 GPU** (Pro tier: `Qwen3-30B-A3B-Instruct-2507` + `Qwen3-0.6B` drafter), and optionally add `HF_TOKEN` under **Secrets** to avoid anonymous Hugging Face rate limits.
3. Click **Runtime -> Run all** (~10–20 min on T4; ~8–15 min on L4/A100). When finished, `stage1_results.zip` downloads automatically.
