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

## Longer cloud run · 64 tokens

The [browser notebook](../stage2_cpu_colab.ipynb) pins the same driver used for this run, commit `bc444bedfbde66283e0574beafe947a3c05af15a`. The 64-token workload ran on the Linux cloud VM with four threads and three repeats of each prompt. Both thread count and generation length changed from the first trial. Compare modes within this run.

| Mode | Median decode tokens/s, all trials | Exact pairs | Median decode ratio, exact pairs only | Median request ratio, exact pairs only |
|---|---:|---:|---:|---:|
| Ordinary | 6.86 | Reference | 1.000 | 1.000 |
| Two proposals | 5.05 | 6/9 | 0.674 | 0.722 |
| Four proposals | 3.41 | 3/9 | 0.506 | 0.578 |

**Keep ordinary decoding on this host.** It won every exact pair. Even the verification portion alone took longer than ordinary decoding in all nine exact pairs. The median sequential read probe was 24.20 GB/s and peak process RSS was 13.0 GiB.

The three repeats agreed within each prompt and mode. Both speculative modes matched on code. Two proposals also matched on prose. The first mismatches were token 17 for reasoning with two proposals, token 62 for reasoning with four and token 34 for prose with four. Only the code prompt matched across all modes. These are repeated timings on a small sample, so the ratios have limited scope.

A separate target-only check replayed the reasoning prompt followed by its first 16 fixed output IDs. The model selected ID 990 for token 17 with groups of one or four, and ID 1184 with groups of two, three or five. This reproduced the first divergence without a drafter or any cache rollback. Batching alone can change the greedy winner on this setup. The precise numerical cause and the two later divergences remain open.
