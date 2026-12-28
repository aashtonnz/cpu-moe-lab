# Can a small reader learn when and what to calculate?

**It found the right numbers in 26 of 30 calculations. It also calculated ten answers after a required number was removed.** Keep the one-pass calculation as a research component. Retire this design as a standalone decision maker.

[Explore the 150 replies](lab.html) · [Plan](plan.md) · [Measurements](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## A calculation learned from final answers

In the [last trial](../evidence/README.md), the reader sometimes copied two dates when asked for the years between them. We added a small network that makes a decision from a single reading of the question and document. It can use the existing answer, report missing evidence, add two numbers or find their absolute difference. In the last two cases it selects two positions in the passage. A CPU executes the operation directly. This avoids generating intermediate words. The network and original reader work together without calling Qwen.

We froze deepset MiniLM and trained 116,454 new parameters on 1,905 examples built from DROP training questions. We inferred possible calculations from the final answer. Several pairs could produce it on 286 examples, so the training objective accepts any of those pairs. This does not guarantee the relationship is meaningful. The training set included 320 examples with a quantity artificially withheld.

## Measured on a cloud CPU

We tested six previously unused DROP validation passages and four new fictional scenarios. Each had a lookup and four versions of the same arithmetic question. Each call used fresh context, with one user and four CPU threads. A correct numerical reply had to use the requested short format. We timed each complete answer with the models loaded, including mistakes.

| System | Exact answers | Median | 90th percentile | Total for 50 |
|---|---:|---:|---:|---:|
| MiniLM alone | 9/50 | 58.2 ms | 95.0 ms | 3.05 s |
| Learned reader | 33/50 | 69.4 ms | 118.2 ms | 3.78 s |
| Qwen3 4B | 36/50 | 7.00 s | 8.68 s | 317.56 s |

| Passes out of ten | Lookup | Original | Relevant edit | Irrelevant edit | Missing input | All four arithmetic versions |
|---|---:|---:|---:|---:|---:|---:|
| MiniLM alone | 7 | 0 | 0 | 0 | 2 | 0 |
| Learned reader | 7 | 9 | 8 | 9 | 0 | 0 |
| Qwen3 4B | 8 | 6 | 7 | 7 | 8 | 5 |

Each arithmetic answer was absent as a literal number. The plain reader cannot create these answers. The new reader chose the right operation 30 times. Its 26 exact results all used both intended source values. Taking the difference of the first two numbers would pass six. The learned reader solved all three answerable versions on eight documents. It preserved all seven successful lookups. It failed the predeclared requirements for overall score relative to Qwen, reporting missing information and solving complete sets of revisions.

**Does grading change the comparison?** Qwen frequently returned an equation despite being asked for a number. A [second count](sensitivity.json) accepts a complete two-input equation only when both numbers, operator and result are correct. This lifts Qwen from 36 to 43 overall and from 20 to 27 on the 30 calculations. The reader stays at 33 and 26 respectively. This still excludes extra words such as “6 years” following an equation. The primary rule was fixed in advance. Neither score captures every semantically valid reply.

## What went wrong

- **A useful success.** The festival note records 18 staff tickets on Friday and 21 on Saturday. Their sum was 39. Changing Saturday staff sales to 32 changed the answer to 50. Changing Friday visitor sales instead left the answer at 39.
- **A missing fact.** When the Saturday staff count was removed, the reader added 18 staff tickets to 66 visitor tickets. It replied 84. On a different withdrawal it subtracted a birth rate of 32 from the year 1976.
- **The same operation on the wrong objects.** Asked for total points in a football game, it added two interceptions and two blocked punts. It returned four even when the score changed. Supplying the correct operation cannot repair any of the four main calculation errors, since all four already used it.

## Does this extend beyond the examples we picked?

In a [broader check](general.json) on 320 questions from 124 other DROP validation passages, the new system passed **72/320** and MiniLM alone passed 28. It gained 45 answers, all through subtraction, and lost one through addition. None of 14 decisions to add passed. Only 48 questions had a nonliteral integer answer reachable by either operation under the study’s grouping rule. The model solved 32 of those. Not every numerical match reflects the intended reasoning. This sample was selected by ID after length and format filters. Qwen was evaluated only on the main 50.

**Does it respond to the question?** A [separate diagnostic](switch.json) held the passage constant and asked two questions with different reference answers. The reader got both right on 37 of 59 passages. Telling it to subtract raised this to 39. With that extra information it changed the chosen pair on 57 passages and got 90/118 answers correct. Scoring the same results against the other question’s answer gives 3/118. Only 29 of these questions also appear in the broader check. Do not add the counts together.

This last diagnostic used automatic selection. Some labels can be reproduced for irrelevant reasons, such as subtracting two years to count names. Before running it, we [verified 11 census passages](census.json) where both questions specify quantities explicitly. Given subtraction, the reader got 22/22 correct. In one example it used 250,291 people and 99,187 households, then switched to 99,187 households and 60,702 families. This is a narrow pattern with similar wording across documents.

**Did it learn to abstain?** The [withdrawal check](missing.json) replayed the 320 artificial missing examples used during training. Only five triggered an explicit missing decision. Five more returned UNKNOWN through the copy path. Replacing the required number in each new document with each of the four training markers produced one UNKNOWN in 40 attempts. The failure is already present on the training examples. Unfamiliar wording alone cannot explain it. This run does not isolate whether the cause is the training objective, the examples, the pooled representation or the fitting schedule.

## Decision

Keep one-pass selection and exact arithmetic for comparison. Stop relying on a single global decision about whether enough evidence exists. Next, try recording each number with its source, entity, attribute, unit and time. Resolve each requested quantity separately, with an explicit option for no supporting fact. Test questions that swap roles, remove evidence without an obvious marker and introduce similar numbers for another entity. Charge the cost to build and update the record.

The 50 main requests share ten hand-selected documents. They support a focused comparison only. The broader score of 22.5% leaves a substantial quality gap. A fast numerical answer says little about sustained writing. The same assistant still needs to meet the [joint benchmark](../benchmark/README.md) on ordinary laptop hardware against a stronger reference. No laptop or long-form throughput claim follows from this run.

[Source credits and instructions](reproduce.md) · [Primary records](recorded/trace.jsonl) · [Training history](recorded/fit.json)
