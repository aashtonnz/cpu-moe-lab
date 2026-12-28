# Can a CPU learner design its own experiments?

**Yes. The most useful experiment was a challenge to a rule the learner already believed.** On 48 fresh problems with more conditions than it could express, one targeted question exposed all 42 explanations that made mistakes on the test. The ordinary next question exposed five. A reliable simulated teacher was essential. The challenge also rejected all six explanations that happened to get every test decision right.

For learning a rule in the first place, editing examples by hand-coded search fell short of the planned improvement. Selecting a good question from randomly generated examples worked at least as well in the main comparison. Both approaches answered all 11,520 decisions correctly within 48 attempts on 48 problems whose rules were within reach.

These are synthetic tests of a reasoning component. We supplied structured facts, a fixed rule language, and a teacher that can answer questions about fictional situations. The study does not measure conversation, language understanding or the [laptop throughput target](../../research/benchmark/README.md).

## Try the idea

Open [lab.html](lab.html) in a local browser. Choose a secret train route. The learner draws a map that divides the remaining rules as evenly as possible. Click **Ask the teacher** or **Teacher unsure**. Watch how an unanswered question changes the next map without ruling anything out. The learner sees only the replies. The page runs offline.

This is a small teaching example. It searches all 32,768 configurations of 15 links and distinguishes 12 route rules in three or four answered questions. The measured study used a much larger search space and a limited number of proposals per turn.

## T-69 · Learning by designing questions

The [plan](plan.md) and [frozen files](lock.sha256) define 72 generated problems. The learner first receives up to 24 reliable answers on a training graph. It uses the [previous study’s rule language](../revision/README.md), which contains 8,588,439 possibilities. Short paths can be followed forwards or backwards. Some connections count only when an exception is absent. An exception can require up to two additional paths. A separate simulated teacher sees the target rule and the question. Only the scorer uses the new test objects and answers.

Each method asks about the pair that most evenly divides the surviving predictions. Every question costs one attempt. The main condition declines every fourth follow-up question. A decline removes no explanation. We also ran a teacher that always answers.

- **Existing situations** uses the original graph and four densely connected 15-object graphs.
- **Sample** can also choose from 88 random four-object experiments on a disputed step.
- **Design** starts with the first 16 of those examples. It tries adding or deleting one directed link in each of two rounds of 36 possible edits. Some edits revisit the same example. This equalizes the maximum number of proposals, with fewer distinct proposals for design.

No teacher replies are used to rank proposals. Both experimental methods can fall back to the existing graphs. After agreement all three methods return to the same checking procedure. As an example, question 37 of `path-01` began with 58 explanations. The best starting example divided them 21 to 37 and the existing situations managed 28 to 30. A single edit produced a 29 to 29 split.

### Primary result with declines at 40 attempts

All 48 covered problems used 24 initial replies and 16 follow-up attempts, four declined. The test covers every ordered pair of distinct objects on a different 16-object graph. All 240 decisions per problem share a rule. They are correlated. Each balanced score averages positive and negative recall within a problem and then gives the problems equal weight. Unanswered and blocked decisions count as misses.

| Question source | Correct | Wrong | Unsure | Balanced score | Actual exceptions correct | Unique rules |
|---|---:|---:|---:|---:|---:|---:|
| Existing situations | 11,164 | 0 | 356 | 90.68% | 40 / 67 | 26 |
| Sample | 11,372 | 0 | 148 | 96.55% | 41 / 67 | 26 |
| Design | 11,301 | 0 | 219 | 95.43% | 39 / 67 | 26 |

Design improved the balanced score by 4.74 percentage points before rounding, short of the planned five, and resolved one fewer exception. It also failed to beat sampling on either planned measure. Of 322 small experiments actually asked by Design, edits improved the initial split on 271. A better split on one turn did not guarantee a better final answer. Much of the gain over existing situations came from ordinary single paths, where unsure answers fell from 214 to 29.

With 48 attempts, both Sample and Design answered all 11,520 covered cases correctly, including all 67 exceptions. They uniquely identified 46 rules. Two problems still admitted multiple explanations. Existing situations left 134 decisions unresolved. With a fully reliable teacher both methods using small examples reached perfect covered scores by 40 attempts.

### Where it failed

At 40 attempts with declines, on 12 problems requiring three-part exceptions, Design got 2,823 decisions right, 13 wrong and withheld 44. Sample got 2,823 right, 15 wrong and withheld 42. Existing situations got 2,641 right, 11 wrong and withheld 228. The higher coverage came with more errors. All 12 exclusive-or problems, where exactly one of two paths must exist, produced conflicts and blocked all 2,880 decisions. These conflicts arose before any declined reply.

[Primary counts by group](run-scores.json) · [Planning code](design.py) · [Study and scorer](study69.py)

## T-70 · A question that can disprove an explanation

The [second plan](challenge.md) and [manifest](challenge.sha256) used 72 fresh subjects. We used Sample and paused at the first unique exclusion rule, within 48 attempts. All 72 qualified. If the learner believes “P holds unless both Q and R hold”, create separate chains from A to B for P, Q and R, sharing only their endpoints. The learner must predict **no**. A teacher answering **yes** has supplied a counterexample. This can expose a missing condition the learner cannot yet name.

We compared that construction with adding random links to the same chains and with asking the next ordinary question. Each comparison costs one extra attempt. The 72 subjects used 2,845 attempts before the final questions, including 237 declines. Each alternative cost another 72 attempts from that same point. No learner sees the other replies. The 24 problems with one or two exception conditions had perfect predictions and no challenge rejected them.

On 48 problems with three or four exception conditions, 42 provisional rules made 112 errors. Six other rules matched every test answer by coincidence. The table assumes a challenge disagreement blocks the entire subject.

| Reliable final reply | Flawed rules caught / 42 | Perfect test sets blocked / 6 | Errors prevented / 112 | Correct decisions withheld |
|---|---:|---:|---:|---:|
| Ordinary question | 5 | 0 | 10 | 1,190 |
| Chains with extra links | 22 | 1 | 61 | 5,459 |
| Separate chains alone | 42 | 6 | 112 | 11,408 |

The construction passed the detection criterion, but blocking whole subjects left **zero decisions released** on the harder group. With one quarter of final replies unavailable, the same check caught 31 of 42 flawed rules and prevented 84 of 112 errors. The six apparently perfect shortcuts matter because a test can miss real flaws.

[Challenge code](challenge.py) · [Corrected summary](challenge-scores.json)

## T-71 · What can we still answer?

This is an exploratory reanalysis of the same cases, after seeing T-70. It assumes every valid answer requires some single short path and exceptions can only turn a yes into a no. For each trusted positive example, eliminate every possible main path that fails to reach the destination. When a challenge fails or goes unanswered, answer **no** only where no remaining main path connects the new pair. Withhold everything else. A missed teacher reply never supplies evidence for a path.

| Harder tasks, one quarter of final replies unavailable | Correct | Wrong | Unsure or blocked |
|---|---:|---:|---:|
| Block whole subject only after contradiction | 2,852 | 28 | 8,640 |
| Withhold only where the learned exception changed the answer after contradiction | 11,392 | 58 | 70 |
| Check possible main paths only after contradiction | 9,759 | 28 | 1,733 |
| Check possible main paths after contradiction or silence | 9,200 | 0 | 2,320 |

**All 9,200 retained answers in the last row were negative.** Training evidence alone already justified 9,094 of them under the assumed rule family. The sparse reply added 106 across three subjects. On the 24 easier subjects that policy retained 5,570 correct decisions and withheld 190, including 172 correct positives. It is unsafe to generalize the necessary-path assumption to tasks that can be satisfied in several unrelated ways. [Analysis](diagnose.py) · [Counts](diagnosis-scores.json)

The next useful test is to recover positive answers using targeted questions about missing conditions. Include fresh problems where no single path is necessary, and measure how many previously withheld yes answers return without introducing errors.

## Measurement and review

Run on 2026-12-28 UTC from base `b309d7c5c4f28c2bad04751e97c7b823baaec705` with the accompanying source. Python 3.12.14 standard library, one process on an AMD EPYC 9V74 cloud VM. No GPU or neural model. On the 48 covered T-69 problems, median shared preparation was 167 ms. The slowest took 4.62 seconds after 24 negative replies left 20,007 candidates. Median follow-up times through 64 attempts or earlier stopping under declines were 17 ms for existing situations, 55 ms for Sample and 54 ms for Design. The slowest Design follow-up took 1.55 seconds. Single fixed-order runs exclude initial creation of the shared dense tables and final scoring. They include simulated teacher computation. Real teacher effort may vary sharply by question.

An independent AI review checked raw predictions, question selection, candidate sets, teacher separation, declines and scoring. The frozen T-70 summary reused the key `declines` for a count and then the policy breakdown. The original remains in the archive. The [companion analysis](diagnose.py) restores `decline_count` from individual schedules and checks that the original totals agree. Six of 24 covered and 12 of 48 harder final checks were declined. Timing and historical freeze order were outside independent verification.

## Reproduce

Run from the repository or bundle root in a fresh output directory. The supplied archive contains the raw graphs, answers, predictions, planning histories and timing results in `stage2-runs/design`. The T-69 and T-70 generators use their respective manifest bytes as seed material. In T-69, `code` is a 36-bit link mask in the order defined by `EDGES` in [design.py](design.py). Use `small(code)` to recover the graph. The learner asks about objects 0 and 1. The sequence in `trail` gives candidate graphs and the smaller side of each split.

```sh
export PYTHONPATH=concepts:concepts/revision:concepts/design
C=concepts/design
D=replay
python "$C/study69.py" "$D/run"
python "$C/challenge.py" "$D/challenge"
python "$C/diagnose.py" "$D"
DESIGN_RUNS="$D" python "$C/checks.py" -v
```

The optional UI check needs Node, Playwright and Chromium.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" "$C/lab.html"
```
