# Can a single decision guide a whole answer?

**The larger reader improved decisions, but the smaller writer often failed to explain them.** The combined system made 20 correct choices on 24 requests. Only 13 answers also had a sound explanation. It saved 46% of the larger model’s time but lost four acceptable answers. We are stopping this version of the design.

[Compare the answers offline](lab.html) · [Pre-run plan](plan.md) · [Scores and responses](results.json) · [Judgements](decisions.tsv) · [Reproduction guide](reproduce.md) · [Goal](../goal.md)

## What we built

A strong model reads a question once. A small trained linear function converts its internal state into a single Yes or No. That decision starts the answer. A smaller model sees the original question and that opening, then explains it in its own words. No answer key enters either model. This tests the smallest possible channel between them. The choice is imposed, so whether the writer can support it is the key test.

We fitted two functions on the same 48 labelled examples, one for each model. The second lets us check whether training on the small model alone would work just as well. We then tried 12 unfamiliar situations twice each. One change reverses the answer in every pair. All four methods must choose Yes or No first and then write a reason. A pair passes only if both complete replies are correct.

## Live measurements

| Method | Right choice /24 | Full answer /24 | Both in pair /12 | Total seconds | Full answers/min |
|---|---:|---:|---:|---:|---:|
| Small alone (S) | 16 | 10 | 1 | 26.25 | 22.86 |
| Large alone (B) | 19 | 17 | 7 | 145.50 | 7.01 |
| Trained on small state (W) | 16 | 10 | 1 | 27.35 | 21.94 |
| **Large decision, small writer (L)** | **20** | **13** | **3** | **78.28** | **9.96** |

Relative to the small model, the transfer fixed four answers and broke one. It gained two pairs over both small alternatives. It was still four pairs behind the larger model and delivered fewer than half as many acceptable answers per minute as the small model. It failed two of six [planned requirements](plan.md).

| Full answers by task | Small alone | Large alone | Trained on small | Transfer |
|---|---:|---:|---:|---:|
| Changed facts | 3/8 | 8/8 | 4/8 | 6/8 |
| Numerical reasoning | 3/8 | 3/8 | 3/8 | 3/8 |
| Explain to a reader | 4/8 | 6/8 | 3/8 | 4/8 |

The transfer's net gain over the small model came entirely from changed facts. For example, it correctly followed the harbourmaster's current order on both versions of a pier closure. When a cyclist arrived at 17:06 for a 17:20 ferry with boarding closing 12 minutes early, it gave the right decision but said the cyclist arrived six minutes before departure. The actual interval was fourteen minutes. No live method got both versions of any numerical problem fully right.

The large reading alone consumed 52.95 of the 78.28 seconds. Median time to the opening token was 2.58 seconds, compared with 0.40 for the small model and 2.16 for the large one. Once started, transfer produced 38.98 visible tokens/s pooled across all replies, including errors. These short in-process measurements do not meet the [sustained laptop protocol](../benchmark/README.md).

## What changing the decision can fix

For each request we also ran the small writer twice, once starting with Yes and once with No. The corresponding branches reproduced all 72 small-writer outputs across S, W and L, including stop reasons. This makes it possible to replay a different signal exactly on these requests.

| Signal given to the same writer | Right choice /24 | Full answer /24 | Both in pair /12 |
|---|---:|---:|---:|
| Decision from the other version (X) | 4 | 3 | 0 |
| Large model’s ordinary first choice (F) | 19 | 13 | 3 |
| Correct choice supplied afterwards (C) | 24 | 16 | 6 |

These are untimed diagnostics. Swapping the signal flipped 16 decisions and lost ten acceptable answers. On the numerical tasks, swapping changed nothing. The reader had made the same decision on both versions of every numerical question. The large model's ordinary choice differed from the learned signal on only one question, with no difference in full answers. Training this projection added no demonstrated quality benefit over that simpler signal.

**Even a perfect yes-or-no signal left eight explanations unacceptable.** The fixed writer cannot reach the larger model's 17 acceptable answers just by changing the first choice. This conclusion applies to these exact continuations and grades. It says little about a writer given supporting evidence, more time to reason before committing, or different training.

## Checks on the decision

- One analyst wrote the cases and assessed 72 distinct replies with methods and timing hidden. Wording can reveal the model. Flipping any one judgement, or ignoring reasoning quality altogether while retaining cutoffs, still left transfer below the planned requirements. [Sensitivity analysis](sensitivity.json)
- A [hindsight comparison](routing.json) allowed free selection between the four live methods with exact knowledge of every outcome and time. At most 18 of 24 full answers were available, just one more than the larger model alone. Even the best selection missed six. Choosing which model to call might save time, but these methods share important failures. This calculation is ineligible as a performance result.
- All tasks are short, binary and analyst-written. The large model reached the 64-token cap seven times. Every cutoff failed. A different answer budget or allowing the model to reason before deciding could change the ranking. No independently graded general-quality or consumer-hardware test took place.

One shuffled run, four CPU threads, AMD EPYC 9V74 cloud VM, 16 GiB memory limit, no GPU. llama.cpp b8180 with Qwen3-4B-Instruct-2507 Q4_K_M revision `a06e946bb6b655725eafa393f4a9745d460374c9` and Qwen3-0.6B Q8_0 revision `23749fefcc72300e3a2ad315e1317431b06b590a`. Prompt processing for both models, transfer, writing and failures included. Loading, training and client transport excluded.

## Next experiment

Test a different division of labour. Let ordinary CPU code compute a verifiable intermediate result before a lightweight model commits to a conclusion. Give the writer the quantities, units and relationship it needs to check, then ask for an explanation and a decision. Vary the evidence independently of the question and include cases where a requested calculation is irrelevant or unsupported. Separate the value of perfect evidence from the cost and errors of obtaining it.
