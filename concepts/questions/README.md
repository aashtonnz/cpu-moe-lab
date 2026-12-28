# Can the learner ask better questions?

**Yes, when it knows what kind of rule to look for.** In our second test the new method made 70 mistakes across 5,760 harder decisions. The [previous method](../growth/README.md) made 129. Each got exactly 24 new answers per problem. The new method also withheld far fewer answers.

**We found no clear benefit from ranking the questions.** Choosing randomly from the same carefully built shortlist tied the ranked method on errors and answered eight more cases correctly. The strongest evidence supports building a good shortlist and using knowledge of the problem. The overall improvement also includes a change to how the learner interprets the replies.

[Try the offline puzzle](lab.html). Eight sensors hide one pair that triggers an alarm. Switching on four tests six of the 28 possible pairs. Switching on six tests 15, which rules out at least 13 pairs whichever answer you get. The puzzle can check every possible switch setting. In the full experiment the learner has to approximate that search. Scroll down in the demo to explore the second study's results.

## What changed

Imagine a delivery service with several possible routes. A combination of obstacles can block every route. We gave the new learner that general assumption. It gets no information about the number or identity of the routes and obstacles in each problem.

- To isolate a working route, it tries some of the facts from successful deliveries. If a smaller set of facts fails but a larger one succeeds, the smaller set cannot contain a working route under this assumption. Any obstacle present in the smaller set would still have blocked the larger one.
- When a delivery with a proven route fails, the learner looks for common causes across failures. It samples 48 possible explanations consistent with local evidence. It tries removing groups of facts and favours a test that divides those explanations roughly in half. These votes are estimates and can include duplicate explanations.
- The new predictor uses proven routes and observed blocking sets. It also checks whether a majority of sampled explanations for any unresolved failure would block a particular decision. It can miss a route or an obstacle it has yet to discover. It falls back to the previous decision diagram if routes cannot be established or some constraints conflict.
- In the second test we added a check for missing routes. Once all known successes have explanations, remove the known routes and try the remaining facts absent from every failure. A success proves there is another route under the assumption. The check is skipped if the resulting situation was already answered or still has a known route. We also kept the old fixed solver whenever its rules fit all replies, including its option to withhold a decision. We measured each change separately.

The simulated teacher answers questions about graphs constructed by the learner. Each fact describes a path of one to three steps between two objects. There are 258 possible facts. Adding a connection can create several paths, so the learner measures the actual graph again. No test objects are available to it during learning.

## Second fresh draw · T-79

The [second plan](probe.md) was set after the first study. The primary comparison gave each method 32 follow-up attempts, including eight refusals. The previous method here is the combined learner from T-77. The new method uses ranked questions, the missing-route check and the fixed solver whenever consistent. The shortlist comparison selects a random valid proposal during obstacle removal and otherwise follows the same procedure.

| Problems at 32 attempts | Method | Right | Wrong | Withheld | Balanced | Exceptions caught |
|---|---|---:|---:|---:|---:|---:|
| 24 harder | Previous | 5,210 | 129 | 421 | 86.27% | 31/63 |
| | New | 5,671 | 70 | 19 | 98.34% | 39/63 |
| | Random from shortlist | 5,679 | 70 | 11 | 98.43% | 41/63 |
| 48 familiar | Previous | 10,144 | 0 | 1,376 | 89.67% | 1/60 |
| | New | 10,728 | 0 | 792 | 94.55% | 29/60 |
| | Random from shortlist | 10,815 | 0 | 705 | 95.26% | 30/60 |
| 12 random five-fact rules | Previous | 2,309 | 253 | 318 | 72.96% | — |
| | New | 1,933 | 420 | 527 | 62.26% | — |
| 12 random nine-fact rules | Previous | 1,192 | 470 | 1,218 | 40.87% | — |
| | New | 1,617 | 1,023 | 240 | 57.37% | — |

On the harder problems the new method improved the balanced score on all 24 subjects. It corrected 71 mistakes, recovered 407 previously withheld answers and lost 17 previously correct decisions. It made 12 errors on decisions previously correct or withheld. It solved nine problems perfectly on the test graph and recovered the exact rule on six.

### Where the method struggled

| Harder problems | Attempts | Previous errors | New errors | Previous exceptions caught | New exceptions caught |
|---|---:|---:|---:|---:|---:|
| Three alternative routes | 32 | 94 | 62 | 3/20 | 2/20 |
| Two independent exceptions | 32 | 35 | 8 | 28/43 | 37/43 |
| Three alternative routes | 48 | 90 | 51 | 2/20 | 14/20 |
| Two independent exceptions | 48 | 29 | 0 | 32/43 | 43/43 |

Despite the high average score, the new method caught only two of 20 three-route exceptions at 32 attempts. It incorrectly approved 12 and withheld six. The additional check reduced three-route errors from 79 to 62 compared with the same guarded method without it. The 21.5% reduction fell short of the planned 25%. Almost the entire net change came from one problem, where the seventh question exposed a missing alternative. With 48 attempts, the extra check raised errors from 40 to 51. There is little basis for routinely spending a question on it.

### Did it pass?

**The primary test fell short.** We required at least a five-point increase in balanced score, 25% fewer mistakes and more correct decisions on harder problems, plus at most two points lost and no increase in errors on familiar problems. The new method passed these checks. We also required at least 60% of actual exceptions caught in each group. It caught 61.9% on harder problems and only 48.3% on familiar ones.

At the secondary 48-attempt checkpoint it met the performance and exception thresholds. On harder problems errors fell from 119 to 51, with 5,709 correct and none withheld. On familiar problems there were 11,474 correct answers, zero errors and 46 withheld. It caught 57 of 63 harder exceptions and 57 of 60 familiar exceptions.

We required ten percentage points more exceptions caught than random shortlist selection with no increase in errors to credit ranking. Across the 72 structured problems, ranking caught 68 of 123 and the lottery caught 71 at 32 attempts. At 48 the counts were 114 and 115. Ranking did not pass. The lottery received the same carefully designed proposals at a given state, including duplicates. Different answers can lead to different later proposals.

## First fresh draw · T-78

We used the old T-77 cases for development and [froze this comparison](plan.md) before generating new ones. The first draw tested the new assumption and question strategy without the later safeguards. It also compared the same predictor on the previous learner's evidence, one-at-a-time removal of obstacles and unstructured random masks.

| Method on 24 harder problems at 32 attempts | Right | Wrong | Withheld | Balanced | Exceptions caught |
|---|---:|---:|---:|---:|---:|
| Previous combined | 4,999 | 151 | 610 | 85.48% | 29/56 |
| New predictor on previous questions | 5,570 | 190 | 0 | 95.67% | 13/56 |
| New predictor with ranked questions | 5,611 | 149 | 0 | 96.31% | 37/56 |
| Random from shortlist | 5,622 | 138 | 0 | 96.97% | 35/56 |
| One fact at a time | 5,598 | 162 | 0 | 96.17% | 21/56 |
| Unstructured random masks | 0 | 0 | 5,760 | 0% | 0/56 |
| Older fixed solver | 4,590 | 685 | 485 | 77.60% | 13/56 |

The fixed solver stopped early at agreement or contradiction and used 478 follow-ups in total. Each of the other strategies used 768, including 192 refusals. The replay reused the previous answers. Unstructured random questions failed to isolate a single fact for the learner, which withheld every decision. This particularly weak baseline reflects how strongly this learner depends on related pairs of examples.

The ranked method reduced errors by only two against the previous combined method. On familiar problems it caught 38 of 59 exceptions but made 21 mistakes against zero for the previous method. It failed both error checks at 32 attempts. At 48 attempts it made 23 errors against 162 on harder problems but still made three against zero on familiar ones. Ranking and the lottery both caught 75 of 115 structured exceptions at 32 attempts. We developed the extra check and safeguard using these outcomes, then tested them on the separate T-79 draw.

## How to read the evidence

Each draw contains 96 simulated problems. The structured examples deliberately follow the new assumption. The 48 familiar ones permit one or two routes with one set of obstacles. The harder group adds 12 three-route problems and 12 with two independent sets of obstacles. Random tables of five and nine relevant facts stress the limits of this assumption. All cases were retained. Each subject uses a 15-object training graph, a separate 16-object evaluation graph and 240 correlated decisions. Generated questions use 20 objects. Each subject begins with a shared opening history before the measured follow-ups. For instance, the 24 harder subjects in T-79 had 688 opening attempts in total, then 768 follow-ups per method at the primary checkpoint. A refusal costs one attempt and supplies no label.

Balanced score averages the fraction of yes and no cases correctly answered within a subject, then averages subjects equally. Mistakes and withheld answers both count as misses. A caught exception is a correctly rejected delivery that had a route and was blocked. A perfect subject gets all 240 test decisions right. Exact recovery requires the true structure with no unresolved route or obstacle estimates, or the earlier exact checks for fixed rules and diagrams. The [scores](scores.json) include actual spending, per-group medians and all checkpoints. The columns field gives their order.

These are small, synthetic CPU experiments. Their results do not establish general reasoning, comprehension of natural language or progress on the project's speed target for a laptop assistant. A useful next experiment would test how the learner recognizes when the assumptions it has been given are unsafe, particularly under a change of rule type.

### Reproduce

Base revision `92a436aef0c86487b4114a5ca55f4af3c2b65ba4`. The [first manifest](lock.sha256) and [second manifest](probe.sha256) supply the seed bytes. Runs used Python 3.12.14 on an AMD EPYC 9V74 cloud CPU with three worker processes, no GPU or language model. For the harder group in T-79, median elapsed time per subject was 180.0 ms for shared setup, 79.8 ms for the previous learner and 102.7 ms for the new one. This includes question generation and fitting through all checkpoints to 48 attempts, excluding test scoring. Workers ran concurrently. These are elapsed times for the experiment.

Run from the repository or archive root in a fresh output directory with the Python standard library. Recomputed score files should match. Timings in the raw records and the compact summary will vary.

```sh
export PYTHONPATH=concepts:concepts/revision:concepts/design:concepts/repair:concepts/growth:concepts/questions
C=concepts/questions
D=replay
sha256sum -c concepts/growth/lock.sha256
sha256sum -c "$C/lock.sha256"
sha256sum -c "$C/probe.sha256"
python "$C/study78.py" "$D/run"
python "$C/study79.py" "$D/probe"
python "$C/verify.py" "$D"
python "$C/summary.py" "$D" > "$D/summary.json"
python "$C/checks.py" -v
```

The archive contains the original records in `stage2-runs/questions`. The verifier regenerates the subjects, enumerates walks in the constructed graphs, checks replies and refusals, rebuilds fixed-solver choices from the training records, and checks saved predictions, counts and claimed exact matches. It shares the fixed solver's inference code. It does not independently reselect every question. The snapshot test uses the archived location. The optional demo check uses Node, Playwright and Chromium.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" "$C/lab.html" "$C/scores.json"
```
