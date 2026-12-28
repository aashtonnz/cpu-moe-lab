# Who did what?

**Keep references to the source values when writing short factual descriptions.** A small program learned how to turn facts into sentences. It preserved the meaning in 35 of 36 descriptions and passed the writing check as well in 29. Qwen3 4B passed 32. The program took a median 13 microseconds to compose a description on a cloud CPU. Every system started with the facts already identified. Understanding the request and finding the right facts remain open problems.

[Compare all 180 responses offline](lab.html) · [Review decisions](review.tsv) · [Run the study and check the licences](reproduce.md)

## How it works

The [earlier small writers](../writers/README.md) lost important facts even with correct plans. This time the writer learns the words around two references. Seven distinct training pairs supported the wording “[subject] is owned by [value]”. The program uses those two roles to insert the original names when it writes. It can join adjacent clauses that begin with the same subject. Reversing the ownership and updating the location record produced these answers.

> Cedar Lab is located in Aster Bay and is owned by Vale Trust.

> Vale Trust is located in Aster Bay and is owned by Cedar Lab.

The [learner](learn99.py) used 13,211 English WebNLG training records from 16 topics. It found a reusable phrase for 147 of 372 relationships and learned a general form, “the [property] of [subject] is [value]”, supported by 76 different properties. The grouping rules, sentence joining and handling of explicit unknowns are hand-written. The writer also learns which property tends to come first when describing one subject. It changed the input order on nine of 36 requests. Both versions used the same ordering, so we cannot isolate its benefit.

## Measured on 36 short requests

Twelve pairs of fictional records changed roles, values or the availability of a detail. Each pair contributes two requests. Another twelve came from three public topics absent during training. Each request has two or three facts. A pass requires accurate, complete meaning, usable English sentences and a finished answer. Both variants must pass to earn a pair.

| Writer | Facts right /36 | Pass /36 | Role cases /8 | Value cases /8 | Missing-detail cases /8 | Pairs /12 | New topics /12 | Median reply time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Learned phrases | 35 | 29 | 8 | 8 | 4 | 10 | 9 | 13.0 µs |
| General form only | 36 | 10 | 6 | 0 | 2 | 4 | 2 | 13.2 µs |
| Plain list | 36 | 0 | 0 | 0 | 0 | 0 | 0 | 0.88 µs |
| Liquid LFM2.5 350M | 13 | 8 | 3 | 2 | 2 | 2 | 1 | 378 ms |
| Qwen3 4B Instruct 2507 | 33 | 32 | 8 | 6 | 8 | 11 | 10 | 4.87 s |

The [study plan](plan.md) required 18/24 fictional cases, including 6/8 role cases, and 6/12 public cases to retain a component. The learned writer scored 20, 8 and 9. All four misses in the missing-detail pairs were repetitive wording. All four explicit unknowns were preserved. Direct model generation includes prompt processing and local communication. The program returns the entire string in memory. None of these latencies establishes sustained writing speed.

### How much does the grading matter?

One AI reviewer graded 136 distinct responses with method names hidden. Styles can reveal the method. The list gets factual credit mechanically. The more specific [grading rules](grade.md) were written after launch, before revealing the results. This small sample cannot establish equivalence with Qwen. In particular, the review treated a resale price as insufficient evidence that a sale happened, costing Qwen two passes.

The original rule rejects three consecutive sentences repeating the same construction. In a [second analysis](sensitivity.json), allowing that repetition raised the learned writer from 29 to 34 and the general form from 10 to 30. Qwen stayed at 32. The difference between the two programs shrank from 19 to four, all on the public examples. Both passed every fictional request under that relaxed rule. The learned wording helped with relationships such as “starred in” and “was preceded by”. It also introduced a false claim.

### Why exact copying falls short

The writer said Lady Anne Monson “lives in India” and then gave her death date in 1776. It copied all the values correctly. A [follow-up check](coverage.json) found that all eight test records combining a death date and residence for the same person used the problematic present tense. **All eight concern one person.** No training record combined those facts. A second failure, “The known for of Darinka Dentcheva”, shows what happens when the general form treats a verb phrase as a noun.

| Automatic check on the entire public test split | Familiar topics | New topics |
|---|---:|---:|
| Records containing all source names and values in the output | 966/966 | 813/813 |
| Complete records repeated from training | 0 | 0 |
| Facts repeated from training | 2,046/3,327 | 19/2,312 |
| Facts with a relationship absent in training | 86/3,327 | 856/2,312 |
| Facts using a relationship-specific phrase | 2,470/3,327 | 1,102/2,312 |
| Records using only relationship-specific phrases | 475/966 | 239/813 |
| Eligible comparisons with a learned ordering preference | 3,355/4,539 | 333/2,557 |
| Preference agrees with reference, where available | 2,248/3,355 | 220/333 |

The automatic checks only establish string coverage and the availability of wording and ordering evidence. Multiple references can supply ordering observations for a record. The comparison checks individual preferences before grouping. Only twelve public descriptions received a semantic review.

## Decision

Retain the source references for short descriptions. Stop expanding the phrase table for now. Most of its measured advantage depends on a style preference. The next experiment should start with ordinary English, infer the current relationships and preserve the supporting spans through writing. Compare the complete system against direct answers on fresh reversals, corrections and withdrawals, charging for every reading and verification step. A wrong interpretation can produce a perfectly fluent error.

This trial used a four-CPU cloud allocation. The [joint goal](../goal.md) still requires one assistant to sustain 100 visible tokens/s on consumer laptop hardware while matching a capable model on unfamiliar, general tasks.

Public examples adapted from WebNLG+ by Castro Ferreira and colleagues (2020) via GEM under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See [sources and modifications](reproduce.md) for noncommercial research use.
