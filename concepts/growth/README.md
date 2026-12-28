# Can a CPU learner build a rule we did not give it?

**Yes, in a small artificial world with a teacher.** The learner learned to combine facts in ways the [previous system](../repair/README.md) could never express. On a second, fresh test, keeping the old rules until the evidence contradicted them cut mistakes from 398 to 40 across 5,760 harder decisions. The new approach asked 5.5 times as many follow-up questions. At equal question counts the two systems had nearly the same balanced score.

Try the [four-switch example](lab.html). Save it and open it in a browser. Change any square to invent a rule, then press **Ask one**. Watch for two settings that differ in just one switch but give different answers. That proves the switch can matter. **Finish** checks every setting. This is an illustration with an always available teacher.

## What changed

Imagine a delivery service. Our old system can learn that either of two routes gets a package through unless a particular set of obstacles is present. A third route or a second independent reason to stop can defeat every rule it knows.

The new learner starts without a list of relevant facts. When two examples look the same to it but have opposite outcomes, it creates an intermediate situation, changing roughly half the differing facts. It checks which facts actually changed, since adding one link can create several routes. A pair differing in just one fact with opposite answers proves that the learner needs that fact. It adds a branch, rechecks its examples and merges identical decisions. It can still be confidently wrong while it is missing a fact. An unseen combination or conflicting evidence gives an undecided answer.

We supplied the search procedure, the building blocks and the teacher. The learner chose which facts matter and built the connections between them. It still relies on 258 predefined yes/no facts about paths of up to three steps. These experiments measured learning from structured examples on a cloud CPU. They did not test language understanding, laptop performance or the project's goal of a capable assistant at 100 visible tokens per second.

## Fresh confirmation with the combined learner · T-77

After the first experiment we [specified a second test](transfer.md). Both learners see the growing learner's questions. If any old rule fits every answer, keep the old solver for that whole problem, including uncertain answers. Otherwise use the learned decision diagram. Compare with the original solver asking its own questions.

Each problem has 240 decisions about new objects. Withheld includes both uncertainty and cases where no old rule fits. The balanced score gives equal weight to yes and no answers within each problem, then averages across problems. Errors and withheld decisions both count as misses. Perfect means all 240 decisions were right. Exact is a stricter check against the hidden rule.

| Fresh problems | Method | Correct | Wrong | Withheld | Balanced | Perfect | Exact | Follow-ups |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 24 harder | Original | 3,922 | 398 | 1,440 | 66.51% | 0 | 0 | 563 |
| | Old rules on new questions | 223 | 16 | 5,521 | 3.70% | 0 | 0 | 3,072 |
| | Greedy tree | 5,395 | 365 | 0 | 92.65% | 5 | 3 | 3,072 |
| | Growing diagram | 5,545 | 40 | 175 | 94.48% | 16 | 15 | 3,072 |
| | **Combined** | **5,553** | **40** | **167** | **94.66%** | **16** | **15** | **3,072** |
| 48 familiar | Original | 11,520 | 0 | 0 | 100% | 48 | 41 | 2,445 |
| | Growing diagram | 10,993 | 2 | 525 | 93.08% | 34 | 32 | 6,144 |
| | **Combined** | **11,475** | **0** | **45** | **99.71%** | **13** | **12** | **6,144** |
| 12 random, five facts | Combined | 2,880 | 0 | 0 | 100% | 12 | 11 | 1,536 |
| 12 random, nine facts | Combined | 1,764 | 355 | 761 | 59.72% | 0 | 0 | 1,536 |

The combined learner passed both planned checks. Harder problems required at least ten percentage points gained, 75% fewer mistakes and no decrease in correct decisions. The observed gain was 28.15 points with 89.95% fewer mistakes and 1,631 more correct. Familiar problems allowed a two-point drop and no new errors. The drop was 0.29 points with zero errors. The [score file](scores.json) gives every comparison at 128 attempts.

- It switched on 23 of 24 harder problems, none of 48 familiar ones and all 24 random ones. Most of the gain on harder problems came from the diagram itself. Combining the two methods added eight correct decisions there.
- On harder problems it corrected 300 mistakes, restored 1,439 withheld answers and lost 108 previously correct decisions. It correctly handled 55 of 61 exceptions, up from 16. All 40 errors came from two problems. In one, the diagram missed a relevant fact. In the other, an incorrect old explanation still fit the evidence.
- **Rare exceptions remain a serious weakness.** On familiar problems, 40 of the 45 newly withheld answers were exceptions. The original solver got all 65 exceptions right. The combined learner handled only 25.
- Going from five to nine independent facts increases the number of possible settings from 32 to 512. The largest shared starting history in either draw had 44 entries. Even at 192 additional attempts only 144 could be answered. Complete coverage of an arbitrary nine-fact table was impossible for this learner. The test graphs exercise only some settings.

## How much came from asking more questions?

At the 128 cap, the growing learner always made 128 attempts per problem. The original solver stopped at a unique explanation or when none survived. Every four new attempts included one simulated refusal, charged to the budget. The two approaches started with the same questions and used the same refusal schedule.

In a [follow-up analysis](audit.py) we cut the combined learner's history to the original solver's actual spending **on each problem**. On the fresh harder problems, the combined method got 4,130 right, made 263 errors and withheld 1,367 at 563 attempts. Its balanced score was 66.42% against 66.51% for the original. On familiar problems it fell to 93.79% with 894 withheld. The original solver's stopping time is available only in hindsight for this comparison.

This leaves a practical question. Can the learner ask only the questions most likely to expose a missing fact, while keeping its ability to check rare exceptions? A useful next test would give both systems the same small budget, report actual spending and require a separate minimum for exceptions.

## First draw and evidence replay · T-75 and T-76

We [fixed the initial experiment](plan.md) before generating the first 96 subjects. The growing learner passed the harder test but failed both conditions on familiar problems. The greedy tree always used exactly the answers the growing learner received.

| Problems | Method | Correct | Wrong | Withheld | Balanced | Perfect | Exact |
|---|---|---:|---:|---:|---:|---:|---:|
| 24 harder | Original | 3,286 | 554 | 1,920 | 55.32% | 0 | 0 |
| | Growing diagram | 5,655 | 4 | 101 | 98.17% | 18 | 17 |
| | Greedy tree | 5,396 | 364 | 0 | 93.56% | 3 | 2 |
| 48 familiar | Original | 11,520 | 0 | 0 | 100% | 48 | 41 |
| | Growing diagram | 11,306 | 3 | 211 | 96.84% | 33 | 32 |
| 12 random, five facts | Growing diagram | 2,880 | 0 | 0 | 100% | 12 | 11 |
| 12 random, nine facts | Growing diagram | 2,058 | 402 | 420 | 63.67% | 0 | 0 |

The diagram handled all 60 harder exceptions against 15 for the original. At 192 attempts it recovered all 24 harder rules exactly. Its familiar score was still 97.74%. One five-fact rule had seven unanswered settings despite a perfect score on the new graph.

We then [replayed both methods on identical data](matched.py). This exploratory comparison prompted T-77. On the 24 harder problems the answers to the old questions gave the diagram almost no evidence isolating individual facts. With the full new history, all old explanations contradicted at least one observation.

| Evidence given to both | Follow-ups | Old balanced | Diagram balanced | Old correct | Diagram correct |
|---|---:|---:|---:|---:|---:|
| Original questions | 530 | 55.32% | 0.01% | 3,286 | 1 |
| New questions at the same cost per problem | 530 | 19.99% | 46.67% | 1,153 | 2,890 |
| New questions at 128 per problem | 3,072 | 0% | 98.17% | 0 | 5,655 |

## Measurement details

Each draw had 48 familiar problems with one or two routes and a single group of obstacles, 12 with three routes, 12 with two independent groups of obstacles and 24 random Boolean tables. Every random input was relevant. Each problem used a 15-object training graph and a separate 16-object test graph. Graphs were sampled to include positive and negative examples. The route problems also required observable routes and exceptions. Generated graphs for teacher queries can have 20 objects. The teacher always tells the truth when it answers. Results on these simulated problems are sensitive to which rules were drawn. Decisions on a single graph are correlated.

The original learner checks all fitting members of its rule family for agreement. Its exact score requires a unique structural match. The diagram and greedy tree must use exactly the true facts and give the correct output on every formal setting, including any settings the graph cannot realize. These checks never determine when questioning stops. The combined result uses the exact check for the selected solver.

The selector in [transfer.py](transfer.py) reads only whether the old solver blocked all decisions. This is equivalent to having no compatible rule for any nonempty test graph. An independent review and a separate replay using only training evidence reproduced all 96 selections. The review also checked the manifests, generated data, scoring and individual one-fact proofs. It did not separately time the code or rerun all question selection.

Measured on an AMD EPYC 9V74 cloud VM, Python 3.12.14, three worker processes, no GPU or language model. Median elapsed milliseconds per harder problem across all checkpoints through 192 attempts were as follows.

| Draw | Shared setup | Original learner | Growing learner | Fit greedy trees |
|---|---:|---:|---:|---:|
| First | 177.0 | 259.3 | 451.6 | 27.6 |
| Fresh | 171.4 | 366.1 | 464.8 | 26.8 |

These times include early stopping for the original learner and simulated replies during question selection. Tree fitting reuses those replies. They exclude scoring and the later combined replay. No end-to-end assistant speed was measured.

## Reproduce

Run from the repository or extracted archive root with Python 3.12. The base revision is `6034864125c19cdc1fcc051f2216e7ce3b35d49d`. The bytes of [lock.sha256](lock.sha256) and [transfer.sha256](transfer.sha256) seed the respective draws. Use an unused output directory. Timing fields will vary.

```sh
export PYTHONPATH=concepts:concepts/revision:concepts/design:concepts/repair:concepts/growth
C=concepts/growth
D=replay
sha256sum -c "$C/lock.sha256"
sha256sum -c "$C/transfer.sha256"
python "$C/study75.py" "$D/run"
python "$C/matched.py" "$D"
python "$C/transfer.py" "$D/transfer"
python "$C/audit.py" "$D/transfer" "$D/short.json"
python "$C/checks.py" -v
```

The archive includes both draws in `stage2-runs/growth`. Compare the recomputed score files in `replay` against the corresponding archived files. The two archive checks in the test suite use the archived location. The optional interface check uses Node, Playwright and Chromium.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" "$C/lab.html"
```
