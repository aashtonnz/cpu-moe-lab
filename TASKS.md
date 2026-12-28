# Tasks

Last updated 2026-12-28 (UTC)
Follows task board v1.14 through changelog entry 44. See [Risks](RISKS.md).

Prioritise reproducible evidence before kernel development.

## Doing

The initial CPU comparisons are complete. Ordinary decoding remains the default.

## Waiting on you

Nothing pending. The remote benchmark replaces the request for a local run.

## Next

- T-17 Compare full responses across shared instruction lengths and batch boundaries. Check correctness before enabling reuse outside the experiment.

- T-15 Diagnose divergent token IDs across batch sizes before relying on any mismatched timing pairs.

- T-13 Record full responses and stop reasons in a larger reasoning test before choosing a quality floor.
- T-05 Validate the full coding suite in an isolated disposable environment.
- T-14 Revise forecast inputs to reflect actual expert tensor sizes and include measured draft costs.
- T-07 Have an independent reviewer check the results, model assumptions and decision criteria.
- T-08 Decide whether quality, locality and end-to-end speed warrant a custom kernel. If inconclusive, revise the experiment first.

## Later / ideas

- Validate laptop-specific forecasts on representative hardware if available. Cloud results cover the assigned VM only.

- Evaluate a Vec-LUT kernel and auto-profiler if Stage 2 passes review.

## Done

- T-16 Ran 27 [shared instruction trials](bench/prefix.md) on the cloud CPU. Reuse matched all nine two-part reference outputs and reduced median paired session time by 31.8%. Only three outputs matched the single-batch method. 2026-12-28.

- T-06 Completed 27 longer [CPU trials](bench/cloud.md#longer-cloud-run--64-tokens) and added a [Colab CPU runner](stage2_cpu_colab.ipynb). Ordinary decoding won all nine exact pairs. 2026-12-28.

- T-12 Ran 27 [cloud CPU trials](bench/cloud.md). All token sequences matched and ordinary decoding won 17 of 18 paired comparisons. 2026-12-28.

- T-04 Checked the Stage 1 archive for prompt coverage, model formats, routing and draft yield. The [CPU comparison](bench/README.md) uses IQ3 as the candidate. 2026-12-28.
- T-03 Completed the preliminary [Colab validation](stage1_cpu_llm_validation.ipynb) on an L4. The full coding test remains open. 2026-12-28.

- T-11 Updated [Cell 6](stage1_cpu_llm_validation.ipynb) to reduce CUDA fragmentation after an L4 load failed. Eleven [offline checks](test_stage1.py) and a miniature CPU run passed. 2026-12-28.

- T-10 Isolated the Test 2 loader, checked 4-bit expert conversion and tested a small CPU Qwen MoE with a drafter. Nine [offline tests](test_stage1.py) passed on 2026-12-28.

- T-09 Fixed busy-port startup and preserved downloads after failures. Seven [offline tests](test_stage1.py) passed on 2026-12-28.

- T-02 Corrected the [forecast](stage1_cpu_llm_validation.ipynb) and passed five [offline checks](test_stage1.py) on 2026-12-28.
- T-01 Set up [project instructions](AGENTS.md), this board and the [risk list](RISKS.md) on 2026-12-28.
