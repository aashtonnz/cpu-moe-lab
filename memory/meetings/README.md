# Can the parcel reader handle a meeting calendar?

**The trained parcel reader could not answer any of the 40 meeting questions.** We could reuse its network design, train it on scheduling language and connect it to a new calendar engine. That worked for some forms of English. On fresh wording, a simpler program that picked out names, days and times beat every neural reader.

The most useful discovery was how often our own language checks got in the way. They prevented errors on ambiguous instructions, but they also turned away ordinary requests. Even when we supplied the correct fields, the checks blocked 26 of 40 questions in the fresh test. The next experiment should measure whether a reader can distinguish a harmless change in phrasing from a change in meaning.

## A one-minute difference

A meeting starts at 16:23 and lasts half an hour. A new meeting at 16:53 fits. One at 16:52 clashes. The direct reader got both right. The neural readers asked for clarification on both. Open pair 12 in the fresh test of the offline comparison to inspect it.

This is a simulation with one calendar, single-word meeting names, 24-hour times, 30-minute meetings and a choice of today or tomorrow. A new time replaces the previous one for that name, even across days. A cancellation removes it. A separate program checks overlaps and finds start times. The system never accesses a real calendar. These experiments measure reading and decision time on a cloud CPU. They provide no measurement of laptop text generation or general conversation.

## How we tested

An independent AI reviewer wrote [two](independent.json) [sets](second.json) of fictional schedules without seeing the implementation. Each set contains 20 pairs of ordinary questions, with a change that should alter the answer. Ten pairs ask for start times and ten ask about availability. A further 12 pairs add an unsupported condition to a normal request. A second reviewer checked the scoring. We froze both experiments before opening their respective cases. Compare methods within each set. The second set uses different wording, so a change between sets can reflect difficulty.

A verified answer requires the correct answer, complete sequence of meeting records, question fields and supporting meeting IDs. UNKNOWN means the meeting is absent on the requested day. CLARIFY means the system declined to answer and counts as a miss on ordinary cases. All ordinary decisions returned by the methods below were verified. The rest were clarifications. For a control pair the reader must both understand the ordinary version and decline the unsupported version. Refusing both earns no credit.

## First test · What transferred?

The unchanged parcel program rejected clock punctuation before inference. The same frozen network with clock input handling, new field meanings and the calendar engine also got 0/40. The first hand-written calendar grammar only recognized 2/40. Its sentence patterns proved too narrow to be a strong baseline.

| Strict checks, first test | Start / 20 | Availability / 20 | Verified / 40 | Pairs / 20 | Control pairs / 12 | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| 2,048 examples, random weights, seed 42 | 5 | 2 | 7 | 3 | 3 | 0.099 |
| 2,048 examples, routing weights, seed 42 | 10 | 0 | 10 | 5 | 2 | 0.108 |
| 16,384 examples, random weights, seed 42 | 12 | 10 | 22 | 11 | 11 | 0.419 |
| 16,384 examples, routing weights, seed 42 | 16 | 6 | 22 | 11 | 12 | 0.495 |

The [primary comparison](plan.md) used 2,048 examples. Starting from routing weights improved verified pairs from 3 to 5, 6 to 7 and 4 to 7 for seeds 42, 43 and 44. Strict checks rejected all 12 unsupported cases for every run. This met the small study target. The primary reader still refused every availability question and only handled two normal control requests. Faster refusals pull the median down. The primary median among the ten answered questions was 0.424 ms.

The larger comparison used more examples and more epochs together. Both versions got 22/40. With only basic checks they got 24/40 but each treated “Willow might start today at 16:30” as definite. The stricter checks caught “might” and also refused two ordinary questions containing “due to start”. Giving the correct fields to the checks allowed 32/40 ordinary cases. See [all first scores](summary.json).

## Fresh test · What helped?

The first network encoding made unfamiliar capitalized names look identical to times. One reader swapped Thistle and 15:15. In the [second experiment](second-plan.md) we tested a distinct clock token. The token changes its embedding and the unknown-word indicator together. Every matched run starts from the routing weights and uses the same initial parameters, examples, order and settings within its pair of runs.

| Fresh test | Start / 20 | Availability / 20 | Verified / 40 | Pairs / 20 | Control pairs / 12 | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Direct extraction | 4 | 10 | 14 | 7 | 8 | 0.048 |
| Shared unknown token, seed 42 | 2 | 2 | 4 | 2 | 6 | 0.330 |
| Distinct clock, seed 42 | 4 | 4 | 8 | 4 | 7 | 0.365 |
| Shared unknown token, seed 43 | 2 | 0 | 2 | 1 | 6 | 0.305 |
| Distinct clock, seed 43 | 4 | 4 | 8 | 4 | 8 | 0.333 |
| Shared unknown token, seed 44 | 1 | 0 | 1 | 0 | 7 | 0.287 |
| Distinct clock, seed 44 | 4 | 2 | 6 | 3 | 7 | 0.357 |

The clock change helped on all three seeds. Every method declined all 12 unsupported controls. The previous large models scored only 2/40 from random initialization and 4/40 from routing weights on these new cases. The original grammar got 0/40. [All fresh scores](second-summary.json) include refusals and false availability decisions.

Direct extraction looks for explicit days and clock times, then uses a single remaining unfamiliar word as the meeting name. It uses the same strict language checks and calendar engine. It covered every ordinary question the neural readers answered. Even looking only at verified decisions, its median was 0.065 ms compared with 0.440 ms for the seed 42 distinct-clock reader. Those decisions cover different subsets of questions.

## What blocked the other answers?

After scoring, we gave the [shared checks](diagnose.py) the correct word roles from the reference records. On the fresh test they admitted the same 14 ordinary cases and eight ordinary controls as direct extraction. Of the 26 blocked questions, 16 contained a word outside the allowed vocabulary. Four hit a wording restriction including “would”, two ended in a period, two used “clear” in a question about availability and two lacked a recognized availability phrase. These are first reasons for refusal. Removing one restriction may reveal another.

This result explains why more training alone cannot fix the current system. It also shows why a small number of clean answers is weak evidence of safety. The next test should pair innocuous paraphrases with consequential changes such as “might” and “do not”, including unfamiliar words in both groups. Keep the existing scores as historical comparisons and test new designs on unseen cases.

## Review and reproducibility

A separate AI reviewer checked all 1,920 saved predictions, manually inspected examples, independently checked the reference times, overlap decisions and supporting instructions, and reviewed the scoring and training setup. The review found the clock confusion and the restriction on accepted wording. We reproduced both. No grading error was found. The reviewer did not independently retrain, retime or verify historical freeze order. The two sets share an author, the paired questions are correlated and the data are synthetic.

Base commit `9e6fdd82a6cd4359dc070bab4934d78cddaa0ccd`. Run date 2026-12-28 UTC. AMD EPYC 9V74 cloud VM, one CPU thread, no GPU. Python 3.12, NumPy 2.3.5 and PyTorch 2.8.0+cpu. The [routing network](../neural/README.md) had 17,244 parameters. Adapted versions had 17,884, or 17,900 for the matched clock comparison. The training procedure used AdamW at 0.003, batches of 128 and five epochs for small runs or ten for large runs. All neural calendar readers used minimum operation and word scores of 0.72 and 0.65. Timings are medians across 40 ordinary items, each measured over 31 warm repetitions including reading, checks, calendar evaluation and evidence construction when accepted.

### Replay from the download

Open `Calendar-comparison.html` offline to compare saved answers. With NumPy installed, run these commands from the extracted archive root. The archive contains weights and raw predictions under `stage2-runs/meetings`. The repository stores the code, test inputs and summaries.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c stage2-runs/meetings/locked.sha256
sha256sum -c stage2-runs/meetings/second-lock.sha256
python memory/meetings/checks.py
python memory/meetings/clock_checks.py
python memory/meetings/diagnose.py stage2-runs/meetings
python memory/meetings/schedule.py stage2-runs/meetings/typed42 \
  'Please book Junco for today at 09:38.' 'Is my calendar open for a 09:09 start today?'
```

### Repeat the training

Use a new directory and the archived routing weights. PyTorch is required for training only. If starting from the repository, create the original weights with `python memory/neural/train_diverse.py stage2-runs/meetings/route` first.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=stage2-runs/repeat-calendar
mkdir -p "$D/route"
cp stage2-runs/meetings/route/model.json stage2-runs/meetings/route/reader.npz "$D/route/"
python memory/meetings/fit.py "$D/route" "$D"
python memory/meetings/fit.py "$D/route" "$D" --large
python memory/meetings/clock_fit.py "$D/route" "$D"
python memory/meetings/score.py memory/meetings/independent.json "$D" "$D/raw"
python memory/meetings/clock_score.py memory/meetings/second.json "$D" "$D/second"
python memory/meetings/explore.py "$D" comparison.html
```
