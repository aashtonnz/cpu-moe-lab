# First CPU trial · 28 December 2026

Ordinary decoding won 17 of 18 paired decode comparisons. Keep it as the default for this configuration. Profile the cost of target verification before trying a larger drafter.

## Scope

This was a short tool validation on an AMD EPYC 9V74 Linux virtual machine with a four-CPU quota and 16 GiB memory limit. We used three threads, 16 generated tokens including the first token, and three repeats per prompt. The [benchmark protocol](README.md) used llama.cpp b8180 with Qwen3-30B-A3B-Instruct-2507 IQ3_XS and Qwen3-0.6B Q8_0. Peak process RSS with both models resident was about 13.0 GiB.

| Mode | Median decode tokens/s | Median request tokens/s | Paired decode ratio | Time in target per output token | Draft time per output token |
|---|---:|---:|---:|---:|---:|
| Ordinary | 5.77 | 2.36 | 1.000 | 188.94 ms | — |
| Two draft tokens | 3.83 | 1.98 | 0.677 | 234.28 ms | 29.07 ms |
| Four draft tokens | 2.67 | 1.69 | 0.477 | 326.01 ms | 44.38 ms |

Every speculative output matched its ordinary counterpart token for token. The two-token mode accepted 51.2% of proposals and emitted 1.875 tokens per verification pass. The four-token mode accepted 30.6% and emitted 1.957. The small extra yield failed to offset the additional work. Even excluding draft time, the pooled target cost per emitted token rose in both modes.

The separate 512 MiB read test had a median of 38.87 GB/s. It does not establish model traffic or the cause of the verification cost. The Stage 1 ultrabook scenario assumed 82 GB/s of usable bandwidth. This cloud trial cannot validate a laptop forecast. Repeated runs of three prompts measure timing variability on those inputs, with limited evidence about other workloads.

## Reproduce the workload

```sh
python stage2.py --download --threads 3 --tokens 16 --repeats 3
```

Follow with a longer test on a laptop, keeping the power mode and thread count fixed. Compare matched outputs and both decode and request rates. The timing trial does not grade answer quality.
