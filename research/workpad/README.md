# Can an ordinary calculator help a small AI explain an answer?

**Hand-written evidence helped. The automatic version fell short.** On 24 requests, adding calculations from the question increased acceptable answers from 8 to 10. Providing the right supporting information by hand raised that to 15. A larger model working alone gave 21. The automatic system missed every case with missing information.

[Inspect all answers and notes offline](lab.html) · [Plan](plan.md) · [Review](review.md) · [Measurements](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## What changed

The [previous design](../transfer/README.md) committed to an answer before explaining it. This time a compact LFM2.5 model was asked to show the calculation or identify the missing fact before deciding. A small [CPU program](quantities.py) extracted quantities, converted units and supplied a possible relationship. It had no reference answer. The writer could check or ignore this note. All decisions were free text. The model and requests also changed, so comparing scores across the two studies would confound several differences.

We tried 12 fictional situations twice each. Changing one detail changed the correct outcome. Four pairs tested ordinary quantities, four required interpreting circumstances such as crossing midnight, and four had one variant where the facts did not settle the question. A full pass required a clear correct conclusion and a sound explanation. Both replies had to pass to earn a pair.

## Live results on a cloud CPU

| Method | Correct choice /24 | Full answer /24 | Pairs /12 | Total seconds | Full answers/min |
|---|---:|---:|---:|---:|---:|
| Small model alone | 10 | 8 | 2 | 35.10 | 13.68 |
| Small model with CPU calculation | 12 | 10 | 3 | 38.44 | 15.61 |
| Large model alone | 22 | 21 | 9 | 153.95 | 8.18 |

The CPU version fixed four answers and broke two. The gain of two answers and one pair fell below the planned three answers and two pairs. It lost the one missing-information answer the small model had handled correctly. It saved 75% of the large model’s time but lost 11 full answers. It cleared only the two time and rate criteria out of six requirements.

Input preparation, including automatic extraction, took 3.74 milliseconds in total for the CPU version. The writer had to read 2,597 input tokens instead of 1,911. Total time increased 9.5%. This single run cannot isolate the effect of the added text from different generations or timing noise.

## What went wrong

- **An accurate calculation can concern the wrong quantities.** An overnight coach from 23:44 to 00:36 takes 52 minutes. The helper computed a same-day difference of 1,388 minutes. The writer repeated it. Both durations exceed 50 minutes, so checking only the final decision would miss the error.
- **The same numbers can mean different things.** A 520 g sack plus 400 g of seed covers a 900 g order. A second sack labelled with a 400 g maximum and no fill amount leaves the answer unknown. The helper gave the same calculation and the writer claimed 920 g in both cases.
- **The writer can reverse correct evidence.** Six 375 mL jars leave a 150 mL shortfall against a 2.4 L order. The writer correctly stated that shortfall and still answered yes.

Before inference we classified 15 notes as relevant, seven as risky and two as absent. On the 15 relevant cases the automatic system passed seven, compared with ten using a hand-written note. On the seven risky cases the automatic system passed one, compared with four using hand-written evidence. Across all 24, a hand-written note fixed seven automatic failures and lost two automatic successes. Seven requests failed with both. Even an improved extractor would leave a problem with how the writer uses evidence.

## Controls with supplied information

| Additional input to the small model | Correct choice /24 | Full answer /24 | Pairs /12 |
|---|---:|---:|---:|
| Correct decision alone | 14 | 8 | 2 |
| Correct supporting note | 15 | 15 | 5 |
| Note from the other version | 8 | 4 | 1 |

These controls used privileged information and cannot count as operational performance. The supplied evidence cleared both development thresholds. Swapping notes caused five new decisions matching the other variant’s answer compared with direct writing. This is a comparison of behaviour under conflicting inputs. It cannot tell us which words the model relied on internally.

## Formatting and the additional trial

The original instruction listed Yes, No and Unknown. Many replies repeated the list. The [primary review](review.tsv) accepted an otherwise clear decision by meaning. That is generous for an assistant expected to communicate clearly. A stricter check rejecting option echoes and mentions of a work note left **one acceptable reply each** for the small model alone, the automatic version and the supplied correct evidence. The larger model kept all 21 passes. The stricter check can reject sensible discussion of a note as well.

During the main trial, after seeing these echoes, we planned an [additional run](extra.md) with two short sentences and no option list. It used the same examples and changed the note instructions too. It is exploratory. It did not replace the main test.

| Plain wording | Full answer /24 | Pairs /12 | Stricter check /24 | Missing facts /4 |
|---|---:|---:|---:|---:|
| Small model alone | 8 | 1 | 8 | 0 |
| With CPU calculation | 10 | 1 | 9 | 0 |
| Correct note supplied | 14 | 4 | 8 | 0 |

The [plain wording results](plain.json) show clearer presentation but no improvement in the automatic system's full-answer count. In both versions the writer sometimes accepted a calculation that conflicted with the question.

## Decision and limits

Retire this calculator as a general reasoning component. It is inexpensive to compute quantities, but selecting the right relationship, identifying missing evidence and explaining a result remain separate problems. Correct supplied evidence is worth keeping as a diagnostic. Further tuning these examples would give weak evidence about general intelligence.

One analyst designed the tasks and graded 205 distinct question and response combinations across 216 calls, with method labels, notes and times hidden. The wording sometimes reveals a method. The main trial included one shuffled run per method and request, with greedy decoding up to 96 native tokens. No main reply reached the limit. The program timed preparation through receipt of the complete response. It did not measure sustained streaming. The automatic version averaged 20.21 visible reference tokens per second including prompt processing and errors. No consumer laptop or independent quality test took place.

Hardware was an AMD EPYC 9V74 cloud VM with a four-CPU quota and 16 GiB RAM limit, four model threads and no GPU. llama.cpp b8180 with LFM2.5-1.2B-Instruct Q4_0 revision `8ed288026e23958ad9dfa92d53ed773a8eee7125` and Qwen3-4B-Instruct-2507 Q4_K_M revision `a06e946bb6b655725eafa393f4a9745d460374c9`.

**Next direction** · The larger model did better on this task. Investigate whether it needs all its layers for every token of an answer. Measure how early its choice becomes stable across unfamiliar writing, code and reasoning. Include the cost of detecting when to stop and test the optimistic limit before investing in a faster implementation.
