# When should a learner change its mind?

**It can use evidence to decide which parts of a rule to keep. It still struggles to tell when it has seen enough.** In the follow-up study it made 179 fewer mistakes than the [earlier repair method](../scope/README.md) and withheld 178 more answers. That left **one additional correct answer** across 58,560 decisions.

[Explore two recorded examples](lab.html). At 24 follow-ups, both learners have seen all eight combinations of the three facts they have isolated. Each combination has a consistent answer. One explanation works perfectly. The other makes 11 mistakes on new objects. At 32 follow-ups, two combinations now have conflicting answers. The learner drops that diagram, makes zero mistakes and withholds 32 answers. At 48 it gets 236 right and withholds four. It still lacks the full rule.

The roads illustrate real test records from two simulated problems chosen to explain this difference. Three hazards must coincide to close the second pass. The learner cannot see the names of the hazards or which facts matter. It receives answers about connected objects.

## How the choice works

Imagine a bridge and a pass. If high water closes the bridge and the journey succeeds when the pass is added, the bridge cannot explain that particular success. It can still explain a trip on a dry day. The [new learner](decide.py) checks each successful trip separately. It rules out a route as the explanation for a success when that route was present during a failure under the same or milder conditions. If this leaves just one possible working route, it records the evidence for it.

The learner chooses from methods we supplied.

- **Look for another route.** If the known routes cannot explain a success, test subsets of the facts present in it.
- **Keep a shared condition.** Facts required for a common closure must be present in every failure involving a known route. Try removing some of them and observe whether travel becomes possible. Several facts can be required together. When one condition cannot explain the failures, try the earlier method for multiple shared closures.
- **Keep the routes and separate their conditions.** When a shared explanation leads to a contradiction, check which facts could close each route separately. A decisive answer about one road need not settle the other.
- **Abandon the route explanation.** If a success has no possible working route or the available separate conditions cannot account for the answers, learn a decision diagram. It records combinations of facts and their outcomes. A pair of observations differing in just one fact with opposite outcomes identifies a relevant fact.

The search and multiple-condition methods can also use an older predictor that falls back to a diagram. A mode choice alone earns no credit for discovering the complete rule.

## T-84 · Does the learner make useful choices?

**The full [test criteria](plan.md) failed on both fresh draws.** We used older data for pilot experiments, then fixed the code, plan and seed procedure before generating two sets of 228 problems. Each includes 204 problems with designed rules and 24 random tables. The primary checkpoint was 48 follow-up attempts per problem, including 12 refusals.

| Behaviour at 48 attempts | First draw | Second draw |
|---|---:|---:|
| Kept shared conditions on compatible problems | 72/72 | 71/72 |
| Explicitly abandoned routes on compatible problems | 0/72 | 0/72 |
| Chose separate conditions on two routes with different hazards | 42/48 | 46/48 |
| Chose separate conditions when each road needed two hazards together | 15/16 | 16/16 |
| Recovered the full rule on those two-hazard problems | **0/16** | **2/16** |
| Abandoned routes for rules requiring both facts, a majority or an odd count | 35/36 | 34/36 |
| Recovered the full rule for those other unfamiliar problems | 33/36 | 34/36 |

The last two rows cover the same set of 36 problems per draw. Across all 204 designed problems, three then four additional cases used the older predictor's internal diagram fallback at 48 attempts. None were in the 72 compatible problems.

| Complete closures caught at 48 attempts | First draw | Second draw |
|---|---:|---:|
| Familiar rules | 52/66 | 50/59 |
| Three routes, shared conditions | **10/19** | 11/18 |
| Two ways to close all routes | 37/37 | 38/38 |
| Three routes, different hazards | 97/161 | 108/161 |
| Two simultaneous hazards per route | **27/50** | **23/46** |

The target for each row was 60%. The three-route shared case missed it once. The two-hazard case missed it twice, and both draws fell below the four exact rules required there. On the 72 compatible problems the balanced scores stayed within the two-point allowance. They were 99.80% and 99.33% versus 99.51% and 99.19% previously.

### Where the gains went

Each row below covers 204 designed problems and 48,960 decisions. The diagram on the same evidence receives the adaptive learner's history at each checkpoint. It spends no additional questions. A separate diagram chooses its own questions from the start.

| Draw | Method | Right | Wrong | Withheld | Exact rules |
|---|---|---:|---:|---:|---:|
| First | Previous repair | 48,243 | 424 | 293 | 125 |
| | Adaptive | 47,826 | 171 | 963 | 128 |
| | Diagram on same evidence | 43,471 | 130 | 5,359 | 89 |
| | Diagram from start | 47,412 | 599 | 949 | 92 |
| Second | Previous repair | 48,090 | 466 | 404 | 127 |
| | Adaptive | 48,080 | 146 | 734 | 132 |
| | Diagram on same evidence | 44,272 | 187 | 4,501 | 93 |
| | Diagram from start | 46,335 | 565 | 2,060 | 93 |

The adaptive learner beat the diagram using the same evidence on correct decisions and exact rules. It made fewer errors than the previous repair method in both draws, but gave 417 and 10 fewer correct answers. On the 24 random problems it recovered zero exact rules and got 4,070 and 4,278 decisions right out of 5,760, compared with 4,646 and 4,193 previously.

The early advantage of the older, specialised approach mattered. After 32 attempts on two routes with individual obstacles, the adaptive learner recovered 17 and 19 of 48 rules. Previous repair recovered 33 and 37. At 48 attempts the numbers were 35 and 41 versus 40 and 43. One problem type suggested a more useful way to choose. When one road was always available, the diagram on the same evidence recovered all 32 rules across the two draws. The adaptive learner recovered five.

## T-85 · Can it recognise that opportunity?

We froze a [follow-up plan](trial.md) and [selection rule](complete.py) before drawing another 228 problems plus 16 harder cases. The new check takes a diagram when every combination of its discovered facts has an unambiguous answer and it includes the facts the current explanation requires. The selection is made from the learned models alone. It never consults the test answers. It adds no questions.

**The follow-up met its narrower 48-attempt criteria.** On the 16 fresh cases with an always-open route, the check raised exact recovery from 1 to 16. On the original 228 problems, it raised correct answers by 80 and exact rules by 15 with unchanged error count. The extra 16 cases allow one route to close when three hazards coincide. There the check switched only once, gaining three correct answers. Neither version recovered a single full rule in that group. One switch provides very little evidence of safety.

| Group | Attempts | Method | Right | Wrong | Withheld | Exact rules |
|---|---:|---|---:|---:|---:|---:|
| Original 228 | 32 | Adaptive | 50,551 | 810 | 3,359 | 79 |
| | 32 | With check | 50,625 | 810 | 3,285 | 92 |
| Original 228 | 48 | Adaptive | 52,748 | 689 | 1,283 | 133 |
| | 48 | With check | 52,828 | 689 | 1,203 | 148 |
| Extra 16 | 48 | Adaptive | 3,617 | 11 | 212 | 0 |
| | 48 | With check | 3,620 | 11 | 209 | 0 |
| All 244 | 48 | Previous repair | 56,447 | 879 | 1,234 | 127 |
| | 48 | Adaptive | 56,365 | 700 | 1,495 | 133 |
| | 48 | With check | **56,448** | **700** | **1,412** | **148** |

On the original 204 designed problems, the version with the check gave 47,063 correct answers versus 45,748 for previous repair at 32 attempts. At 48 attempts it gave 48,340 versus 48,112, with 183 versus 327 errors. It caught fewer complete closures at 48 attempts, 834 of 980 versus 853. These figures come from a third draw and leave the T-84 failures in place.

### How early can we trust a complete diagram?

[Comparing each changed answer](changes.py) across all 244 cases exposes the risk. Each row compares the extra check with the adaptive learner at that checkpoint. A switch can leave every prediction unchanged.

| Attempts | Diagrams selected | Withheld → right | Withheld → wrong | Wrong → right | Right → wrong |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 | 0 |
| 8 | 30 | 1,963 | 73 | 0 | 0 |
| 16 | 3 | 108 | 5 | 0 | 0 |
| 24 | 25 | 388 | 89 | 3 | 1 |
| 32 | 19 | 74 | 0 | 0 | 0 |
| 48 | 62 | 83 | 0 | 0 | 0 |

At 24 attempts, the check introduced 90 errors and fixed three. The zero extra errors at 32 and 48 are observations on one draw. They cannot establish a safe waiting time. The next test should deliberately try to break a complete-looking explanation by holding the known facts fixed and varying the ones it still ignores.

## Measurements and limits

These CPU experiments used a truthful simulated teacher with stable hidden rules. The methods shared opening observations, refusal positions and test graphs within each problem. Opening sessions cost 5,714, 5,630 and 6,063 attempts across the respective draws. In each block of four follow-ups the teacher declined one. Every retry counted. The learners received no problem labels, future replies or test objects. All 700 test graphs were distinct.

The input vocabulary consists of 258 possible short walks in a graph. Each problem used a 15-object training graph and shared auxiliary examples, followed by a new 16-object graph with 240 ordered decisions. Those decisions are related. Balanced score averages yes and no recall for each problem, then averages over problems. Withheld answers count as misses. A complete closure means at least one route is present and all available routes are blocked. Exact recovery requires the relevant features and agreement across the full formal rule. Perfect answers on a single graph can occur with an incomplete rule.

Runs used Python 3.12.14 on an AMD EPYC 9V74 cloud CPU with four virtual CPUs and three workers. There was no language model or GPU. Median elapsed milliseconds per problem through all checkpoints excluded evaluation. The adaptive times include fitting the comparison diagram. The final selection step was outside these timings.

| Draw | Shared setup | Previous repair | Adaptive | Diagram from start |
|---|---:|---:|---:|---:|
| First | 139.1 | 84.6 | 63.8 | 58.7 |
| Second | 163.5 | 93.9 | 66.6 | 73.3 |
| Follow-up | 147.2 | 87.5 | 64.1 | 63.0 |

The decision strategies and their assumptions were supplied by the experimenter. The tests establish neither open-ended language understanding nor the target of 100 visible tokens per second on a laptop.

## Reproduce the results

The [first audit](audit84.py) and [follow-up audit](audit85.py) replay question choice using the learner code. They cross-check the teacher, graph walks, saved predictions and exact claims. The follow-up also reconstructs all 1,464 selection decisions from the observations. All 100,800 charged follow-ups were replayed. This is a software check by the experiment author. The [compact scores](scores.json) include every group and checkpoint displayed in the explorer.

Run from the repository or archive root with Python 3.12. Choose a new output folder for regeneration. For the bundled records use `D=stage2-runs/select` and skip the two generation commands. Timing varies and is excluded from the snapshot.

```sh
set -e
export PYTHONPATH=concepts:concepts/revision:concepts/design:concepts/repair:concepts/growth:concepts/questions:concepts/switch:concepts/scope:concepts/select
C=concepts/select
D=replay
python "$C/checks.py" -v
python "$C/study84.py" "$D"
python "$C/complete.py" "$D/trial"
python "$C/audit84.py" "$D"
python "$C/audit85.py" "$D"
python "$C/changes.py" "$D"
python "$C/explorer.py" "$D" > "$D/explorer.json"
cmp "$D/explorer.json" "$C/scores.json"
```

The optional interface checks use Node, Playwright and Chromium. Set `CHROMIUM` to the executable if needed and run `node "$C/browser-check.cjs" "$C/lab.html" "$C/scores.json"`.
