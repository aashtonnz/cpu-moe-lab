# Can a fast reader tell when to ask for help?

**Retire this decision rule.** Checking individual sentences and calling Qwen3 4B selectively saved 15.8% of the time on a cloud CPU. The assistant still made 15 errors in 40 requests. Even picking the better of the two recorded answers every time would leave 11 failures. The two models need a new way to produce answers.

[Explore all replies offline](lab.html) · [Study plan](plan.md) · [Results](results.json) · [Reproduce](reproduce.md) · [Project goal](../goal.md)

## What we measured

Eight short English documents each had three original questions from DROP, a public reading test. For the last question we changed a fact and then removed it. Both revisions were fictional. Each assistant got the current document every turn, without the previous answers. We timed a single user, including failed requests, on four cloud CPU threads with both models loaded.

| System | Exact answers out of 40 | Median reply | 90th percentile | Total | Qwen calls |
|---|---:|---:|---:|---:|---:|
| MiniLM alone | 23 | 68.8 ms | 88.1 ms | 2.85 s | 0 |
| Qwen3 4B alone | 22 | 2.59 s | 6.94 s | 146.31 s | 40 |
| Selective assistant | 25 | 1.93 s | 7.25 s | 123.17 s | 28 |

The [previous reader](../roles/README.md) was trained for two fixed roles. Here we used its original general question answering model. MiniLM can copy a short phrase or say UNKNOWN. The [new assistant](engine102.py) reads the full document, then checks each sentence. It asks Qwen on a reasoning cue, an uncertain choice, a conflict or missing support for a proposed answer. Otherwise it keeps the reader's answer. The decision rule and accepted forms were [fixed](lock.sha256) before the timed run.

| Correct out of eight | Opening | Numerical | Original fact | Changed | Withheld | All three versions | All five turns |
|---|---:|---:|---:|---:|---:|---:|---:|
| MiniLM | 5 | 0 | 6 | 6 | 6 | 5 | 0 |
| Qwen | 6 | 2 | 6 | 6 | 2 | 1 | 0 |
| Selective | 5 | 2 | 6 | 6 | 6 | 4 | 0 |

The combined system met the two overall score requirements and stayed inside the allowed 15% increase in slow replies. It needed seven correct changes, seven correct withdrawals, at most one unassisted error and at least 30% less total time than Qwen. It missed all four requirements. The two wrong answers it accepted were UNKNOWN for Paraguay and “1990 to 2003” for a duration of 13 years.

## What the two models can fix

- Qwen fixed five reader mistakes and spoiled three correct answers on the 28 calls. The reader protected four correct answers and missed one rescue on the 12 skips. Every full-document extraction matched the reader alone. All 28 generated token sequences matched Qwen alone.
- Both models passed 16 requests. Only the reader passed seven, only Qwen passed six and neither passed 11. The resulting 29/40 ceiling is for choosing between these particular outputs. Other prompts or new computations could change it.
- A [replay](paired.json) using only reasoning words like “more” or “first” would choose Qwen 10 times and pass 22 requests. Adding the margin check gives 19 calls and 23 passes. Replaying choices cannot measure time or the effects of a different prompt history.
- On the border history question MiniLM returned “1380 and 1388” and Qwen answered “18”. Both missed the eight years. The numerical questions deliberately included answers absent as literal spans. A reader that can point to dates still needs a way to decide which dates matter and compute an interval.

## Which memory helped?

**Sentence evidence.** The assistant reused 76 of 230 sentence checks. In a [separate test](memory.json) without generation, clearing this memory before each turn took 8.97 s per pass on average. Keeping it took 7.55 s. Checking just the 16 revised documents fell from 3.46 to 1.74 s per pass. Across two passes per condition, no sentence answer, full answer from the reader or decision to call Qwen changed. These small trials only support reuse on the tested edits.

**Prompt history.** Qwen alone reused 5,312 of 9,321 input positions. The selective assistant reused 3,360 of 6,527. Skipping requests also removed opportunities to reuse the last prompt. On the same 28 calls the selective assistant evaluated 416 extra input positions. The 12 skipped calls saved 44.39 s, but the remaining requests took 21.25 s longer, including checking. The reader checks across all requests cost 6.84 s. Timing variation prevents assigning the entire slowdown to prompt history.

**Withdrawal check.** Qwen gave “Richard II” after a succession passage had changed the name to Martin VI and then omitted the heir. We [reran](reset.json) all eight withdrawals with zero retained input positions. Every reply had the same token IDs, bytes and stop reason. Earlier session state was unnecessary for those errors. This cannot distinguish prior knowledge from guessing.

## How much does scoring matter?

The main test requires a short exact answer after normalization and accepts only predefined variants. Two Qwen answers reached the 24-token limit in each system using it. Neither received credit. A [second count](sensitivity.json) allows three completed responses that conveyed the answer with extra text. These were “13 years”, “54 - 23 = 31” and an explanation ending in UNKNOWN. Qwen then passes 25 and the selective system 26. Excluding the entire union document as well, because its question could refer to miners or mines, leaves both at 25/35. These checks were chosen after reading the answers. The original decision stands.

This is a small, hand-selected diagnostic. Public passages may be familiar from training. The 40 requests share eight sources, and choices of wording and scoring matter. No evidence here establishes a general quality advantage, sustained writing speed, or performance on a consumer laptop. Qwen3 4B is a development comparison. The [joint benchmark](../benchmark/README.md) requires a stronger reference and the same assistant for speed and quality.

## Next experiment

Keep the ability to discard stale evidence. Stop tuning this selector. Test whether a small model can learn from questions and final answers to select quantities and an operation in one pass. A CPU can execute that operation exactly. [Earlier calculations](../workpad/README.md) failed when the relationship was guessed. Challenge the next system with unseen documents, edits to relevant and irrelevant numbers, and missing quantities. It must change its answer only when warranted. Measure the complete response and preserve ordinary reading quality. This would test a reasoning component. Sustained general writing remains a separate unresolved requirement.

[Data credits, model revisions and run instructions](reproduce.md)
