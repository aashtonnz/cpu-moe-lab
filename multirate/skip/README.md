# When can the CPU skip the neural network?

**Skipping half the network calls cut CPU time by 46% on books and 43% on Python code. The learned schedule missed our prediction target in both groups.** On books, spending the same budget at the beginning gave better predictions on every file and seed. On code, the learned rule had a small advantage on average.

Keep the simple early schedule as a comparison for future work. The current models still produce garbled text when they have to continue a passage on their own. Even the version using the network everywhere has this problem. The next decision should be about language ability before more speed work.

## What we tested

Every 64 bytes, the CPU chooses whether to run a small neural network alongside a fast table of remembered character patterns. A byte is usually a character in these samples. The choice is made before reading the new block. The table keeps learning from the current document either way. When the network is off, there are no deferred calls to catch up on later.

The main rule could use the network for exactly 128 of 256 blocks per file. The [protocol](protocol.md) set three requirements for **each** group of files.

| Requirement | Books | Python |
|---|---:|---:|
| Save at least 25% of CPU time versus using the network throughout | 46.1% saved | 42.6% saved |
| Keep at least 70% of the prediction benefit from adding the network | 62.2% kept | 68.2% kept |
| Beat both the alternating and early schedules on average | Beat alternating only | Beat both |

**What “benefit” means.** On books, memory alone cost 2.963 bits per byte in prediction loss. The full blend lowered this to 2.681, a gain of 0.282. The half-budget selector lowered it to 2.788, a gain of 0.175. Dividing those gains gives 62.2% using unrounded inputs. This measures how much of the network's improvement survived skipping. It is separate from answer accuracy.

## Supplied text

Lower is better for both prediction loss and elapsed time. Scores are average bits per byte and times are median microseconds per byte on one cloud CPU thread. The percentages above use median time ratios paired within each file, seed and round.

| Schedule | Books, loss | Books, µs/byte | Code, loss | Code, µs/byte |
|---|---:|---:|---:|---:|
| Full blend throughout | 2.6812 | 8.54 | 1.8308 | 9.02 |
| Memory throughout | 2.9634 | 1.12 | 1.9377 | 1.36 |
| Alternate blocks | 2.8179 | 4.85 | 1.8823 | 5.59 |
| First half only | 2.7672 | 4.68 | 1.8661 | 5.21 |
| Learned half budget | 2.7879 | 4.63 | 1.8647 | 5.24 |
| Learned threshold, no quota | 2.7241 | 6.65 | 1.8882 | 3.02 |

A separate repeat reproduced all 96 probability files, 96 decision logs and 384 generated continuations byte for byte. Timing varied. The learned half schedule saved 40.2% on books and 43.1% on code on the repeat. Both sets of timings are in the archive. All tables above use the original run.

The neural network was most useful while memory was filling up. Compared with memory alone, the full blend reduced book loss by 0.392 bits per byte in the first half and 0.172 in the second. On code the corresponding reductions were 0.143 and 0.071. This explains why spending early was a strong baseline. That schedule assumes a known length.

| File | First half | Learned half | Better prediction |
|---|---:|---:|---|
| Moby-Dick | 2.8934 | 2.9214 | First half |
| Jane Eyre | 2.8368 | 2.8529 | First half |
| Treasure Island | 2.6903 | 2.7104 | First half |
| Emma | 2.6484 | 2.6669 | First half |
| Django | 1.7864 | 1.7786 | Learned half |
| Click | 1.8852 | 1.8984 | First half |
| pandas | 1.9076 | 1.8980 | Learned half |
| Rich | 1.8854 | 1.8839 | Learned half |

On code the difference between the two half schedules was only 0.0014 bits per byte on average. Each group has four files, with two versions of the network reading the same files. These results cannot establish a reliable advantage across software projects.

A separate rule used no fixed budget. It called the network on 72.6% of book blocks and 20.9% of code blocks. It kept 84.8% of the prediction gain on books but only 46.3% on code. The chosen threshold gives no guarantee about cost or prediction loss on a new document.

## Text the models wrote themselves

For each sample we supplied a 4,097-byte prefix, then generated 512 bytes at temperature one. Every new byte went back into the model as input. We used four shared sampling seeds with each of the two network seeds, yielding 384 continuations across all six schedules. Each continuation started a new eight-block budget and kept the document memory and previous error estimates. The prefix was processed as its own 64-block decision horizon.

The generated text imitated spacing and word fragments but broke down even with the full network. Here are the starts of two book samples following the same Moby-Dick prefix and random draws, using seed 17 and sampling trial zero.

> Full blend — nity, baty isterming of fathe a fughh ofoyaur with

> Learned half — other haswarny wither: that ge, gucke, asurt?

The learned half schedule used 4.81 µs per generated byte on books and 5.50 on code, versus 8.30 and 8.92 for the full blend. These are exploratory medians including sampling and excluding prefix processing. Generation used four rotations of a six-mode order, so timing order was only partially balanced. The threshold rule used the network for every generated book block and reproduced the full blend's book samples exactly. Its behavior on supplied book text would have understated that cost.

| Diagnostic | Books, original / full / learned half | Code, original / full / learned half |
|---|---|---|
| Repeated four-byte windows | 10.7% / 9.1% / 8.6% | 49.7% / 31.5% / 38.6% |
| Space bytes | 15.4% / 16.4% / 16.8% | 34.7% / 35.7% / 43.3% |
| Unexpected control bytes | 0% / 0% / 0.031% | 0% / 0% / 0.006% |

We counted duplicate overlapping four-byte windows after the first occurrence. Controls include ASCII below 32 except tab and line breaks, plus byte 127. Neither measure checks meaning or valid Python. Repetitions include normal indentation. Raw output sometimes contains invalid UTF-8. Byte boundaries also split a character at the end of the original Emma reference, so decoding errors are not a clean quality measure. No generated code was executed.

## Method and checks

- **Models and data.** The two frozen Small GRUs and memory blends are from [revision 89aa338](https://github.com/aashtonnz/cpu-moe-lab/tree/89aa33878aa4523d8c1f34f644923071ba65930a/multirate/gate). We used the previous six test files as training material for the new selector. All eight files in [sources.json](sources.json) are new to this selector. Each provided 16,384 targets starting one third of the way through the file. The earlier model saw Shakespeare for network training and Alice and argparse for blend calibration.
- **Selection.** For each seed we fitted ridge regression on 1,530 adjacent pairs of blocks, with standardized features, penalty 50 and a free intercept. Inputs are completed-block counts, match diversity, recent memory losses, byte categories and history length. The first output predicts the next block's difference in loss between memory and full blend. The threshold is the median fitted gain. The budgeted rule increases the threshold when ahead of budget and decreases it when behind. It forces the remaining choices if necessary to hit exactly half. Both learned schedules start with the network.
- **Resumption.** The original neural hidden state resets every 64 inputs. A separate running estimate of neural prediction error crosses boundaries. After a skip we estimate it using the second regression output trained on the last error state of completed blocks. This is a lagged estimate. Across 646 budgeted restarts it differed from the continuously running network’s error average by 0.487 natural log units on average in absolute value. It never reads the answer to the upcoming prediction. The predicted gain is based on continuous reference runs, so a resumed block can have a different gain.
- **Timing.** AMD EPYC 9V74 cloud VM, one inference thread, no GPU, FP32 neural inference, Python 3.12, PyTorch 2.8.0+cpu, NumPy 2.3.5, g++ 14.2. We timed full 256-way distributions, table updates, selection, resumption and checksum. Allocation, fitting and file operations were excluded. The half schedules all collected block statistics, including the early schedule which could avoid some of that work during replay. Six balanced orders per seed and file gave 576 timed passes. Results describe this host and task only.
- **Verification.** We separately ran the original continuous model, reconstructed all 24,576 choices and checked 1,572,864 correct-byte probabilities. The largest absolute difference was below 0.00000045. Independent review checked training inputs, raw streams, decision logic, sampled predictions and continuations. It confirmed the missed target and identified the timing and text-boundary caveats above.

## Reproduce

Use the same Linux CPU environment as the previous experiment. The downloadable archive contains the original Small checkpoints, both blending rules, calibration arrays, selector parameters, per-byte probabilities, routes, raw generated bytes and timings. From the extracted archive root, use these commands for offline checks.

```sh
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python multirate/skip/checks.py
python multirate/skip/report.py results
```

To rerun inference and the separate probability check from the archive, use a fresh output folder. This downloads the eight hash-checked source texts.

```sh
out=stage2-runs/new-skip
python multirate/skip/replay.py results checkpoints "$out"
python multirate/skip/verify.py "$out"
python multirate/skip/report.py "$out" --reference
```

To reconstruct training rows from scratch, first complete the [memory experiment](../gate/README.md) with its original samples. Use `python multirate/skip/run.py "$out" stage2-runs/gate checkpoints` in place of replay.py, with the previous run and checkpoint paths adjusted as necessary. The archive excludes the downloaded texts and executables.
