# Can one CPU write four paragraphs at once?

**It can, but the reader waits for the first paragraph.** Writing four parts together took 36.65 seconds across six requests, down from 61.62 seconds when written separately. At the two-second mark the reader had seen an average of only 5.7 tokens per reply, compared with 26.7 when the paragraphs were written in order. All six simultaneous replies were incomplete and none passed.

[Explore the delivery timeline](lab.html) · [Plan](plan.md) · [Requests](tasks.json) · [Ratings](review.tsv) · [Results](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## What we built

One model reads a request once. It then writes four parts of one message, covering a decision, the logistics, the duties and a fallback. In one version it writes each part in sequence. In another it predicts one token for each unfinished paragraph in the same CPU operation. Both use the same paragraph instructions. A paragraph sees all the supplied facts but cannot see what the others have written. The reader receives each new stretch of ordered text as soon as it is available.

We also asked the same small model and a larger model to write the whole message directly. We changed a forecast, a passenger count and a museum clearance. Each change affected several parts of the message. The model had to work out the decision. No answers or plans were supplied.

## Measured on a cloud CPU

| Method | Correct decision /6 | Complete without hitting cap /6 | Median first text, s | Total time, s | Median stream, tokens/s | Including wait, tokens/s |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3 0.6B direct | 0 | 6 | 1.18 | 27.33 | 33.1 | 23.2 |
| Four in sequence | 0 | 0 | 1.23 | 61.62 | 29.6 | 25.9 |
| Four together | 1 | 0 | 1.60 | 36.65 | 61.0 | 43.8 |
| Qwen3 4B direct | 4 | 6 | 6.04 | 104.80 | 10.9 | 7.1 |

The stream rate counts later reference tokens after first text until completion. The final column pools all visible reference tokens over total time, including reading, errors and first waits. Each live attempt used one shared AMD EPYC 9V74 VM with four CPU threads. No GPU. Small model Q8_0, larger model Instruct 2507 Q4_K_M. One shuffled run on short prompts. The 4B model is a stronger control. Qualification still requires a separate comparison to Qwen3 30B A3B and measurements on a consumer laptop.

**Where the gain went.** Both paragraph versions avoided processing 3,582 duplicate prompt tokens. Simultaneous generation then saved 40.5% of the serial time, but 1,114 of the 1,600 generated model tokens waited at least one more round for earlier text. The largest queue held 217. A token waited up to 4.83 seconds. The biggest delivery on each request ranged from 142 to 211 reference tokens, far above the eight-token limit. All six lost streaming credit even without considering content.

A [timing calculation](delay.md) asks when a reader could start consuming exactly 100 tokens/s from these recorded deliveries without running out of text. Including completion, the earliest starts ranged from 4.63 to 6.08 seconds, with a median of 4.98 seconds. Every case exceeded the two-second target. This is a projection using existing arrival times. It does not improve the measured rates.

## Why the replies failed

On the wet Friday, the simultaneous writer quoted the rain rule and later assigned the volunteers to an outdoor screening. On the museum request it repeated the conditions for entry but cut off the instructions about what to do during a power failure. Across the six replies it repeated 461 four-word sequences beyond their first appearance. The same model writing directly repeated ten. The direct replies were shorter and often just restated the options.

The [rubric](grade.md) requires a correct decision with a reason, confirmed logistics, assignments, the contingency, internal consistency, usable prose, four paragraphs, 100–160 words, at least 128 visible reference tokens and natural endings. No method passed a complete request. Dropping format, length, stop and prose requirements still leaves zero simultaneous replies and one larger-model reply with all four factual checks. In that larger-model reply the minibus fit exactly, but the message added a mandatory check by both leaders and claimed only the bus was viable. This is a small, strict test. One AI wrote the tasks and graded the distinct replies with method labels hidden. The zero pass rate cannot estimate general capability.

## How fast can the CPU compute?

| Simultaneous branches | 1 | 2 | 4 | 8 | 16 |
|---|---:|---:|---:|---:|---:|
| Combined model tokens/s | 39.4 | 55.2 | 75.0 | 105.8 | 121.4 |

Separate [calibration](recorded/calibration.json) with three fixed-length runs per width. These medians omit the prompt and first prediction, suppress stopping and count every branch immediately. They establish that sharing work can help this CPU, including with eight or more branches. They say nothing about when one person can read a coherent answer.

## What changes when both schedules process the same text?

Ten of 24 corresponding paragraphs differed, changing every assembled answer. We therefore [ran another comparison](replay.md) after the live test. Both schedules processed the same preceding tokens from the serial answers and predicted the next token at every step. Each prediction was logged and the supplied history resumed even after a mismatch.

| Schedule | Decisions including stops | Differences from original serial choices | Inference seconds |
|---|---:|---:|---:|
| Serial | 1,602 | 0 | 57.85 |
| Together | 1,602 | 10 | 36.23 |

[All ten initial differences recurred](comparison.json). The sign of the score difference between the two candidate tokens reversed at each of those positions. For example, in the first message's third paragraph the serial choice led by 0.0024 before falling behind by 0.0346 in the batch. Even with identical preceding text, the schedule affected which word fragment won. The experiment does not identify the exact numerical or implementation cause. A separate isolation check changed just one of four colour prompts and only the corresponding response changed.

The 37.4% time saving for fixed work supports a real computation benefit. The replay uses supplied histories and excludes delivery, so it earns no credit towards the goal.

## Decision

Retire independent paragraphs. Both the wider trial and the separate completion-time test failed. On these requests, sharing work across future paragraphs created a queue and left the model without a common decision. Test selective computation **inside one next-token prediction** instead. Measure how concentrated the feed-forward activity is in a pretrained model, whether the important channels can be identified in advance and what fraction of weight traffic would remain. Reject the idea before building an optimized implementation if even an ideal choice leaves too much work.
