# CPU MoE Lab

Stage 1 tests whether a sparse language model can preserve quality at low bit widths while reducing memory traffic on a laptop CPU. The notebook measures model behaviour on a GPU and estimates laptop throughput.

## Run on Colab Pro

[Open the Pro validation branch in Colab](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/stage1-colab-pro/stage1_cpu_llm_validation.ipynb) or [open main](https://colab.research.google.com/github/aashtonnz/cpu-moe-lab/blob/main/stage1_cpu_llm_validation.ipynb). Prefer an A100 for memory headroom. An L4 also selects the Pro profile. Check the hardware summary for Qwen3-30B-A3B-Instruct-2507 and Qwen3-0.6B. A T4 selects the smaller OLMoE profile without a neural drafter.

Use a fresh runtime and run all cells. Keep the downloaded `stage1_results.zip` with the commit ID and GPU name. The archive contains compression and routing data, a forecast CSV, a dashboard and a verdict.

**Generated Python is off by default.** The preliminary run uses 15 prompts. The full 20-prompt run executes generated code with access to the runtime. Only enable `ALLOW_GENERATED_PYTHON` in a disposable, isolated environment without secrets or mounted storage. The subprocess timeout does not provide security isolation.

## Interpret the results

- Compare each quantisation with Q4. A candidate must retain at least 85% of the Q4 pass rate with at most 10% loops. Check absolute scores too.
- The router trace estimates expert reads over five and seven positions for four and six draft tokens respectively. Actual speculative branches can differ.
- Scenario A uses observed output tokens per pass when available. Otherwise it assumes 55% conditional acceptance. Scenario B assumes 80% acceptance, 1.6 bits per expert weight and projected pruning savings. Both omit draft latency. GPU reference lines are illustrative.

## Offline checks

With Python 3.10+, pandas, NumPy and Matplotlib installed, run `MPLBACKEND=Agg python -m unittest -v`. Synthetic traces exercise the forecast and export path without downloading models.

See the [task board](TASKS.md) and [risks](RISKS.md).
