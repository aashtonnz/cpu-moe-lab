# Learning from a counterexample on a CPU

A learner can discover an exception by asking a question it expects to get right. In one trial it had settled on a rule. At question 28 it predicted yes and the teacher said no. Six more complicated explanations fit all 28 answers. Two further questions narrowed them to the right rule. It then got all 240 decisions right on a new set of objects.

**Which examples it could ask about made a large difference.** With a fixed budget of 64 questions, a follow-up learner resolved 8 of 54 rare exceptions using one situation and all 54 when it could ask about five. In a separate group where the needed rule was more complex than any it could construct, access to more situations introduced 12 errors and caused 1,440 decisions to be withheld.

This prototype combines predefined operations into new rules. We supplied the operations, the facts and a simulated teacher that answers perfectly. The program never reads the English description and it cannot invent an arbitrary new operation. This work tests a reasoning component of the [CPU project](../../README.md). Fluency, real-world reliability and laptop speed remain open.

## See what changed

Open **Exception-lab.html** in the study bundle. The first example is two-part exception 06. Select **First round**, then **32**, **48** and **64 questions**. The outlined squares show the actual exceptions. By 48 questions the middle learner has resolved all four. The left one still has 90 possible rules after 64 answers. The simpler learner on the right reaches a contradiction and blocks the problem. Select three-part exception 08 to see wrong decisions. The viewer replays all 60 follow-up subjects and their recorded predictions.

## What counts as learning

Each problem has three kinds of directed link. A candidate can follow links forward or backward. For a concrete analogy, two people may qualify as collaborators if they worked on the same record, unless both were guest performers and appeared on different tracks. The tests use abstract links. There are no real people, records or natural language inputs.

Each training situation contains 15 objects. Each test has 16 different objects and 240 ordered pairs, excluding self-pairs. All links are known. A teacher labels a requested training pair. Examples are selected to split the remaining explanations as evenly as possible. A check asks a question where the explanations already agree. Every response costs one question. When the survivors disagree on a test pair, the learner records **unsure**. If none survive, the whole problem is **blocked**. In the tables, correct, wrong, unsure and blocked sum to the number of pairs.

Balanced score averages the fraction of real positives and real negatives answered correctly, then weights each subject equally. Unsure, blocked and wrong all count as misses. Each subject contributes many related pairs. The sample sizes for learning are 48 and 60 problems. Test graphs were generated separately under the same target rule, with 1–4 actual training exceptions and 1–5 test exceptions required on the original graph pairs for exception subjects.

## T-66 · Repair after a failed check

The [first plan](plan.md) specified 48 synthetic problems and a primary comparison at 32 questions. The old set contained 33,411 programs, each following one short path or accepting either of two paths. On contradiction the [learner](learn.py) considers four-step paths, reversed yes/no labels and rules of the form “P unless Q”. It constructs only exception combinations that agree with all previous replies. The wider set contains 101,271 programs. Targeted checks cycle through two predicted positives and one predicted negative, favouring untested paths.

| Approach, up to 32 replies | Correct | Wrong | Unsure | Blocked | Balanced score | Correct / wrong on 51 exceptions |
|---|---:|---:|---:|---:|---:|---:|
| Stop at agreement | 9,589 | 1,931 | 0 | 0 | 79.77% | 14 / 37 |
| Check and block | 4,061 | 19 | 0 | 7,440 | 35.08% | 0 / 9 |
| Check and repair | 11,132 | 71 | 77 | 240 | 94.35% | 16 / 16 |
| Repair with random checks, one seed | 11,358 | 57 | 105 | 0 | 96.72% | 7 / 37 |
| Start wide | 10,013 | 33 | 274 | 1,200 | 81.98% | 18 / 9 |

**Repair missed the decision criterion.** Its 12.36-point balanced advantage over starting wide exceeded the planned five points, but it made more errors overall and on the exceptions. Delaying expansion meant some checks arrived too late. The repair approach used 1,527 of 1,536 available replies compared with 1,490 for starting wide. The random order got more ordinary cases right while missing 37 actual exceptions.

Repair triggered on 31 subjects. It recovered all 240 test answers on 16 of them, including five longer paths, six negations and five one-part exceptions. It recovered none of the two-part exception subjects. Across the 31 triggers, repair released 7,071 correct and 52 wrong answers that blocking would have withheld. By 64 questions it had triggered 36 times and recovered 19 subjects perfectly.

The opening example is `unless-03`. In `unless-09` the first contradiction arrived at question 49. In `double-02` even all 210 training answers supported a single wrong rule that made 12 test errors. Agreement on one situation was insufficient evidence.

[Primary scores by group](run-scores.json) · [Generator](generate.py) · [Scorer](study.py)

## T-67 · Test a rule in other situations

The [follow-up plan](followup.md) used a new draw of 60 problems. After the same first 24 replies, the [new learner](variety.py) reopens the previous rules and considers “P unless both Q and R”. That gives 8,588,439 possible combinations including the earlier rules. It uses bit sets to keep compatible combinations. It can revisit a confident answer even when no earlier check has failed. A simpler control uses the earlier language with the same access to extra situations.

The 48 problems within reach included six each of ordinary paths, alternative paths, longer paths and reversed answers, plus twelve each of one-part and two-part exceptions. The additional 12 require a three-part exception. The simulated teacher can label questions about four additional graphs for the same problem. The test graph remains separate.

| Up to 64 questions, 48 problems within reach | Correct | Wrong | Unsure | Blocked | Balanced score | Exceptions correct |
|---|---:|---:|---:|---:|---:|---:|
| One situation | 11,078 | 0 | 442 | 0 | 85.33% | 8/54 |
| Five situations | 11,469 | 0 | 51 | 0 | 97.66% | 54/54 |
| Five situations, simpler rules | 8,879 | 1 | 0 | 2,640 | 77.08% | 29/54 |

The first two methods used exactly 3,072 replies each. Access to extra situations passed the planned comparison with a 12.33-point gain and no added errors. Five situations yielded perfect test answers on 42 subjects. Only 41 had a unique rule. All 51 unresolved decisions came from ordinary single paths where unnecessary exceptions remained plausible. The simpler control solved all six ordinary subjects.

| Three-part exceptions, 12 harder problems | Correct | Wrong | Unsure | Blocked | Balanced score | Exceptions correct |
|---|---:|---:|---:|---:|---:|---:|
| One situation | 2,443 | 0 | 437 | 0 | 57.48% | 0/20 |
| Five situations | 1,428 | 12 | 0 | 1,440 | 49.02% | 2/20 |
| Five situations, simpler rules | 0 | 0 | 0 | 2,880 | 0% | 0/20 |

Across all 60 subjects five situations produced 12,897 correct decisions, fewer than the 13,521 from one situation. The extra questions exposed contradictions and blocked six harder subjects. In another case, `triple-12`, a simpler shortcut happened to get a perfect score. Success on a test graph does not establish that the intended explanation was learned.

[Follow-up scores by group](variety-scores.json)

## T-68 · Why did the extra situations help?

An independent reviewer noticed that 1,857 of 1,920 follow-up replies on the 48 covered problems came from the two graphs with more connections. In an exploratory [paired comparison](density.py) we reused all 60 subjects and the first 24 answers. We varied how many extra graphs were available and how often a possible link was present. At a given seed, every link in the sparse graph also appears in the denser one.

| Extra graphs | Link probability | Balanced score within reach | Correct exceptions | Unsure pairs | Balanced score on harder problems |
|---|---:|---:|---:|---:|---:|
| One | 9% | 88.56% | 19/54 | 357 | 58.14% |
| Four | 9% | 91.52% | 47/54 | 318 | 62.36% |
| One | 15% | 97.84% | 52/54 | 53 | 49.30% |
| Four | 15% | 99.63% | 54/54 | 6 | 16.51% |

On these graphs, one extra situation rich in connections was more useful than four sparse ones. With four dense additions the learner answered 11,514 of 11,520 covered pairs correctly, abstained on six and made no errors. It blocked ten of the twelve harder subjects and made four errors on the others. The four fixed seeds were shared across subjects. This is a follow-up on the same data, so the apparent benefit needs replication. [Detailed scores](density-scores.json).

**Next experiment.** Allow the learner to design a small example on which two competing explanations predict opposite answers. Charge a fixed cost for obtaining that answer. Compare against the dense examples on new subjects, including never-seen rule types and a teacher allowed to say “unknown”. A practical assistant needs a trustworthy way to answer these checks.

## Verification and costs

Run on 2026-12-28 UTC from base `f6b1e17979e2f8d33b091a34c5c9ec5ea22b41a7` with the accompanying source. Python 3.12.14 standard library, AMD EPYC 9V74 cloud VM, one process, no GPU or neural model. The [first manifest](lock.sha256) and [follow-up manifest](followup.sha256) determine the two synthetic draws. T-66 median fit through 64 answers or earlier stopping was 112 ms for repair and 127 ms for starting wide. These are single runs in fixed order per subject, excluding shared initialization, generation and scoring. T-67 selection times exclude the common prefix and graph tables and use cached teacher results. None of these timings measures text generation.

Two protocol issues surfaced during independent review. T-66 object names contained group identifiers, though the learner only uses integer indices. In T-67 the teacher constructor received a record containing the test graph, though it reads only the rule and group. A [strict replay](verify.py) replaced names with neutral labels and limited the T-67 teacher to its rules, group and training graphs. All 108 subjects reproduced every question, prediction and score exactly. The original frozen code is preserved for comparison.

An independent AI reviewer regenerated T-66 and T-67, checked selection, rule construction, teacher answers and scores, and verified the paired comparisons. No scoring discrepancies were found. The review did not establish historical freeze order or independently retime the trials.

## Reproduce

Run from the package or repository root. Use a fresh output folder. The study bundle contains the original raw subjects, questions, predictions, summaries and timings under `stage2-runs/revision`. Raw predictions follow ordered object indices with self-pairs skipped. Y and N mean yes and no, ? means unsure and B means blocked.

```sh
export PYTHONPATH=concepts
C=concepts/revision
D=replay
mkdir -p "$D"
python "$C/checks.py" -v
python "$C/generate.py" > "$D/subjects.jsonl"
python "$C/study.py" "$D/subjects.jsonl" "$D/run"
python "$C/variety.py" "$D/variety"
python "$C/density.py" "$D"
python "$C/verify.py" "$D"
python "$C/export.py" "$D/variety" Exception-lab.html
```

Optional browser check with Node, Playwright and Chromium installed.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser-check.cjs" Exception-lab.html "$D/variety/results.jsonl"
```
