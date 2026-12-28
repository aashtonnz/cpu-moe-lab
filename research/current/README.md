# What still holds?

**Stop the numbered-choice design.** Choosing two names from a note cut Qwen's total time by 20.4%, but it passed 21 of 32 requests. Writing directly passed 26. The two methods delivered almost the same number of acceptable replies per minute. Eight of the eleven failed selections contained the right two values in the wrong roles, including two cases with an unknown.

[Explore all 192 replies](lab.html) · [Plan](plan.md) · [Review](review.tsv) · [Reproduce](reproduce.md) · [Results](results.json)

## From an ordinary note to a sentence

The [previous writer](../binding/README.md) could insert names into a sentence in microseconds if someone gave it the right facts. This time it started with a question and a short note. For example, the question asked for the owner and operator of Beacon Pier.

> The lease separates the two jobs. Beacon Pier is operated by Harrier Estates and owned by Willow Ferries.

Qwen writing directly named the right owner. When asked to choose names from a numbered list, it assigned ownership to Harrier Estates. The writer expressed that mistake clearly. The other version of the note reversed the assignments. The selection system produced exactly the same answer both times.

We created 16 fictional situations with two versions each. The notes used active and passive wording, edits, denials and unconfirmed claims. Each question used a fixed form that named the subject and two properties. A capitalisation rule extracted candidates from the note. It found every one of the 60 required names across the 64 fields. It also offered stray words such as “Until” and “Of”. The remaining four fields required an explicit unknown. The task tests reading in a narrow setting. It provides the question structure and assumes names can be copied from the text.

## Measured on a cloud CPU

| Method | Facts right /32 | Pass /32 | Both versions /16 | Median time | Total seconds | Passes/min |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3 4B selects | 21 | 21 | 8 | 3.28 s | 106.12 | 11.87 |
| Qwen3 4B writes | 29 | 26 | 12 | 4.01 s | 133.31 | 11.70 |
| Liquid 350M selects | 4 | 4 | 0 | 249 ms | 8.31 | 28.88 |
| Liquid 350M writes | 4 | 2 | 0 | 223 ms | 8.39 | 14.30 |
| MiniLM checks claims | 2 | 2 | 0 | 50 ms | 1.69 | 71.04 |
| Supplied answers, writing only | 32 | 32 | 16 | 41 µs | 0.003 | Ineligible |

Passes per minute includes the cost of failures. A fast method that returns 30 errors in 32 attempts is unusable even with a high rate. Every selection error here came from the reader. The shared writer passed every case when given the correct values. This control received privileged information and only measures writing.

| Passed requests by change | Roles /8 | Corrections /8 | Denials and exclusions /8 | Withdrawal pairs /8 | Unconfirmed versions alone /4 |
|---|---:|---:|---:|---:|---:|
| Qwen selects | 6 | 5 | 7 | 3 | 1 |
| Qwen writes | 8 | 6 | 6 | 6 | 2 |
| Liquid selects | 2 | 1 | 0 | 1 | 1 |
| Liquid writes | 2 | 0 | 0 | 0 | 0 |
| MiniLM | 0 | 1 | 0 | 1 | 1 |

One AI reviewer graded 156 distinct replies with method names and timing hidden. Style may reveal the method. Both facts and one or two clear sentences were required. The stricter prose check cost Qwen direct three passes. Its answers included a rejected move, a declined appointment or field labels in place of sentences. Judgements about excess detail can vary. Counting facts alone widens the gap between Qwen direct and selection to eight. These paired examples come from the study author. They are unsuitable for estimating general capability.

## Why faster writing saved so little

The two language models could choose two single digits with one prompt pass and one further pass. For Qwen this reduced generated choices from 596 text tokens to 64 digits across the run. However, listing names and instructions increased its prompt volume from 2,390 to 3,237 tokens. The remaining cost included reading the prompt, selecting and validating the names, and formatting the answer. Only about 3.4 milliseconds of the 106 seconds came after the facts were assembled. The calculation includes both local transport and model time. The run does not isolate the individual causes of the timing difference.

MiniLM took a different route. The writer first made every possible claim using the candidates. A small classifier scored all claims against the note in one batch. It gave two or more candidates at least 80% support for 36 of the 60 known fields. Requiring a clear lead led it to withhold 35 known answers. Even ignoring thresholds, the highest-scoring candidate was correct for only 39 of the 60. Simply lowering the confidence threshold cannot resolve the ranking mistakes.

| Reader | Correct fields /64 | Known marked unknown | Unconfirmed filled in | Wrong name on known field |
|---|---:|---:|---:|---:|
| Qwen | 43 | 3 | 3 | 15 |
| Liquid | 18 | 22 | 3 | 21 |
| MiniLM | 21 | 35 | 2 | 6 |

## Same note, different list order

An [additional run](order.json) reversed only the nonzero choices, keeping “unknown” at zero. We compared the two returned values by name, so a reader that adjusted the digits to keep its answer earned full credit.

| Reader | Both values correct, original | Both correct, reversed | Answer changed | Correct in both orders |
|---|---:|---:|---:|---:|
| Qwen | 21/32 | 20/32 | 14/32 | 15/32 |
| Liquid | 4/32 | 1/32 | 32/32 | 0/32 |

Qwen's total changed by just one, hiding six losses and five recoveries. Three more answers changed between two incorrect versions. Changing the list fixed the Beacon Pier mistake but introduced new ones, including swapping an author and publisher. This was an exploratory second run in a new process. There was no identical-order repeat to estimate run-to-run variability. The comparison concerns the numbered selection prompt only.

## Decision and next experiment

No live reader reached the [advance criteria](plan.md). The leading selection method missed all five requirements for passes, pairs, unknowns, gap from direct Qwen and time saved. Retire numbered selection and independent sentence scoring in this form. Keep the writer as an experimental control. There is little time left to save there for this workload.

Next, test a reader that learns to label the words of the passage with their current roles in a single pass. It should be able to mark a role as absent, preserve where each value came from and update it after a correction. Withhold whole types of phrasing and relationships from training. Compare fresh examples with the direct model and a simple word-position rule. Stop if success depends on a familiar order of names.

This study used a four-CPU cloud allocation. These short answers cannot establish broad intelligence, sustained output speed or performance on consumer hardware. The [joint laptop goal](../goal.md) remains open.

The writer was trained on WebNLG+ from GEM by Castro Ferreira and colleagues (2020), [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See [sources and reproduction instructions](reproduce.md).
