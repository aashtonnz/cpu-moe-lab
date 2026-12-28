# When only part of a rule is wrong

**Keeping what the learner could verify helped it learn sooner.** In a repeat test, it recovered the full rule in 31 of 48 problems after 32 follow-up attempts. A learner that used the same comparisons and rebuilt the explanation after finding a contradiction recovered four. By 48 attempts the gap had narrowed to 41 versus 36. Both studies missed a separate safety check for rare exceptions.

[Try the two-road demo](lab.html). The bridge closes in high water. Does the mountain pass close too? Test it in high water, then in snow. If the pass stays open in high water, the learner can keep both roads in its explanation and change what it thinks closes them. The map illustrates the idea. The table beneath it shows measured results.

## What changed

The [previous learner](../switch/README.md) assumed an obstacle affected every route. It missed 11 of 24 contradictions when the roads had different obstacles. In development, waiting for stronger evidence before comparing roads raised detections from 20 to 22 on those same 24 cases. We excluded those cases from both fresh tests.

We tried four methods on each problem.

1. **Previous learner** uses the original questions and requires proof of a contradiction before switching methods.
2. **Compare and rebuild** adds up to four answered checks within the same budget. It can test a route alone, add or swap a route while holding other facts fixed, or test likely causes directly. For matched comparisons it waits until at most eight possible obstacles remain for one blocked route. After a contradiction it learns a decision diagram from all the evidence. The diagram represents combinations of facts that lead to yes or no.
3. **Compare and repair** asks the same questions as the second method through the first contradiction. It tries to verify each proposed route on its own, then narrow down the cause of each closure. It allows zero or one obstacle per route. It requires a consistent assignment across routes and a successful solo test for each retained route. Otherwise it uses a diagram for predictions. Remaining possibilities can lead it to withhold an answer.
4. **Diagram from the start** learns combinations throughout, with its own questions.

Repair changes both the follow-up questions and the way predictions are made after a contradiction. These tests measure their combined effect. We supplied the repair strategy and the one-obstacle assumption. The main problems match that assumption by design.

## Two fresh studies

We fixed the [first plan](plan.md) before generating 228 problems. An early advantage appeared at 32 attempts. We then fixed a [repeat plan](early.md) and tested the unchanged code on another 228. Each study had 48 primary problems with two routes and different obstacles. Each of those problems had 240 test decisions, giving 11,520 decisions per row. Decisions from the same problem are related.

A **detection** means the answers rule out a shared explanation. An **exact rule** requires identifying the relevant facts and recovering the entire rule, even for combinations absent from the test graph. The counts below include outcomes after falling back to a diagram. All four methods had access to the same opening observations.

| Study | Attempts | Method | Detected / 48 | Exact / 48 | Right | Wrong | Withheld |
|---|---:|---|---:|---:|---:|---:|---:|
| First | 32 | Previous | 30 | 0 | 10,939 | 232 | 349 |
| | 32 | Compare and rebuild | 41 | 2 | 10,868 | 155 | 497 |
| | 32 | Compare and repair | 41 | **33** | 11,294 | 122 | 104 |
| | 32 | Diagram from the start | — | 0 | 10,521 | 226 | 773 |
| Repeat | 32 | Previous | 21 | 1 | 10,560 | 424 | 536 |
| | 32 | Compare and rebuild | 41 | 4 | 10,591 | 278 | 651 |
| | 32 | Compare and repair | 41 | **31** | 10,961 | 217 | 342 |
| | 32 | Diagram from the start | — | 0 | 10,530 | 313 | 677 |
| First | 48 | Previous | 32 | 29 | 11,308 | 158 | 54 |
| | 48 | Compare and rebuild | 45 | 41 | 11,382 | 54 | 84 |
| | 48 | Compare and repair | 45 | **41** | 11,376 | 54 | 90 |
| | 48 | Diagram from the start | — | 34 | 10,975 | 24 | 521 |
| Repeat | 48 | Previous | 22 | 20 | 11,185 | 282 | 53 |
| | 48 | Compare and rebuild | 45 | 36 | 11,168 | 63 | 289 |
| | 48 | Compare and repair | 45 | **41** | 11,231 | 60 | 229 |
| | 48 | Diagram from the start | — | 35 | 11,407 | 60 | 53 |

**The early result repeated.** At 32 attempts in the repeat, repair recovered 27 additional rules, gave 370 more correct answers and made 61 fewer mistakes than rebuilding. It caught 397 of 479 cases where every available route was blocked (82.9%), up from 316. All four early criteria passed.

**The advantage shrank with more questions.** At 48 attempts repair needed five additional exact rules with no extra errors compared with rebuilding. It tied in the first study and passed by exactly five in the repeat. In each study it retained routes on 39 primary problems and recovered 38 of those rules exactly. Three further exact rules came from diagrams. In the repeat, using a diagram from the start gave 176 more correct answers than repair with the same number of mistakes.

Against the previous learner, detection passed the 80% target at 48 attempts and improved by more than 15 percentage points at 32 in both studies. At 48 attempts, errors fell by 66% and 79%, clearing the 30% target. Correct answers rose by 68 and 46. The difference matters because repair also withheld 36 and 176 more answers. Repair caught 368/380 and 461/479 complete closures and recognised all 76 and 96 cases where another route still worked.

## Where it failed

**The full test failed in both studies.** We required at least 60% of complete closures to be recognised in each of three groups where the original assumptions actually work. Each study had 72 such problems. There were zero false switches. The balanced score stayed within the two-point allowance (99.38% versus 99.45% previously, then 99.64% versus 99.63%). Those high scores hide failures on three-route problems.

| Compatible rules at 48 attempts | First, previous | First, repair | Repeat, previous | Repeat, repair |
|---|---:|---:|---:|---:|
| Familiar rules, 48 problems | 46/61 | 47/61 | 56/67 | 49/67 |
| Three routes, shared conditions, 12 problems | 7/16 | **6/16** | 16/22 | **13/22** |
| Two ways to block all routes, 12 problems | 41/41 | 41/41 | 35/38 | 35/38 |

The fractions count complete closures caught. The small denominators make the estimates uncertain. In the repeat one more correct decision would have cleared the three-route threshold. Because the learner never changed methods on these problems, the choice of questions before a contradiction also needs testing.

| Additional tests at 48 attempts | Problems per study | First, exact with repair | Repeat, exact with repair |
|---|---:|---:|---:|
| One route always open when present | 16 | 5 | 7 |
| Three routes with individual obstacles | 16 | 1 | 0 |
| Two obstacles must coincide on each route | 16 | 0 | 0 |
| Both, majority or odd count required | 36 | 32 | 31 |
| Random rules with five or nine facts | 24 | 0 | 0 |

A diagram from the start recovered 15 of 16 rules with an always-open route each time. When each route needed two simultaneous obstacles, repair caught only 5 of 10 and 10 of 28 complete closures. It still answered every test decision correctly on six and seven of those problems. A perfect score on one graph can hide a wrong explanation.

## Measurement and replay

Each problem used a hidden rule over 258 possible facts about short paths between objects. An opening session used a 15-object training graph and shared auxiliary examples. It cost 5,672 and 5,878 attempts across the two studies respectively, including 1,098 and 1,183 for the primary groups. Each method then had 48 attempts per problem. The simulated teacher gave truthful answers and declined one randomly scheduled question in every four. Retries used budget. The 32-attempt checkpoint therefore included 24 new answers.

The methods saw neither the group labels nor the hidden rules or test data. We scored all ordered pairs of distinct objects in a new 16-object graph. Balanced score averages yes and no recall with equal weight, then averages across problems. Withheld answers count as misses. [Saved scores](scores.json) cover all six checkpoints. The [audit](check_run.py) replayed question selection with the learner code and checked proofs, predictions and outcomes against the saved data. Across both studies it checked 87,552 follow-up attempts and 758 method-specific proof records. This is a software check by the experiment author.

The runs used Python 3.12.14 on a cloud AMD EPYC 9V74 with four virtual CPUs and three workers. No GPU or language model was involved. Median elapsed milliseconds per problem through all checkpoints, excluding test scoring, were as follows.

| Study | Shared setup | Previous | Rebuild | Repair | Diagram from start |
|---|---:|---:|---:|---:|---:|
| First | 143.9 | 92.2 | 86.2 | 81.8 | 59.3 |
| Repeat | 187.3 | 116.6 | 109.1 | 105.5 | 77.8 |

These measurements cover structured reasoning with a simulated teacher. They leave open whether an assistant can learn from ordinary language or sustain 100 tokens per second on a laptop.

From the repository root or extracted archive, use a new output directory. The first and second draws use the bytes of the respective lock files as seeds. Timing will vary. The final comparison excludes timing.

```sh
set -e
export PYTHONPATH=concepts:concepts/revision:concepts/design:concepts/repair:concepts/growth:concepts/questions:concepts/switch:concepts/scope
C=concepts/scope
D=replay
for m in growth/lock questions/lock questions/probe switch/lock switch/branch scope/lock scope/early
do
  sha256sum -c "concepts/$m.sha256"
done
python "$C/study82.py" "$D/run"
python "$C/repeat.py" "$D/repeat"
python "$C/check_run.py" "$D"
python "$C/snapshot.py" "$D" > "$D/snapshot.json"
cmp "$D/snapshot.json" "$C/scores.json"
python "$C/checks.py" -v
```

For the saved raw records in the archive, set `D=stage2-runs/scope` and run the audit directly with the same Python path. The optional browser checks use Node, Playwright and Chromium. Run `node "$C/browser-check.cjs" "$C/lab.html" "$C/scores.json"` with `CHROMIUM` set to the browser executable if needed.
