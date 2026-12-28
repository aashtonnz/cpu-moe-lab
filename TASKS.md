# Tasks

Last updated 2026-12-28 (UTC)
Follows task board v1.14 through changelog entry 44. See [Risks](RISKS.md).

Prioritise reproducible evidence before kernel development.

## Doing

No active GPU run.

## Waiting on you

- T-03 Colab Pro validation. Resume [Cell 6](README.md#resume-after-a-test-2-loading-failure) in the existing runtime and share stage1_results.zip with the GPU name. Start with the default preliminary run. Raised 2026-12-28.

## Next

- T-04 Check the archive for missing prompts, quantisation substitutions, router coverage and draft yield.
- T-05 Validate the full coding suite in an isolated disposable environment.
- T-06 Measure draft overhead and compare observed throughput with the forecast on a representative laptop.
- T-07 Have an independent reviewer check the results, model assumptions and decision criteria.
- T-08 Decide whether the quality, locality and speed evidence warrants Stage 2. If inconclusive, revise the experiment first.

## Later / ideas

- Evaluate a Vec-LUT kernel and auto-profiler if Stage 2 passes review.

## Done

- T-11 Updated [Cell 6](stage1_cpu_llm_validation.ipynb) to reduce CUDA fragmentation after an L4 load failed. Eleven [offline checks](test_stage1.py) and a miniature CPU run passed. Full L4 validation remains in T-03. 2026-12-28.

- T-10 Isolated the Test 2 loader, checked 4-bit expert conversion and tested a small CPU Qwen MoE with a drafter. Nine [offline tests](test_stage1.py) passed on 2026-12-28.

- T-09 Fixed busy-port startup and preserved downloads after failures. Seven [offline tests](test_stage1.py) passed on 2026-12-28.

- T-02 Corrected the [forecast](stage1_cpu_llm_validation.ipynb) and passed five [offline checks](test_stage1.py) on 2026-12-28.
- T-01 Set up [project instructions](AGENTS.md), this board and the [risk list](RISKS.md) on 2026-12-28.
