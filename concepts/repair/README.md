# Learning what a failed rule missed

**The learner recovered 803 of 804 withheld “yes” answers on the 18 covered problems where a direct challenge had disproved its explanation.** It made no errors on those problems after up to 32 follow-up attempts, including unanswered questions. It recovered the exact rule on 12 of the 18. With up to 48 attempts it recovered all 18 rules.

The result depends on what kinds of explanation the learner can express. On 24 harder problems it made 526 errors at 32 attempts, including 522 new ones. This research prototype needs a simulated teacher and supplied facts. It cannot yet be trusted to decide whether it understands an unfamiliar problem.

## Try it in a garden

Open [lab.html](lab.html) offline. The first guess says to skip hand watering if the pump is running and the valve is open. Ask about a dry bed with a disconnected hose. The gardener says to water it. The learner has to reconsider which conditions matter.

After four answered questions, the demo learns that seedlings are another reason to water and that the hose must be connected for automatic watering to work. Try **No reply**, **Undo** or **Restart**. Select a square to inspect a bed. This is a live teaching example with six facts and 411 possible rules. Its 64 combinations include the examples used to teach it. The study below used separate test objects.

## What changed

The [previous study](../design/README.md) could challenge an explanation but its cautious fallback released only negative decisions on the harder cases. Its learner assumed a single required route and tried at most two exception conditions.

The new learner reconsiders every answered question. It can discover either one or two routes that qualify, and one exception requiring any number of other paths together. It does not receive the number of missing conditions. It can replace a mistaken condition as well as add one.

For example, for each proposed pair of qualifying routes, a positive reply requires at least one route to exist. If a route exists but the reply is negative, all conditions in the exception must be present. Intersect those negative examples to find the possible conditions. Each positive example then tells us that at least one of its missing conditions must be part of the exception. These constraints let the program represent many explanations without listing every combination.

For a new pair the learner checks what all surviving explanations permit. If they disagree it withholds the decision. If no explanation survives it blocks the subject. The learner builds small hypothetical graphs that separate possible routes or divide a disputed group of conditions. It measures actual paths in each graph, since links can unintentionally create extra paths.

## T-72 and T-73 · Measured recovery

The [plan](plan.md) specified 72 fresh synthetic problems. The generator used four groups of 12 covered problems with one or two routes and exceptions requiring three or four conditions. Two additional groups used three alternative routes or two independently sufficient exceptions. Each problem has a separate 15-object training graph and 16-object test graph. All 240 ordered test pairs per problem share a rule. They are correlated.

We reused the earlier learner and its single challenge when applicable. If the earlier system could not propose an exception, the reference withheld all answers. The new learner got the same answered evidence. Both follow-up policies considered 48 proposed graphs per round. Pool ranked random proposals. Targeted replaced some with questions about disputed conditions. Both paid for every teacher attempt. One randomly scheduled reply in each block of four was unavailable, including in the primary comparison. Neither method used a missing reply as evidence.

### Which positive answers came back?

The table shows the corrected comparison at up to 32 extra attempts. A recovered answer is a test pair the reference left unanswered and the new learner correctly answered yes. It excludes fixes to earlier wrong answers.

| Covered subjects | Problems | Previously withheld true positives | Pool restored | Targeted restored | Targeted exact rules |
|---|---:|---:|---:|---:|---:|
| Earlier challenge failed | 18 | 804 | 764 | 803 | 12 |
| Challenge unanswered | 7 | 314 | 296 | 313 | 4 |
| Challenge passed | 1 | 0 | 0 | 0 | 0 |
| No proposed exclusion | 22 | 1,729 | 1,324 | 1,710 | 2 |
| **All covered** | **48** | **2,847** | **2,384** | **2,826** | **18** |

Targeted recovery was 99.26% versus 83.74% for Pool. It returned 1,742 of 1,761 withheld positives on two-route subjects (98.92%). This passed the planned 80% overall, 70% two-route and five-point advantage criteria without new errors on covered tasks. Most of the improvement over Pool came from the problems with no initial proposal. When a direct check had actually failed, the advantage was 39 of 804, or 4.85 points.

### Answers and explanations are different measures

| Method on 48 covered problems | True yes | True no | Wrong | Unanswered | Exceptions correct / 70 | Exact rules / 48 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier reference | 11 | 4,955 | 121 | 6,433 | 2 | — |
| Reconsider existing answers only | 551 | 2,630 | 0 | 8,339 | 0 | 0 |
| Pool, up to 32 | 2,488 | 8,500 | 0 | 532 | 5 | 5 |
| Targeted, up to 32 | 2,930 | 8,526 | 0 | 64 | 27 | 18 |
| Targeted, up to 48 | 2,951 | 8,563 | 0 | 6 | 64 | 42 |

At 32, Targeted removed all 121 earlier mistakes but withheld one earlier correct answer. Of its 64 unresolved pairs, 43 were actual exceptions. This is why a high positive recovery rate by itself cannot show that the learner understands every exception. With a fully responsive follow-up teacher, Targeted restored 2,846 positives and recovered 36 exact rules at 32. An exact rule must be the sole surviving explanation and match the original routes and exception conditions up to order.

The 48 covered problems cost 1,542 initial attempts. At the 32-attempt cap, Targeted used 1,461 more, including 365 unavailable replies. Pool used 1,504 more, including 374 unavailable replies. Learners stopped early on conflict or a fully identified rule. The cap was equal, actual costs varied.

### Where it broke

| Targeted, up to 32 follow-ups | Correct | False yes | False no | Unsure | Blocked |
|---|---:|---:|---:|---:|---:|
| Three alternative routes | 2,142 | 118 | 373 | 7 | 240 |
| Two independent exceptions | 2,605 | 32 | 3 | 0 | 240 |

The reference made four errors on these 24 problems and withheld 3,200 decisions. Targeted recovered 909 of 1,412 withheld positives, lost 217 correct decisions and added 522 errors. All remaining explanations can agree for the wrong reason when the right rule is missing. The learner also selected a unique explanation structurally different from the hidden rule on 16 of these 24 tasks.

## T-74 · Can another check prevent the errors?

This [exploratory analysis](audit.md) reused the same subjects after the results were known. Starting from the corrected 32-attempt state, the learner tried to disprove answers where every surviving explanation agreed. A contradiction withheld the whole problem. These checks do not repair the rule. They cost extra attempts, with one scheduled decline per four.

| On the 24 harder subjects | Extra attempts used | Errors prevented | Errors remaining | Correct answers withheld by check |
|---|---:|---:|---:|---:|
| Random, up to 8 | 85 | 423 | 103 | 3,653 |
| Directed, up to 8 | 106 | 423 | 103 | 3,176 |
| Random, up to 16 | 123 | 490 | 36 | 4,306 |
| Directed, up to 16 | 153 | 429 | 97 | 3,650 |

Both methods reused proposal seeds across subjects. Random checks used only 29 distinct path patterns across 123 attempts on harder subjects. Independent review checked questions, replies and counts for both methods. Neither method rejected a covered subject. Each spent another 768 attempts on the covered group at the 16-attempt cap. Blanket rejection sacrificed many correct answers and still left errors. The next test should use counterexamples to propose an additional alternative or a separate exception, then check both on fresh examples before releasing answers.

## Verification, costs and reproducibility

The T-72 [frozen code](lock.sha256) stalled if a batch contained no fresh disagreement. The next checkpoint retried the same batch. The [T-73 correction](resume.md) asks a check from that batch, charges the response and advances to a fresh batch. It continued 54 stalled runs with 383 additional attempts across all conditions. All 288 original histories were preserved and all 1,339 unaffected checkpoints matched. The primary covered recovery counts stayed the same. Pool’s exact rule count rose from two to five. Errors on harder tasks rose from 525 to 526. The corrected results use the original draw.

Independent AI review checked the 72 subjects, graph walks, responses, rule sets, scores, corrections and a sample of the fallback questions. Exhaustive small examples checked the constraint algorithm against explicitly enumerating rules. The review did not rerun the earlier learner’s full selection process or independently measure latency.

Run from base `c6141206b851b598189367a300135c7dbc2171fb` on 2026-12-28 UTC, Python 3.12.14, one process on a cloud AMD EPYC 9V74 CPU. No GPU or neural model. Across covered problems, the original T-72 median for constructing the initial rule sets was 2.82 ms. The original targeted follow-up through 48 attempts or stopping took a median 558 ms with simulated declines. This excludes prior learning, shared graph setup, scoring, T-73 continuation and real teacher effort. These measurements say nothing about laptop text generation speed.

[Original 32-attempt counts](run-scores.json) · [Corrected counts](corrected-scores.json) · [Extra checks](audit-scores.json) · [Inference](logic.py) · [Scorer](recover.py)

Run from the repository or archive root. The archive contains the original inputs and outputs in `stage2-runs/repair`. Use a fresh output path to replay. The standard library is sufficient for the Python experiments. The optional UI check requires Node, Playwright and Chromium.

```sh
export PYTHONPATH=concepts:concepts/revision:concepts/design:concepts/repair
C=concepts/repair
D=replay
python "$C/recover.py" "$D/run"
python "$C/resume.py" "$D"
python "$C/audit.py" "$D"
REPAIR_RUNS="$D" python "$C/checks.py" -v
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" "$C/lab.html"
```
