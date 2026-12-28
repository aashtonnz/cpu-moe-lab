# When should a fast reader refuse to calculate?

**Stop using strict word matches to decide whether enough evidence exists.** On eight new workplace notes, the reader correctly withheld every answer that needed a missing number. It also declined 14 of 32 calculations with complete information. On 62 public questions it solved only four. The earlier learned reader solved 47.

[Explore the answers](lab.html) · [Run the prototype](reproduce.md) · [Plan](plan.md) · [Measurements](results.json) · [Goal](../goal.md)

## Why this experiment matters

The [previous reader](../quantities/README.md) often picked the right numbers in a single model pass. When a number disappeared, it picked something else. We tried a different way to store facts. A small CPU program records each quantity with nearby words, possible names, units, times and the position of the evidence. On each request it reuses the analysis of unchanged sentences. It drops old entries, recalculates positions and builds a word index for the current text.

The [program](index104.py) breaks the question into two searches. For example, one note says Lena shipped 42 parcels on Monday, Omar shipped 23 and Jules shipped 36. The reader looks up Lena and Omar separately, requiring Monday and parcels on both sides. It returns 19. When Omar's sentence disappears, it returns UNKNOWN. The previous reader and a version forced to pick two numbers both choose Jules instead, returning six.

This is a hand-written method for finding words and their local context. The inferred labels sometimes misidentify who or what a quantity describes. No field labels, task identifiers or reference answers are passed to the reader. A separate MiniLM model handles ordinary reading questions in all three index variants. There is no generative model in those paths.

## Measured on eight fictional notes

Each note had a calculation, a different question, a swap of values, an irrelevant change, a withdrawal and a reading question. Every method saw the same 48 requests. Warm, single-user cloud CPU time includes reading, building and updating the index, composing answers and all mistakes.

| System | Exact /48 | With correct equations /48 | Complete calculations /32¹ | Missing /8 | Lookups /8 | Total time |
|---|---:|---:|---:|---:|---:|---:|
| Strict index | 34 | 34 | 18 | 8 | 8 | 0.605 s |
| Rebuild index every turn | 34 | 34 | 18 | 8 | 8 | 0.565 s |
| Force a pair | 37 | 37 | 29 | 0 | 8 | 0.541 s |
| T-103 learned reader | 33 | 33 | 24 | 1 | 8 | 1.738 s |
| Qwen3 4B | 22 | 43 | 32 | 3 | 8 | 187.396 s |

¹ Counts completed, correct equations as answers. The primary exact rule required the number alone. Qwen gave 21 additional correct equations. We checked the operation, both numbers and the result. Giving those replies credit reverses the main quality comparison. The interactive view opens with equations counted and offers the exact rule too.

The strict index passed all six requests on four documents. Qwen passed three complete documents when correct equations counted. The strict index had already failed on the original question in four of the eight withdrawal cases. Its perfect withdrawal score alone overstates its ability to notice a change.

On a school attendance question it required the word “session” twice, missing the “morning briefing”. At the service desk it failed to carry the shared description of requests across a list. In “Pier A” it discarded the letter A as an article. Simple wording changes can turn available evidence into an apparent omission.

## Does memory buy useful time?

The strict index reused 107 of 194 sentence records. Rebuilding every turn reproduced all selected values and answers. In a [separate timing check](bench.json), we repeated the 40 arithmetic requests 24 times with each method, alternating their order. The median total fell from 4.57 to 3.16 ms. Reuse was faster in 23 of 24 cycles.

The one-pass run with ordinary lookups included took slightly longer with reuse. Neural reading dominated the time. The strict index had a median of 0.098 ms and a 90th percentile of 50.1 ms, compared with 34.7 and 45.9 ms for T-103. A fast arithmetic median gives a misleading impression of the experience across tasks. Qwen had a median of 3.30 s and a 90th percentile of 6.02 s. It reused 1,728 of 5,494 input positions. These are shared cloud measurements and include no long-form writing.

## Public transfer and a deletion check

We screened DROP validation for previously unused sections, arithmetic wording and one matching numerical program. We used all 62 qualifying questions from 37 passages. Some questions are really counting or comparison problems where arithmetic happens to give the same answer. Treat this as a filtered reading diagnostic. Public material may be familiar from pretraining.

| Reader | Correct /62 | Declined /62 | Median reply time |
|---|---:|---:|---:|
| Strict index | 4 | 58 | 0.52 ms |
| Force a pair | 37 | 0 | 0.62 ms |
| T-103 learned reader | 47 | 0 | 205 ms |

Only six public items went to Qwen, chosen by question ID with distinct sections. It passed one with exact formatting and three with correct equations included. On the same six, the strict reader passed zero, forced selection three and T-103 two. This tiny subset cannot rank the models.

In an [exploratory control](removal.md), we blanked one number used by the unique program, then separately blanked a different number. We used the same marker in both edits. A complete pass required the original and irrelevant edit to use the expected numbers and the other edit to trigger UNKNOWN.

| Policy | Original /62 | Irrelevant edit /62 | Withheld on relevant edit /62 | All three /62 |
|---|---:|---:|---:|---:|
| Strict | 4 | 4 | 62 | 4 |
| Forced when possible | 37 | 37 | 4 | 3 |
| Unique best match for each label | 17 | 17 | 53 | 13 |

The third rule was developed after the initial counts. It correctly handled only two of eight withdrawals back on the workplace set. [Details](removal.json) show all decisions. Artificial blanks may leave clues or allow another solution. They test dependency on the selected numbers.

## Decision and next step

The strict rule missed the required 24 supported calculations, five complete sessions and parity with T-103 on public questions. Stop refining these rules. Keep the code that updates records and their source positions. A reader needs a way to learn what evidence is sufficient across different phrasings.

The [joint goal](../benchmark/README.md) requires the same assistant to produce capable answers and sustain 100 visible tokens/s on consumer hardware. Four very fast answers on a public set will not get us there. Return to the cost of writing. Test whether a model can express several connected sentences as edits to source material, then expand them on a CPU while retaining names, relationships and corrections. Charge every planning and editing step. Report copied and newly generated text separately and include cases requiring original wording.
