# Can a small writer turn a correct plan into useful prose?

**SmolLM2 cleared 100 visible tokens/s on all six direct requests. Every reply contained a factual error or omitted required information.** Two versions of a planner and writer also failed, including the one given correct facts and calculations in advance. We are stopping this approach with these unmodified writers.

[Compare every message and plan offline](lab.html) · [Inputs](tasks.json) · [Study plan](plan.md) · [Judgements](review.tsv) · [Results](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## What we built

A small model handles the wording. A larger model can first decide what matters and pass along a short record. This gives the larger model a chance to reason once per answer. The smaller one still has to keep the facts intact throughout the message.

Our CPU prototype keeps all three models in memory. SmolLM2 135M and Liquid LFM2.5 350M each wrote from three kinds of input. **Direct** uses the original notes. **Given** replaces them with a hand-checked record containing the correct conclusions. This is a privileged diagnostic. **Live** replaces them with a record generated from scratch by Qwen3 4B. Both live systems pay for planning on every request. We also asked Qwen to write directly.

We used three new pairs of requests. The forecast changes the meeting place for a museum workshop. Two more guests bringing lunch move a picnic order from over budget to under. A contractor either confirms a repair start time or withdraws it without offering a replacement. Each reply must be a complete, useful 100–160 word message containing at least 128 common reference tokens.

## Measured speed

| Method | Median writing tokens/s | Slowest writing tokens/s | Requests at 100 /6 | Median wait for first text, s | Overall tokens/s |
|---|---:|---:|---:|---:|---:|
| Smol direct | 128.12 | 117.29 | 6 | 0.25 | 109.28 |
| Smol given | 129.81 | 85.52 | 5 | 0.23 | 108.03 |
| Smol live | 92.65 | 68.26 | 3 | 12.19 | 16.71 |
| Liquid direct | 100.12 | 74.69 | 3 | 0.30 | 64.18 |
| Liquid given | 106.78 | 78.28 | 4 | 0.26 | 69.52 |
| Liquid live | 104.39 | 91.84 | 4 | 10.58 | 5.03 |
| Qwen direct | 10.13 | 9.22 | 0 | 4.29 | 7.62 |

Raw writing speed excludes the initial wait and first visible delivery. Overall divides total visible tokens by total elapsed seconds from request to completion. Both count erroneous and repeated text. The slowest request is also the nearest-rank tenth percentile in this six-case screen. The 100 column counts raw writing rates only. **No method passed the combined speed and quality screen.**

Single-user inference on a four-thread AMD EPYC 9V74 cloud VM, 16 GiB memory limit, no GPU. Loading the three models took 5.01 seconds. All were warm for the test. A Python client recorded each token's arrival over a pipe. One run per request. The six Smol direct answers took just 12.42 seconds altogether. This short sample cannot establish sustained speed on consumer hardware.

## Where the answers failed

| Method | All facts /6 | Useful if length ignored /6 | Within length /6 | Fully accepted /6 |
|---|---:|---:|---:|---:|
| Smol direct | 0 | 0 | 2 | 0 |
| Smol given | 0 | 0 | 0 | 0 |
| Smol live | 0 | 0 | 2 | 0 |
| Liquid direct | 1 | 0 | 0 | 0 |
| Liquid given | 1 | 0 | 0 | 0 |
| Liquid live | 0 | 0 | 0 | 0 |
| Qwen direct | 3 | 3 | 1 | 1 |

One reviewer saw each distinct reply with the method label hidden. Some styles and signatures were recognisable. Facts requires correct, complete information and advice without inventions. Useful also requires a finished message free from distracting repetition or commentary. The final column additionally requires both length constraints. With no length requirement, three Qwen messages pass and the smaller writers still have none. Even if we also disregard presentation, only two of 36 small-writer messages retained all the facts.

- **A wrong answer can arrive very quickly.** In the wet-weather case Smol given wrote that families should meet at an armory. The supplied record explicitly said museum atrium. In the direct catering case Smol repeated four-word sequences 221 times across overlapping windows before hitting the generation limit. This makes its raw throughput a poor measure of useful progress.
- **A correct record can stay a record.** Liquid given correctly repeated the calculation for 24 boxes, the $202 total and $8 margin. It returned 17 words of fields in place of a recommendation. In the other version it turned 26 boxes into a $26 unit price and called the $218 order total a delivery fee.
- **The stronger baseline also fell short.** Qwen direct handled both budget calculations, but wrote only 73 and 90 words. The lift message after the withdrawal passed. The other lift message promised updates despite the instruction to avoid promises. Both museum replies offered extra tools the notes did not establish. These judgements are available for inspection.

## How much did planning help?

Qwen produced the same record for both writers on each case. All six distinct [live plans](plans.tsv) lost a required detail or introduced an error even though every plan reached a natural stop. Both museum plans left out Saturday. For the smaller order, Qwen calculated 24 × 8 + 10 as 194. Because the writer received only the brief and record, it had no reliable way to recover an omitted fact.

The 12 planner calls cost 8.72–13.38 seconds each. They took 71.81 of 89.77 seconds for Smol live and 62.93 of 68.17 seconds for Liquid live. Reading the original notes and generating the entire message directly with Qwen took 97.72 seconds across six requests. Any speed saving came with a loss of quality. The live versions missed the two-second first-text target even before writing began.

## Research decision

Keep the small models as speed baselines. Stop treating fluent writing from a plan as an easy step. The next architecture should let a learned component choose the wording and order of facts while a separate operation binds names, numbers and relationships to their source. Test on unfamiliar inputs, including changed values, reversed roles and missing facts. A method that prints every value but attaches it to the wrong person must fail. Compare with direct neural writing and account for every stage.

This is a narrow test of three checkpoints and one way to pass information. The supplied records change both the format and content of the input. Other formats, training and hardware could behave differently. The study used short contexts and one reviewer. It does not replace the [joint benchmark](../benchmark/README.md), which includes sustained writing, a stronger quality reference and real laptop measurements on the same system.

[Model revisions, timing rules and commands](reproduce.md)
