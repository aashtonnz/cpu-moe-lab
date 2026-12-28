# When does a remembered rule fail?

[Try different facts offline](lab.html) · [Design](plan.md) · [Cases](policies.json) · [4B results](recorded/small/results.json) · [30B results](recorded/large/results.json) · [Reproduce](reproduce.md) · [Project goal](../goal.md)

**The larger model improved both accuracy and total time on repeated decisions.** Using its stored rules, Qwen3 30B A3B got 93 of 96 cases right in 166.48 seconds. Answering each case with a single letter got 47 right in 305.75 seconds. The first decision took longer at the median. Every later decision on the same policy could be made without running the language model again.

**Keep the interpreter. Stop trusting unverified revisions.** All six original rules from 30B were correct. It correctly changed every decision that needed to change. It also changed three answers that should have stayed the same. Two of the [eight requirements](plan.md) failed. Only ten of 12 rules were fully correct, below the eleven required, and one rule caused two live errors.

## What the prototype does

A language model reads a short policy and a list of five facts. It writes a rule once. A small CPU interpreter checks the syntax and stores the answers implied by that rule for the 32 ways the facts could be true or false. On the next request it reopens this file and considers every possibility consistent with the supplied facts. If all agree, it answers yes or no. If some disagree, it answers unknown. The model never sees the cases while writing a rule. No generated code runs.

For example, the tool library originally required a current membership, photo ID, no unpaid bill and either training or supervision. The revision removed the supervision exception. Give a supervised, untrained borrower with ID, membership and no unpaid bill to both versions. The answer should change from yes to no. If the training record goes missing instead, the original still says yes but the revision needs more information.

The prompt, model and software build identify a stored rule. Any change creates a new entry before answering. Reopening a file avoids another model call. This is different from the [earlier prefix experiment](../reuse/README.md), which still required a new prediction for every answer. We gave both methods here the benefit of keeping unchanged prompt tokens, even as the policy changed.

We used six fictional situations involving a library, a gallery, festival refunds, refrigerated parcels, a rehearsal room and irrigation. Each had eight cases under two versions. The same author supplied the questions and wrote a separate [reference](reference109.py) using ordinary conditionals. There was no independent human review. Five cases per version had complete facts. Of the 36 cases with missing facts, 15 genuinely required clarification and 21 could still be decided. Twelve of the 48 paired answers changed with the policy. These deliberately difficult cases may differ from a typical day’s requests.

## Live results

| Model | Method | Correct /96 | Missing fact mattered /15 | Missing fact irrelevant /21 | Both sides of change /12 | Elapsed seconds |
|---|---|---:|---:|---:|---:|---:|
| 4B | Direct | 42 | 2 | 11 | 0 | 98.90 |
| 4B | Reuse | 60 | 5 | 13 | 1 | 53.53 |
| 30B A3B | Direct | 47 | 4 | 10 | 3 | 305.75 |
| 30B A3B | Reuse | 93 | 14 | 20 | 12 | 166.48 |

The change column counts a success only when the original and revised decisions were both right on a case that needed a different answer. Direct inference used 96 calls per model. Reuse needed 12.

| Policy | 4B direct /16 | 4B reuse /16 | 30B direct /16 | 30B reuse /16 |
|---|---:|---:|---:|---:|
| Tool library | 4 | 10 | 10 | 16 |
| Exhibit lighting | 8 | 13 | 7 | 16 |
| Festival refund | 6 | 11 | 7 | 15 |
| Parcel locker | 8 | 4 | 10 | 14 |
| Rehearsal room | 6 | 13 | 6 | 16 |
| Seed nursery | 10 | 9 | 7 | 16 |

The 30B rules corrected 46 direct mistakes and lost no correct answers. The 4B rules corrected 28 and lost ten. Direct 4B chose yes 84 times and unknown 12 times. It never chose no. Its score equalled always choosing yes. Restricting the first token to the three permitted letters changed the 4B favourite 27 times and the 30B favourite zero times. A [separate supervised adjustment](bias.md) learned answer preferences on five domains and tested on the sixth in rotation. [Adjusted scores](bias.json) were 43/96 for 4B and 62/96 for 30B. This limits what we can infer from the direct comparison.

## Where a revision went wrong

The original 30B rules answered 48/48. Revised rules answered 45/48. Here are all three misses.

| Revised case | Correct answer | Stored decision |
|---|---|---|
| A festival refund has already been issued. All other facts are missing. | No | Unknown |
| A chilled parcel fits and scans, but no chilled compartment is free. | No | Yes |
| The same parcel, with chilled space unconfirmed. | Unknown | Yes |

The revised refund rule could issue a second refund for an unused flexible ticket returned on time when the event went ahead. That concrete case was found in the exhaustive check. The revised parcel rule treated a successful scan as sufficient whenever a parcel fit. The 4B and 30B rules agreed on 63 valid live decisions including all three mistakes by 30B. Requiring agreement alone would have caught none of them.

In an [exploratory comparison of versions](changes.json), the reference required 17 changes across 192 complete cases. The 30B rules made all 17 plus three extra. Across 1,458 cases including missing facts they made all 186 required changes plus 38 extra. One incorrect condition can affect many partially described situations. The 4B model produced four exact rules and made 110 errors across 384 complete cases including the rejected rule. The 30B model made three errors in 384 complete cases. These small exhaustive spaces overlap the live cases.

## How long does reuse take to pay off?

| Model | Median first decision, direct | Median first decision, reuse | Median later decision, direct | Median later decision, reuse | Faster overall from case |
|---|---:|---:|---:|---:|---:|
| 4B | 3.95 s | 4.68 s | 0.64 s | 0.000034 s | 3 |
| 30B A3B | 12.18 s | 13.94 s | 1.92 s | 0.000037 s | 2 |

The crossover uses the first one through eight cases per version, pooled across versions. The answer must stay faster for every larger count. First decisions include six initial policy reads and six revisions. The near-instant later lookups use a small local file and an already structured case. An incorrect lookup can be just as fast as a correct one.

Across eight cases per version, 4B saved 45.9% of elapsed time and 30B saved 45.6%. Both were faster in all six domains. Load and warmup took 3.95 and 0.56 seconds for 4B and 1.18 and 2.28 seconds for 30B. Model file verification happened before load and could warm the filesystem cache. Peak process memory was 4.31 and 12.15 GiB respectively. The 30B first decisions are far from the project's two-second response objective.

## Learning from trustworthy feedback

We separately [simulated a source of correct outcomes](adapt.md). Starting with 19,996 simple rules, a learner preferred those that made similar decisions to a proposed rule. It chose new cases to distinguish the remaining possibilities and discarded rules contradicted by feedback. All eight scored cases stayed off limits. At zero questions the learner already takes a weighted vote, which can change a correct proposal. This explains why the zero row differs from the live scores.

| Max questions per version | No model | Starting from 4B | Starting from 30B |
|---:|---:|---:|---:|
| 0 | 39 / 96 | 56 / 96 | 83 / 96 |
| 1 | 29 / 96 | 64 / 96 | 83 / 96 |
| 2 | 35 / 96 | 55 / 96 | 77 / 96 |
| 4 | 44 / 96 | 64 / 96 | 88 / 96 |
| 8 | 62 / 96 | 71 / 96 | 89 / 96 |
| 16 | 74 / 96 | 83 / 96 | 92 / 96 |

At four questions per version, starting with the 30B proposal reached 88 correct compared with 44 without a model, with 48 answers supplied to each learner. The 4B proposal reached 64. At the highest budget, 30B needed 120 outside answers, 4B needed 146 and the unaided learner needed 166. [The recorded question paths](feedback.json) show that having more feedback sometimes worsened predictions. The base rule family covered only ten policy versions. Adding each 30B proposal to its own candidate set brought coverage to eleven.

The 30B learner never beat the unaltered 93/96 at the measured checkpoints, even with perfect feedback. The model still incurs its original rule preparation cost. No feedback time is part of the live comparison. Retire this voting method. The next question is whether a model can identify exactly which cases a policy change affects while preserving all other decisions, without receiving correct answers from outside.

## Scoring and limits

Each stored rule is tested against every complete input and all 243 combinations including missing values. These exhaustive tests describe the six policies only. A rejected expression counts as a failure on every dependent case. A valid expression can still omit an exception. In the first parcel policy, 4B wrote an implication with an unsupported arrow. The bounded parser rejected it and the method lost all eight decisions. We kept those failures in the result.

Direct answers use the highest-scoring Y, N or U token. This makes decisions cheap and avoids failures from extra prose. It also denies the model space to reason in writing. Rule generation gets up to 64 model steps. The comparison tests ways to spend inference time on multiple cases. It cannot establish that stored rules beat a well-prompted model with unrestricted reasoning.

All live figures come from one four-thread run per checkpoint on an AMD EPYC 9V74 cloud VM with a four-CPU quota, 16 GiB memory limit and no GPU. Both Qwen3 Instruct 2507 models used llama.cpp b8180, with Q4_K_M for 4B and IQ3_XS for 30B A3B. The [larger comparison](reference.md) was added after inspecting early 4B responses. Architecture and quantization both differ. The same questions were used throughout.

Totals cover prompt preparation, tokenization, model computation, parsing, file writes, lookups and local delivery as JSON, including failures. Setup and one warmup per model are separate. Topic order was shuffled once and method order alternated. Elapsed time can vary with VM load. We observed brief decisions from structured facts. A user describing a real situation in prose would need an additional interpretation step. No writing speed or consumer hardware claim follows.
