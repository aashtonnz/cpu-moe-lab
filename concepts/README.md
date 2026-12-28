# Can a CPU learn a rule and change its mind?

**Yes, within a limited set of possible rules.** In six new fictional subjects, the same program asked 14–17 yes/no questions per subject, identified the intended rule each time and got all 1,018 decisions right on different objects. When the correct rule was missing from its options, it still reached agreement and made 954 errors on 2,036 decisions. The main challenge is recognizing when the available explanations are inadequate.

This is a CPU reasoning experiment. It starts from supplied facts such as who played on which recording. A teacher supplies reliable answers on request. Reading English, finding facts, choosing the right kinds of rule and generating fluent answers remain open. The [laptop quality and speed target](../research/benchmark/README.md) is untested here.

## Try it

Open **Concept-lab.html** from the study bundle or build it below. In Studio recordings, Keiko and Greta both played on Friday Sun, Dust Roads and Stone Arches. Remove one link from each recording in turn. One shared recording still suffices. Once none remain, the answer changes to no. Restore the links, then use **Start over** and **Teach one** to watch seven examples narrow 258 possibilities to one.

The page runs the first experiment’s single-path question selection and voting in your browser. The example for each subject was chosen from known positives to illustrate alternative explanations. Python prepared all candidate votes and supporting paths for these examples. The browser recomputes which rules survive each answer and which paths survive each deletion. No network access is required.

## How learning works

Each subject has three kinds of directed link. A rule can follow one to three links forwards or backwards. A path can revisit a node. For example, follow “performed on” forward from Keiko to a recording, then backward from that recording to Greta. The larger experiment allows either of two paths to establish a connection.

The program stores a bit for each candidate rule. It asks about the training pair that splits the remaining rules as evenly as possible. Each answer removes incompatible rules. If all surviving rules agree on a new pair, it returns their answer. Disagreement means unknown. No surviving rule means conflict. It stops asking when no training pair separates the survivors. **That stopping condition cannot detect a mistake shared by all survivors.**

Each subject has separate training and test graphs with disjoint names. We score every ordered pair of distinct objects. Missing links count as absent. That assumes complete records. Some negatives are easy, such as a recording paired with a musician. Only 56 of the 210 studio pairs compare two musicians. Counts include these easy negatives. Balanced score averages positive and negative recall within each subject, then weights the six subjects equally. Unknowns, conflicts and wrong answers all count as misses. Pairs share objects and rules, so the number of independent learning tasks is six per study.

## T-64 · Six subjects without hints

The [second plan](open-plan.md) and [learner](expand.py) were fixed before opening the [second set](open.json). The evaluator checked the reference answers, but the learner received only the training links and answers to its chosen questions. Its 33,411 options include 258 single paths and 33,153 pairs of distinct paths joined by “or”. The design deliberately covers all six target rules.

| Subject | Structure | Correct after 12 | Answers to learn the rule | Final correct |
|---|---|---:|---:|---:|
| Remote sensor network | New | 67 | 16 | 132/132 |
| Wildlife sanctuaries | Either path | 119 | 14 | 182/182 |
| Puzzle rooms | Familiar | 80 | 16 | 182/182 |
| Culinary apprenticeships | Familiar | 85 | 16 | 156/156 |
| Community radio | Either path | 74 | 15 | 156/156 |
| Independent retailers | New | 64 | 17 | 210/210 |
| **Total** | | **489** | **94** | **1,018/1,018** |

At up to 12 answers per subject, favouring familiar explanations when choosing questions missed the predeclared improvement of five percentage points. It reduced the balanced score by 6.91 points. All 94 answers were needed for the six individual stopping points under the unrestricted question policy. The final test contained 197 positives and 821 negatives.

| Options and question strategy | Correct | Wrong | Unknown | Balanced score |
|---|---:|---:|---:|---:|
| Only 114 paths from prior structures | 906 | 112 | 0 | 77.14% |
| All 258 single paths | 943 | 75 | 0 | 87.56% |
| Full set, split all candidates | 489 | 0 | 529 | 63.01% |
| Full set, split familiar ones first | 406 | 0 | 612 | 56.10% |

The smaller sets did better on the fixed budget by answering every question, including some incorrectly. Exhaustive training exposed conflicts on four subjects with memory alone and two with single paths. Both full sets uniquely recovered the intended rules, with the guided method taking 12–19 answers per subject. [All checkpoints and confusion counts](open-scores.json).

## T-65 · What happens when every explanation is wrong?

This was a [developer stress test](stress-plan.md) after seeing the second set. We reused each graph pair twice. One target followed four links of types 1, 2, 3, 1. The other reversed the yes/no answer of the first reference path. We checked every training pair and found no compatible candidate in any of the 12 cases. Yet the same expanded learner stopped in every case with one or two candidates left. It missed between 23 and 103 contradictions per case among the questions it never asked.

We calculated what would happen if a separate check sampled unused training questions at random and blocked all answers for that subject on finding a contradiction. Fractional counts are expectations, computed exactly before rounding. They are separate from the observed results.

| Extra checks per subject | Correct released | Wrong released | Correct withheld by check |
|---|---:|---:|---:|
| None, observed | 1,069 | 954 | 0 |
| Five, expected | 144.88 | 62.63 | 924.13 |
| Twenty, expected | 1.54 | 0.58 | 1,067.46 |
| All, verified | 0 | 0 | 1,069 |

There were also 13 unknowns before checking. With N unused questions and D contradictions, the probability of keeping the answers after k checks is the number of k-element subsets of N−D divided by the number of k-element subsets of N. This assumes uniform sampling without replacement and a reliable teacher. The errors here are common, so rare exceptions could be much harder to catch. Checking helps detect failure but teaches no replacement rule. [Calculation](stress.py) and [results](stress-scores.json).

**Next test.** Give the learner a separate checking budget and let it propose a more complex rule when an example contradicts its current explanation. Compare with always using the larger library under the same total question budget. Include fresh subjects with rare exceptions and some rules still beyond reach. Count both wrong answers and correct answers lost to abstention.

## T-63 · Did prior experience help?

In the [first study](plan.md), the evaluator supplied the identity of a related source using the correct target structure. The learner mapped that source across all relation names and directions. Directly giving it the structure produced exactly the same candidate set. This tests the benefit of a correct hint. Automatic discovery of the analogy remains unproven.

| Up to three answers per subject | Correct | Wrong | Unknown | Balanced score |
|---|---:|---:|---:|---:|
| Random questions, mean of 20 seeds | 169.05 | 0 | 876.95 | 9.70% |
| Active questions, no hint | 201 | 0 | 845 | 10.23% |
| Given path length | 350 | 0 | 696 | 23.01% |
| Given related source | 865 | 0 | 181 | 68.26% |
| Given unrelated source | 749 | 121 | 176 | 47.02% |
| Commit to first surviving rule, no hint | 839 | 207 | 0 | 49.57% |

The correct hint beat learning from scratch on all six subjects and exceeded the planned ten-point improvement. The wrong hint led to 196 errors at active stopping. Exhaustive labels exposed all six mismatches. Learning the six source rules cost 61 answers. The hint then cut the number of target answers from 48 to 23, so the total cost on this run rose from 48 to 84. Any saving depends on reuse.

| Subject | Balanced without hint, three answers | With hint | Answers to identify, without / with hint | Test positives / pairs |
|---|---:|---:|---:|---:|
| Regional transit | 2.84% | 44.11% | 8 / 5 | 15 / 156 |
| Studio recordings | 44.77% | 100% | 7 / 3 | 38 / 210 |
| Laboratory partnerships | 0% | 34.96% | 8 / 5 | 19 / 132 |
| Literary references | 0% | 100% | 9 / 2 | 14 / 210 |
| Fantasy characters | 7.79% | 30.52% | 8 / 5 | 28 / 182 |
| Club football | 6% | 100% | 8 / 3 | 31 / 156 |

Both methods eventually recovered all 145 positives and 901 negatives. [First set](independent.json) · [Experiment](experiment.py) · [All checkpoints](run-scores.json).

## Revision and evidence

For all 145 positive cases, the [reasoner](reason.py) traced the supporting paths and found a smallest set of links whose removal would reverse the result. Removing the first link of the first proof left 26 answers true. In 24 cases multiple removals were essential. Two transit cases had a single shared link that could break all paths.

A hypothetical edit leaves the original graph intact. An unverified report cannot change it. A verified change supersedes an older revision even when the older one arrives later. Opposing verified claims at the same revision block the graph until a newer one resolves them. Injecting and then correcting a contradictory training answer also restored each learned rule. Verification status and revision order come from the caller. These checks address the record-handling portion of T-62. Real calendar confirmation, source authentication and language interpretation remain outside this test.

## Measurement and reproduction

Run on 2026-12-28 UTC from base `233f50afcd62dd21b93ac14fe319ae55e7a022b2` with the accompanying source. Python 3.12.14, standard library, one process on an AMD EPYC 9V74 cloud VM. No GPU, neural model or external service. For each subject we took the median of 11 warmed repetitions. The expanded method took 9.00–17.68 ms to build training tables and learn to stopping, then 6.96–16.05 ms to build a fresh test table and answer the entire batch. This excludes startup, global library construction, source learning, real teacher latency and text processing. Tiny graph timings cannot predict laptop token throughput.

An independent AI author constructed both sets. Another AI reviewer reproduced the training and test labels, question traces and scores, checked proof and revision results for T-63 and confirmed no test answers influenced T-64 selection. Timing and freeze order were outside that independent check. The archive includes the plan and code hashes, traces, per-subject timing and evidence. T-65 uses the same graphs and has no independent test set.

Run from the repository or archive root with fresh output directories.

```sh
python concepts/checks.py -v
python concepts/export.py Concept-lab.html
python concepts/experiment.py concepts/independent.json replay/run
python concepts/expand.py concepts/open.json replay/open
python concepts/stress.py concepts/open.json replay/stress
```

The checks compare every aggregate checkpoint with the included scores, excluding timings. The optional UI check uses Node, Playwright and Chromium.

```sh
CHROMIUM=/usr/bin/chromium node concepts/browser-check.cjs Concept-lab.html replay/run/results.json
```
