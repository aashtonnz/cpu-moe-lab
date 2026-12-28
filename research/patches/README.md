# Can a model save time by writing only the changes?

**Stop this version of sentence editing.** On four small revisions Qwen3 4B saved six seconds in total. It went from three acceptable replies to zero. On the full set it took longer. In one notice the first line correctly moved a workshop to the Rowan Room. The next line told everyone to meet in the Cedar Room.

[Replay all 40 attempts](lab.html) · [Design](plan.md) · [Ratings](review.tsv) · [Results](results.json) · [Reproduce](reproduce.md) · [Research goal](../goal.md)

## What we built

A CPU program keeps the original draft in memory. A model writes just the sentence numbers and their replacements. When the program receives an edit it can deliver the preceding unchanged sentences too. This avoids asking the model to predict every word again. Unlike the [earlier shorthand trial](../spans/README.md), unchanged sentences need no instructions at all. A full rewrite is allowed. An invalid command fails the request, and text already shown stays in the record.

We gave each model the same eight requests for direct writing and editing. We changed the room and contact in a library notice, reassigned volunteer duties, changed a school trip's headcount and asked for a new explanation of a delivery decision. Each scenario has two versions. In one, a volunteer's replacement was still unknown. In another, a smaller group turned a budget shortfall into a surplus. Copying the original draft was a fifth control.

## Measured on one shared cloud CPU

| Method | Accepted /8 | Both versions /4 | Smooth /8 | Median first text, s | Total time, s | Visible tokens/s including wait |
|---|---:|---:|---:|---:|---:|---:|
| Qwen3 4B direct | 4 | 1 | 7 | 8.29 | 176.90 | 6.66 |
| Qwen3 4B edits | 0 | 0 | 0 | 13.69 | 186.37 | 6.75 |
| LFM2.5 350M direct | 0 | 0 | 8 | 0.60 | 10.71 | 60.86 |
| LFM2.5 350M edits | 0 | 0 | 0 | 0.87 | 8.39 | 1.67 |
| Unchanged draft | 0 | 0 | 0 | <0.01 | <0.01 | Single delivery |

The last column counts all visible tokens, including wrong, repeated and unchanged text, divided by total elapsed time. Empty replies are charged through completion. Single-user, four-thread AMD EPYC 9V74, one shuffled pass, warm models. Qwen3 4B Instruct 2507 Q4_K_M and LFM2.5 350M QAD Q4_0. [Versions, hardware and procedure](reproduce.md).

**No reply combined acceptable quality and smooth delivery at 100 tokens/s.** LFM direct managed a median 112.4 visible tokens/s after text began. All eight missed required facts and all eight missed the length threshold. All eight LFM edit scripts were invalid, six showing nothing. Qwen produced five valid scripts. Every Qwen edit delivered at least one burst larger than eight tokens. Some separate writes at finish were only microseconds apart. A rate calculated from that tiny interval says nothing about sustained writing.

A pass requires facts, prose, required wording, valid format, completion, 95–160 words and at least 128 visible reference tokens. Smoothness separately requires multiple deliveries, at most eight tokens per delivery and gaps of at most 250 ms. Only three direct Qwen replies passed both checks. The tenth percentile after giving failures zero was zero for every method. No wider test or laptop claim is justified.

## Why fewer predictions did little

| Four local revisions | Qwen direct | Qwen edits |
|---|---:|---:|
| Prompt tokens | 1,117 | 1,437 |
| Generated model tokens | 560 | 410 |
| Seconds through first model token, summed | 30.39 | 38.40 |
| Seconds remaining, summed | 52.97 | 39.01 |
| Total seconds | 83.36 | 77.41 |
| Median wait for visible text, seconds | 8.02 | 12.21 |
| Accepted replies per minute | 2.16 | 0 |

The longer instructions consumed much of the saving. The program kept 16 sentences automatically. Of 618 output words, 614 matched runs of at least four words in the input. Even the direct model had 504 of 509 such matches. The apparent gain was 7.1%, below the planned 25% minimum. The one factually correct edited revision repeated “the” in the meeting time. Waiving that prose judgement would yield one pass out of the required four and still no smooth stream.

**Correct arithmetic can be lost in editing.** With 28 pupils the coach and admission cost $320 against a $300 budget. Direct Qwen calculated $230 and recommended booking. Its editor got both revised totals right, including the $285 alternative, but numbered new sentences past the six available positions. The program stopped and families lost the permission instructions in both cases.

**The issue extends beyond syntax.** Both Qwen modes recommended delivery before the only key holder arrived in both fresh explanations. The driver could not wait and there was nowhere else to store fruit in the shade. The editor used a full rewrite each time. It kept zero sentences automatically, just as it did on the two budget requests. On the fresh pair, 272 of 301 words fell outside four-word input matches, yet both recommendations failed.

## How far could perfect copying go?

We took the actual direct Qwen replies, including their errors, and [calculated](bound.md) the fewest decisions needed to reproduce each one. In a single decision a hypothetical model can write one literal token or any matching sequence from the draft, update or brief for free beyond that decision. It knows the final answer in advance. This tests the opportunity for exact copying on these texts.

| Requests | Output tokens, A / B | Minimum decisions, A / B | With eight-token limit | With unlimited input and earlier output reuse |
|---|---:|---:|---:|---:|
| Workshop | 134 / 133 | 5 / 5 | 19 / 19 | 5 / 5 |
| Handover | 141 / 152 | 5 / 4 | 20 / 21 | 5 / 4 |
| Budget | 147 / 138 | 46 / 59 | 54 / 65 | 46 / 58 |
| Fresh explanation | 162 / 172 | 117 / 132 | 117 / 132 | 113 / 129 |

For the fresh explanations, even perfect input copying still requires 72–77 decisions/s to produce 100 tokens/s with no startup cost. At each run's average direct decoding cost, that projects to **14.5 and 13.2 tokens/s** with the initial wait removed, or 8.2 and 7.8 including it. These are [projections](bound.json). A different architecture, different wording or cheaper decisions could change them. The measured experiment did not have a perfect copier.

## Decision

Retire sentence scripts as the general writer. Keep the explicit evidence about who did what and which text a reader actually received. Test whether a small recurrent writer can produce fresh words from an occasional internal state of a larger model. Compare against a writer given no state and one given a mismatched state. Count every refresh and the cost of reading the intervening text. Require evidence that useful information survives several generated words before scaling up.

The same AI designed the fictional requests and reviewed the visible answers with method labels hidden. Some methods are easy to infer. One run on eight related requests cannot establish general quality, statistical significance, sustained thermal performance or laptop speed. The [joint evaluation](../benchmark/README.md) still requires the same assistant to pass both quality and speed on representative hardware.
