# Risks

Last updated 2026-12-28 (UTC)
Follows risk list v1.1. See [Tasks](TASKS.md).

## R-1 Generated code can access the runtime

The Python subprocess shares filesystem and network access. Keep execution disabled by default. Verify isolation and absence of credentials and mounted storage before the first coding test (T-05).

## R-2 The forecast may overstate laptop performance

Draft latency, cache traffic and achievable bandwidth can dominate. The target assumes 1.6 bits per expert weight and 80% conditional acceptance. Time one draft and verification cycle and compare with the model (T-06).

## R-3 Router traces may misrepresent verification

The trace uses greedy tokens and NF4 weights. Rejected drafts and GGUF weights may route differently. Compare per-domain fan-out and review the effect of the pruning assumption before extrapolating (T-04, T-07).

## R-4 Small samples can hide quality loss

A weak Q4 baseline can make relative thresholds easy to meet. Inspect absolute scores and failed prompts per category before accepting any bit width (T-04, T-05).

## R-5 GPU memory or disk may run out

The pinned loader reached 9 of 16 shards on an L4 with 21.7 GiB initially free, then ran out of memory with 11.92 GiB reserved but unused. The revised worker skips bulk preallocation and requests expandable CUDA segments. Confirm 18,432 four-bit expert projections on the full target and check whether the drafter fits (T-03).

## Settled

- R-7 Colab port 8080 was unavailable. An occupied-port test confirmed automatic fallback and a successful health check on 2026-12-28.

- R-6 The Pro router and GGUF profiles named different models. Both now use Instruct 2507 and the forecast rejects mismatched cached model IDs. 2026-12-28.
