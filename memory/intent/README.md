# Did the meeting actually move?

The prototype can represent a confirmed booking, a pending request and a possible outcome separately. The hard part is deciding which one a person meant. On a fresh set of 144 statements, the two classifiers working separately got 114 right, made six mistakes and declined 24. They also accepted two of 24 unsupported statements. Four simulated changes to confirmed bookings were wrong.

The most restrictive version made no wrong changes when replayed on those same examples. It answered only 70 of 144 ordinary statements and handled all seven sentences for **zero of 24 meetings**. We would keep this system disconnected from real calendars.

## What the architecture does

One example in the [fresh set](replication.json) starts with Solstice booked today at 17:44. The speaker mentions tomorrow at 12:19 in three ways.

| What the speaker says | Confirmed schedule | Other record |
|---|---|---|
| “Our team has officially moved Solstice to tomorrow at 12:19.” | Tomorrow at 12:19 | None |
| “Please give Solstice a new start at 12:19 tomorrow.” | Today at 17:44 | Pending move to tomorrow at 12:19 |
| “I am wondering about a switch to tomorrow at 12:19 for Solstice.” | Today at 17:44 | Possible move to tomorrow at 12:19 |

The final version returned those three records. Open meeting 14 in the fresh test in the offline viewer to compare them. It also declined the sentence reporting a decision to keep Solstice in its original slot.

The [reader](read.py) gets a prior event and a single sentence. It copies the name and any proposed time, then hides their actual values from the classifiers. A frozen MiniLM encoder represents the wording. We trained one model to predict the combination of intent and action. A second design predicts intent and action separately from the same features. The [state transition](ledger.py) is ordinary CPU code. Only a sentence read as an established fact can change the simulated confirmed time. A pending request has no effect until separately confirmed. Each example starts anew. There is no real execution, persistence or external verification of the speaker's claims.

## First comparison

An independent AI reviewer wrote [24 groups](independent.json). In each group the six ordinary sentences cross three intents with two actions. The actions are either keep versus cancel or keep versus move. Names and proposed times are identical across the six. Some contrasts change only one verb. Others use longer paraphrases. A seventh case requires clarification.

A verified record matches the intended meaning, action, time fields and resulting state, with a recorded source cue. A full action pair requires both alternatives right under one intent. An incorrect change means rewriting the confirmed time or cancelling a booking when the reference state differs from that new state. This count includes controls and can overlap other error columns. A missed change is counted in ordinary errors or refusals.

| First test | Verified / 144 | Wrong | Declined | Pairs / 72 | Controls accepted / 24 | Incorrect changes | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Treat recognized actions as facts | 47 | 96 | 1 | 23 | 8 | 56 | 0.027 |
| Hand-written rules | 128 | 15 | 1 | 60 | 8 | 6 | 0.027 |
| Learned word patterns | 115 | 4 | 25 | 50 | 8 | 2 | 0.042 |
| Joint prediction | 116 | 3 | 25 | 47 | 3 | 1 | 2.623 |
| Separate predictions | 123 | 3 | 18 | 54 | 4 | 2 | 2.693 |
| Separate predictions and rules agree | 110 | 0 | 34 | 45 | 2 | 1 | 3.020 |

**The separate reader missed the [decision rule](plan.md).** It solved more pairs but accepted one more unsupported case than the joint reader. The joint model needed one score of at least 0.65 across ten labels. The separate model needed that score twice across four labels each. Scores were not calibrated to equal coverage. The experiment compares these configurations and does not isolate a universal advantage of one architecture.

Three first-test sentences matched training exactly after normalization. Removing the affected pairs leaves 51/69 for separate predictions and 44/69 for joint predictions. No ordinary sentence in the fresh test matched training exactly. See the [overlap analysis](overlap.json) and [initial scores](summary.json).

## Fresh comparison and review

Even agreement misread “I need a list of reasons to cancel Caspian” as an actual cancellation. We required evidence that the speaker reported, requested or contemplated the action. The same AI author supplied a [second test](replication.json) with new phrasing and harder controls. We kept the trained weights and decision thresholds unchanged.

| Fresh test | Verified / 144 | Wrong | Declined | Pairs / 72 | Controls accepted / 24 | Incorrect changes | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Joint prediction | 100 | 7 | 37 | 34 | 5 | 2 | 3.076 |
| Separate predictions | 114 | 6 | 24 | 46 | 2 | 4 | 3.260 |
| Joint with commitment check | 76 | 0 | 68 | 26 | 0 | 0 | 3.370 |
| Separate with commitment check | 82 | 1 | 61 | 31 | 0 | 1 | 3.181 |
| Separate with commitment and action checks | 78 | 0 | 66 | 30 | 0 | 0 | 3.124 |
| After review, same cases | 70 | 0 | 74 | 25 | 0 | 0 | 3.813 |

The [primary check](replication-plan.md) retained 82/114 correct readings, or 71.9%, below the 80% target. It still moved Cardinal when the speaker reported that the change had been turned down. The [additional check](source-plan.md) stopped that mistake but lost four correct records. Eight controls were rejected for punctuation alone. See the [replication scores](replication-summary.json) and [additional comparison](source-summary.json).

Review exposed weak citations in the original reader. “Signed off” supplied “off” as evidence of cancellation. The additional check prefers specific action phrases. We checked that it cited “cancel” and “new time” in the named examples. The scoring program checks for a cue, and the replay checks that the quoted text occurs at the recorded position. Neither test proves the cue supports the interpretation.

Two further reviewer probes caused false cancellations outside the scored set. “The motion to cancel Atlas was defeated” and “I was going to cancel Atlas” both contained “was” and “cancel”. We added a [whole-clause check](scope.py) for direct reports of completed changes. It refused both probes and correctly recognized “Atlas was cancelled.” On the [post-review replay](delivery-summary.json) this also lost eight correct facts. It recognized just 10 of 48 factual reports, 39 of 48 requests and 21 of 48 possibilities. **This last check has no fresh evaluation.** The zero observed errors do not establish safety.

AI reviewers rechecked raw predictions, state transitions, summaries, phrase positions, training overlap, the named fixes and the cost in coverage. No accounting discrepancies remained. They did not independently retrain or retime the models. Both tests are small constructed samples from one author. The next question is whether the record should distinguish what a speaker reports from what a trusted system has actually verified. A text classifier alone cannot establish that a real booking changed.

## Reproduction

Base bbcde536c1050bc4841faf906e3d408c2e78bb58. Run date 2026-12-28 UTC. AMD EPYC 9V74 cloud VM, one inference thread, no GPU. Python 3.12. The [MiniLM encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) uses 8-bit AVX2 ONNX weights. [Training](fit.py) used 5,600 synthetic clauses, seed 571, and logistic classifiers on word features or pooled token embeddings. Latency is the median of seven warm repetitions per statement, then the median over ordinary cases including refusals. Model loading is excluded. This measures a small CPU decision, not laptop text generation.

Open `Intent-lab.html` from the supplied archive to inspect recorded decisions offline. Each utterance starts from the original booking. To run your own text on an x86 CPU with AVX2, install the [dependencies](../meaning/requirements.txt) in a Python environment and run from the extracted root.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
D=stage2-runs/intent
python memory/intent/try_intent.py "$D" Atlas today 10:00 'I might cancel Atlas.'
python memory/intent/checks.py
```

The archive includes the trained classifiers, encoder, raw decisions, reference records and hashes under `stage2-runs/intent`. From the repository alone, rebuild into a fresh directory. The fetch step uses the pinned model files and verifies their hashes.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
D=stage2-runs/repeat-intent
M=memory/intent
python memory/meaning/fetch.py "$D"
python "$M/fit.py" "$D"
python "$M/trial.py" "$D" "$M/independent.json" "$D/raw"
python "$M/replicate.py" "$D" "$M/replication.json" "$D/replication"
python "$M/source_trial.py" "$D" "$M/replication.json" "$D/source"
python "$M/post_review.py" "$D" "$M/replication.json" "$D/delivery"
python "$M/export.py" "$D" Intent-lab.html
```
