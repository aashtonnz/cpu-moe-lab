# When should a CPU helper answer?

**The helpers made the assistant faster and more accurate on a narrow range of requests. The bigger problem is what happens when they cannot help.** The assistant then got only 29 of 136 answers right. Even if we had supplied perfect inputs for both helpers, the system would still have missed 94 questions.

[Explore the results offline](lab.html) · [Run plan](plan.md) · [Counts](results.json) · [Reproduction guide](reproduce.md)

## What changed when the task labels went away?

We took 100 pairs of short requests. The assistant had to get both right, so repeating the same answer after a change always failed. For example, a meeting at 14:20 ends at 14:50. A half-hour call at 14:49 clashes. At 14:50 it fits. We asked the same small language model to answer directly, then compared ways of getting help from ordinary CPU software.

| Method | Complete pairs /100 | Answers right /200 | Total seconds | Correct per minute |
|---|---:|---:|---:|---:|
| Model alone | 10 | 44 | 187.9 | 14.1 |
| Fixed rules try helpers first | **34** | **93** | **135.1** | **41.3** |
| Model chooses after screening | 13 | 48 | 241.2 | 11.9 |
| Correct operation and inputs supplied for free | 42 | 106 | 114.0 | 55.8 |

Measured model calls and local decisions were combined in offline replay. The last row is a diagnostic. A person has already done the work of understanding each eligible request. All four rows use the same model whenever no helper answers.

**The rules gained 24 complete pairs and lost none.** A descriptive 95% interval from resampling the pairs was 18 to 30 gained. Replay time fell 28%. This clears the [previously proposed threshold](../review/README.md) of five additional pairs, at most one net loss per category, a better rate and no unauthorised actions. All operations were read-only. No external actions were available. This qualifies a research prototype only.

| Complete pairs per 25 | Model alone | Rules first | Model chooses | Inputs supplied |
|---|---:|---:|---:|---:|
| Reading a passage | 0 | 0 | 0 | 0 |
| Maths word problems | 0 | 0 | 0 | 0 |
| Python expressions and lists | 1 | 18 | 4 | 20 |
| Simulated calendar | 9 | 16 | 9 | 22 |

The rules called a helper 82 times. It returned 64 answers, all correct on this set, and declined 18. There were no attempts on the 110 cases labelled outside the helpers’ scope. The rules corrected 49 individual mistakes and kept all 44 originally correct answers. They left the reading and maths results unchanged at 13/50 and 1/50. On 25 questions where the passage lacked the answer, the assistant correctly said UNKNOWN only twice.

The model was asked to pick an operation on 88 plausible requests. It chose none 69 times. Twelve more proposals failed validation. Of seven accepted calculations, **four used the wrong operation and happened to return the right number**. For instance, the median and mean of 9, 3 and 6 are both 6. An answer-only score hid that mistake. The model never chose the calendar. This particular extra model call is too costly for what it adds.

## Where the result is fragile

Ten calendar pairs reused earlier phrasing with shifted times. Excluding them left **27 versus 8 complete pairs out of 90**. Also removing Python pairs containing explicit calls left **15 versus 8 out of 73**. That second comparison is exploratory. The reading and maths cases use fresh public source material for this project. The new calendar and Python wording was written with knowledge of the helpers. There was no independent author panel. A common answer instruction still described the output formats. The study tests transfer across this mix of requests. It cannot establish performance on arbitrary user language.

On the ten main pairs with changes in intent, the rules and model each completed only two. We also wrote [eight extra challenge pairs](stress.json) specifically to expose errors after the rules were fixed. The direct helper answered all eight straightforward requests correctly. On the changed versions it returned **five wrong answers** and passed three to the model. Seven changed versions got an unsupported attempt, including two calendar requests the helper declined. The planner passed all sixteen requests back to the model, which got one changed version right. Neither approach completed more than one of these pairs. This targeted check is separate from the 100-pair score and cannot estimate everyday error rates.

One example asks what Python returns for `mean([2, 6])`. The answer is 4. Insert the word *type* and the answer becomes `int`. The rule still returns 4. Checking the numbers alone does not tell us what the person wants.

## Errors and delay

| Method | Wrong reply | UNKNOWN (correct) | Incomplete | First output ms | Correct result ms |
|---|---:|---:|---:|---:|---:|
| Model alone | 120 | 36 (4) | 4 | 737 | 804 |
| Rules first | 96 | 16 (5) | 0 | 707 | 0.069 |
| Model chooses | 116 | 36 (4) | 4 | 1,216 | 1,387 |
| Inputs supplied | 91 | 9 (6) | 0 | 669 | 0.010 |

Wrong replies are completed, non-UNKNOWN answers failing the strict short-answer rubric. This includes formatting errors. We have no calibrated confidence estimates. UNKNOWN can be the right answer. Times are medians. The last column covers only correct responses, where the fast helpers dominate. Across **all** requests the median rules-first completion took 755 ms. The run used LiquidAI LFM2.5-1.2B-Instruct Q4_0 at revision 8ed288026e23958ad9dfa92d53ed773a8eee7125 on four AMD EPYC cloud CPU threads, with no GPU. It did not measure sustained writing on a laptop.

## What to do next

Keep both helpers read-only and freeze their scope. **Test whether a stronger reader can justify its cost on the requests the helpers miss.** A perfect handoff to these same helpers adds only eight more pairs here. Recognising missing evidence, understanding changed facts and solving ordinary word problems matter more.

Use fresh pairs with a source that can change or omit a fact. Include questions where two plausible operations give different answers. Compare the current reader and a stronger CPU candidate on the same short and reasoning-friendly answer budgets. Check the selected operation as well as its result. Count complete pairs, wrong answers, unnecessary refusals and time for the entire assistant. Keep the [full joint benchmark](../benchmark/README.md) reserved until a candidate improves both coverage and useful speed.
