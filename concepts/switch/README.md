# Can a CPU learner recognise when its assumptions fail?

**In two fresh tests it detected 41 of 48 unfamiliar rules each time.** It never falsely rejected a compatible rule in 144 opportunities across the two tests. The learner made each decision using only the evidence available at that moment. We could replay the reasoning behind every switch.

There are important limits. We supplied two ways to reason and a test for contradictions. The learner chose when to change methods. A truthful simulated teacher, a small world of predefined facts and unchanging rules made these checks possible. This work does not establish general intelligence, language understanding or speed on a laptop.

[Open the offline lamp experiment](lab.html). Try **A + B**. Each switch alone lights the lamp. If turning on both leaves it dark, the independent-switch explanation cannot work. Try the other lamp rules, then use the results explorer to compare methods and budgets. The lamp is an illustration. The measured studies used graphs of connected objects.

## What can convince it to switch?

Imagine a delivery service. Our [previous learner](../questions/README.md) assumes any working route gets a package through unless some set of obstacles blocks every route. A fact can be a route or an obstacle, never both. Adding a fact cannot remove an obstacle.

1. Every successful delivery has at least one route. If only one possible route remains, that fact must be a route.
2. If a smaller situation fails and a larger one succeeds, the smaller one cannot have a route. Any obstacle in the smaller situation would also block the larger one. The same deduction applies if the only extra facts in the failure are already known to be routes.
3. A contradiction arises when a success has no possible route left, or when a required route has been ruled out. The learner saves the evidence and changes to a decision diagram. That method learns which combinations of facts matter by comparing examples with opposite answers.

The passive detector waits for such evidence while following the previous questions. The active detector also checks the empty situation, tries splitting a successful example in two, tests proven routes together and can add a route to a blocked situation. These checks spend part of the same budget. Neither detector sees the hidden rule, problem type or evaluation objects. Failing to find a contradiction leaves the starting assumption in place. It does not prove that the assumption is right.

## Two fresh tests

We fixed the [first plan](plan.md) before drawing 144 subjects and the [second plan](branch.md) before drawing another 144. Development used previous cases and a separate pilot. The main comparison used 48 follow-up attempts, including 12 refusals, after the same opening history on each problem. Each learner got 36 new answers. Each subject then faced 240 decisions about new objects.

### Did the learner detect the wrong assumption?

| Unfamiliar rule | First test, active | Second test, active | First test, passive | Second test, passive |
|---|---:|---:|---:|---:|
| Both facts required | 11/12 | 11/12 | 4/12 | 5/12 |
| Odd number of three facts | 11/12 | 12/12 | 6/12 | 3/12 |
| At least two of three facts | 12/12 | 12/12 | 4/12 | 5/12 |
| Each route has its own obstacle | 7/12 | 6/12 | 0/12 | 0/12 |
| **Total** | **41/48** | **41/48** | **14/48** | **13/48** |

Among the 41 detected cases the median switch occurred on attempt 16 in the first test and attempt 10 in the second. On the seven missed cases the learner made **146 of 150 errors** in the first test and **93 of 94** in the second. The four types were unfamiliar to the starting model. No dedicated solver for any of them was supplied.

### Were its answers better?

Each row below covers 11,520 decisions on the 48 unfamiliar problems in one test. Balanced score gives equal weight to correct yes and no answers within each problem, then averages across problems. Wrong and withheld answers both count as misses. Exact requires the hidden rule itself, including combinations absent from the evaluation graph.

| Test | Approach | Correct | Wrong | Withheld | Balanced | Exact rules |
|---|---|---:|---:|---:|---:|---:|
| First | Previous learner | 8,449 | 1,326 | 1,745 | 67.31% | 6 |
| First | Passive | 9,917 | 1,339 | 264 | 78.04% | 9 |
| First | Active | 11,040 | 150 | 330 | 94.23% | 37 |
| First | Diagram from the start | 10,940 | 38 | 542 | 94.26% | 38 |
| Second | Previous learner | 8,978 | 1,178 | 1,364 | 72.82% | 4 |
| Second | Passive | 9,968 | 1,190 | 362 | 80.88% | 8 |
| Second | Active | 11,335 | 94 | 91 | 97.46% | 38 |
| Second | Diagram from the start | 11,451 | 2 | 67 | 99.23% | 44 |

Always using a diagram worked particularly well on the unfamiliar rules. It struggled with the compatible ones. Across the 72 compatible subjects in the second test, it made 229 errors and withheld 627 decisions. The active learner made six errors and withheld 34. The previous learner was even stronger on that group, with four errors and 14 withheld.

For the second unfamiliar set, active checks corrected 1,086 previous mistakes, restored 1,314 withheld decisions and lost 43 previously correct ones. Eleven errors occurred on cases that had been correct or withheld. A smaller budget made a difference. At 32 attempts the active learner had already identified 39 of 48 unfamiliar rules in each test but recovered only 21 and 25 exact rules. The balanced scores then were 77.74% and 86.68%.

### What actually helped?

The previous learner already had a fallback diagram. When we fitted its predictor to the active learner's answers, their predictions agreed on **all 288 subjects at all six checkpoints**. The extra checks changed the information gathered. Changing the final prediction method on the same evidence supplied no measurable gain.

The second test separated two ways of asking questions after the first contradiction. The two branches shared every question and answer up to that point. One continued using the previous question policy. The other switched to diagram questions. Both used the previous predictor to read out their answers, and both paid for the shared history.

| Follow-up policy on 48 unfamiliar subjects | Correct | Wrong | Withheld | Balanced |
|---|---:|---:|---:|---:|
| Continue the previous policy | 10,660 | 93 | 767 | 91.70% |
| Switch to diagram questions | 11,335 | 94 | 91 | 97.46% |

The switch recovered 675 additional correct decisions, with one more mistake. Only four subjects changed their predictions. On the 41 subjects with a proof, the corresponding balanced scores were 91.24% and 97.98%, with zero and one mistakes. At 32 attempts the gain across all 48 was only 0.11 points. The planned test required five points gained **and fewer errors**. It failed the error condition. The clearest benefit came from actively challenging assumptions early.

### Did it still catch exceptions?

A correct exception decision rejects a delivery with an available route and a real obstruction. We required at least 60% in each group separately.

| Compatible rule type | Previous, first | Active, first | Previous, second | Active, second |
|---|---:|---:|---:|---:|
| Familiar rules | 58/65 | 54/65 | 55/60 | 44/60 |
| Three alternative routes | 16/20 | 14/20 | 14/18 | 12/18 |
| Two independent obstacles or groups | 37/37 | 37/37 | 37/37 | 37/37 |

All three groups cleared the minimum in both tests. The decline on the familiar group deserves attention. In the second test the active learner withheld 16 of 60 exceptions there. It incorrectly approved six of 18 exceptions on three-route problems. Challenging assumptions uses questions that might otherwise identify rare obstacles.

**The main detection and performance criteria passed twice.** The plans required at least 75% detection overall, 50% in every unfamiliar type, no false switches, at least ten balanced points gained and 25% fewer errors on unfamiliar problems, and at most two points lost on compatible problems. Active detection also exceeded passive detection by more than ten points and improved the unfamiliar balanced score in each draw. The extra test of the post-contradiction policy had a separate outcome as described above.

### Harder stress tests

Each draw included another 24 random rules. All 48 happened to be incompatible according to their full hidden truth tables. The active learner rejected 22 of 24 in the first test and 21 of 24 in the second. It recovered **none** of these arbitrary rules exactly. On the second nine-fact set it made 395 mistakes and withheld 659 decisions out of 2,880. Nine independent binary facts have 512 possible settings. Recognising an invalid assumption is much easier than learning the correct replacement with limited data.

Across all 144 problems in each draw, including random tables, active checks scored 93.35% and 94.23% balanced against 81.13% and 83.85% for the previous learner. Always using the diagram scored 89.75% and 91.82%. In the second draw the diagram made six fewer errors overall and withheld 774 more decisions. These totals reflect the chosen mix of simulated problems. Decisions within a subject are correlated.

## Measurement and verification

The base revision is `8f313263b3ba5e78b4dc9ceadc99460ab6fde5b0`. The [first manifest](lock.sha256) and [second manifest](branch.sha256) supply the seeds. All cases were kept. Every subject uses a 15-object training graph and a separate 16-object evaluation graph. The 258 available facts describe directed paths of up to three steps. The learner builds graphs for questions and measures actual paths because adding edges can create extra paths. The simulated teacher declines one randomly chosen attempt in each block of four follow-ups. Retries cost another attempt. Across subjects there were 3,878 opening attempts in the first test and 3,788 in the second before the 48 follow-ups per subject per policy.

The [compact scores](scores.json) include all budgets, groups and methods. The columns field gives the order. The study archive contains the raw cases, questions, replies, contradiction certificates, saved models or fixed-solver counts, predictions, timings and original summary files. The verifier reconstructs all graph labels, reruns both detectors, checks the shared histories and validates each proof one step at a time. It checks all claimed exact matches and all saved predictions using the earlier solver where applicable. Separate tests enumerate every one of the 6,561 partially answered three-fact tables to check for false proofs. The verifier shares some code with the study. No independent hardware benchmark was performed.

Measured on a cloud AMD EPYC 9V74 CPU with three concurrent workers, Python 3.12.14, no GPU or language model. Median elapsed milliseconds per subject, through all checkpoints and excluding test scoring, follow. The active and passive paths include fitting the comparison predictor. These are experiment times.

| Draw | Shared setup | Previous | Diagram | Passive | Active |
|---|---:|---:|---:|---:|---:|
| First | 164.5 | 103.5 | 69.0 | 112.2 | 105.0 |
| Second | 162.1 | 98.4 | 65.5 | 106.3 | 96.5 |

A wrong teacher reply could manufacture a contradiction. A genuine change in the rule could do the same. Neither was tested. The next useful question is whether a check targeted at route-specific obstacles can close the largest remaining gap while preserving rare exceptions.

### Reproduce

Run from the archive or repository root using Python 3.12 with the standard library. Use a fresh output directory. Compare the regenerated scores with the supplied snapshot. Raw timings will vary.

```sh
export PYTHONPATH=concepts:concepts/revision:concepts/design:concepts/repair:concepts/growth:concepts/questions:concepts/switch
C=concepts/switch
D=replay
for manifest in growth/lock questions/lock questions/probe switch/lock switch/branch
do
  sha256sum -c "concepts/$manifest.sha256"
done
python "$C/study80.py" "$D/run"
python "$C/continue81.py" "$D/branch"
python "$C/audit.py" "$D"
python "$C/snapshot.py" "$D" > "$D/snapshot.json"
cmp "$D/snapshot.json" "$C/scores.json"
python "$C/checks.py" -v
```

To check the bundled raw data directly, use `python "$C/audit.py" stage2-runs/switch`. The optional interface check uses Node, Playwright and Chromium.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" "$C/lab.html" "$C/scores.json"
```
