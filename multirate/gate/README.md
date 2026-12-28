# Can a CPU language model learn when to trust memory?

**Yes, in a small next-byte prediction test.** The model that adjusted its choices at each step made better predictions than a fixed blend in all 12 file and seed comparisons. On three books its prediction loss fell 5.44% for 5.58% more CPU time. On three Python files loss fell 5.36% for 5.99% more time.

**The most useful lead was the cheaper alternative.** A tiny learned rule using only counts of patterns already seen in the document ran 6.52 times as fast on the books and 6.23 times as fast on code as the full adaptive blend. Its loss was 7.46% higher on the books and 4.72% higher on code. The neural network still helped, especially on prose. These figures compare small experimental predictors on one cloud CPU thread.

### Decision

Test a model that reads its local memory first and calls the neural network only on difficult passages. The current full blend pays for the neural network at every byte, even when it gives that network very little influence. A useful next test would decide **before** paying that cost. Start with complete 64-byte blocks, since the network already resets at those boundaries. Include the cost of deciding, updating state and recovering from bad choices.

Keep both the cheaper memory-only rule and the full blend as baselines. Test on new documents with unfamiliar terminology and measure how quickly errors accumulate when the model reads its own output. Predicting the next character of supplied text cannot establish reasoning ability, useful free-running generation, an advantage over GPUs or Qwen throughput.

## Results

The score is bits per byte. Lower means the predictor gave more probability to the correct next byte. Percentages describe prediction loss. We did not score answers to questions. Times are median microseconds per byte. Speed ratios and overheads above use matched pairs within a file, seed and round.

| Predictor | Books, bits/byte | Code, bits/byte | Books, µs/byte | Code, µs/byte |
|---|---:|---:|---:|---:|
| Small recurrent network | 4.427 | 7.623 | 6.77 | 6.39 |
| Earlier network + Shakespeare lookup | 3.712 | 5.541 | 7.02 | 6.62 |
| Longest available context with smoothing | 3.287 | 2.722 | 1.08 | 1.04 |
| Fixed blend, neural network and local counts | 2.632 | 2.091 | 7.62 | 7.09 |
| Adaptive blend, neural network and local counts | **2.489** | **1.979** | 8.01 | 7.50 |
| Adaptive blend, local counts alone | 2.675 | 2.072 | 1.22 | 1.22 |

The fixed blend gave the network 12.6% of the probability weight on average. The learned rule assigned 35.3% on books and 14.5% on code. These are mixture weights. The learned rule still ran the network on every input.

| File | Fixed blend | Adaptive blend | Adaptive counts alone |
|---|---:|---:|---:|
| Pride and Prejudice | 2.499 | 2.357 | 2.544 |
| Sherlock Holmes | 2.659 | 2.519 | 2.689 |
| Frankenstein | 2.739 | 2.591 | 2.791 |
| Requests | 2.021 | 1.893 | 1.999 |
| Flask | 2.130 | 2.022 | 2.117 |
| NumPy | 2.123 | 2.022 | 2.101 |

The book slices include front matter. In particular, the opening line of the novel in Pride and Prejudice occurs about 24,763 bytes into its sample. We kept the original offsets. These six short samples and two network initializations give limited evidence about other data. The two seeds share documents, and the plain counts and counts-only rule give identical predictions across seeds.

### How far back does memory help?

When we erased local memory and the record of recent errors every 64 inputs, the full adaptive blend's loss went from 2.489 to 3.671 on books and from 1.979 to 4.349 on code. The neural network always resets at 64. This checks the benefit of carrying information beyond that boundary, including adaptation to the document.

A second check isolated literal recall. In the initial test the model saw a single key and one letter, 256 unrelated bytes, then the same key. All three predictors with persistent memory got all 256 right. Independent review found a shortcut. The model could remember the only letter that had followed an equals sign.

We added a harder test after review. Each of 64 prefixes contains four keys such as `LOUFYU=`, `SOUFYU=`, `AOUFYU=` and `MOUFYU=`, each followed by a different letter. The keys differ only in the first of seven bytes. We queried all four separately with identical earlier text and a gap of 256 to 280 intervening bytes. Always picking the same answer for a group can get at most one in four right. The predictor chooses among all 256 possible bytes.

| Competing keys, correct out of 256 | Seed 17 | Seed 41 | With memory reset every 64, seeds 17 / 41 |
|---|---:|---:|---:|
| Longest smoothed context | 253 | 253 | 9 / 9 |
| Adaptive counts alone | 253 | 253 | 9 / 9 |
| Adaptive blend with network | 246 | 224 | 0 / 2 |
| Network alone | 0 | 2 | 0 / 2 |

All three misses by the counts-only rule coincided with a later sequence overwriting the key's slot. We replayed the seven-byte bank's insertions to check this. The neural blend also lost some correct predictions. This artificial task tests copying an exact association. It cannot show that the model understands the symbols.

## Experiment design

We used the Small models trained on Tiny Shakespeare in [the first CPU pilot](https://github.com/aashtonnz/cpu-moe-lab/tree/a4da7921c52d92244b48440adc96ac4bbfd4019f/multirate). We froze those networks and fitted the new rules on 32,768 targets from each of Alice’s Adventures in Wonderland and CPython's argparse.py. We then used six separate files, each with 32,768 targets. The rules, [protocol](protocol.md) and [source hashes and offsets](sources.json) were fixed before scoring test streams. No test file contributed to fitting the model parameters. The memory changes as it reads each document.

1. **Remember the current document.** Start empty for each file. When a new byte arrives, record it as a successor of the earlier context. Then use the updated history to predict the next byte. At no point does the predictor see the answer in advance. We supply the actual next byte after each prediction.
2. **Count repeated patterns.** Start with local byte frequencies with half a count per possible byte. Keep a dense one-byte successor table and five banks for context lengths 2, 3, 4, 6 and 7. Each bank verifies the complete key and stores up to six distinct successors per slot. A collision replaces the old key. At each order, mix successor counts with the previous order using one unit of smoothing per distinct successor. Fall back to the shorter prediction on a miss.
3. **Choose weights.** The fixed rule learns eight constant weights, one per count prediction plus the neural network. The adaptive version uses a linear layer followed by softmax. Inputs include match support, diversity, recent prediction losses, neural confidence and agreement with counts. An exponential average of errors puts 1/32 weight on the latest completed prediction. The counts-only version refits the same idea with seven outputs and excludes every neural input. It needs no neural network at inference. The fitter uses L-BFGS for up to 80 iterations with a squared-weight penalty of 0.0001. A fitted fixed rule is a baseline, with no guarantee of global optimality.
4. **Measure the complete prediction.** One stream and one inference thread on an AMD EPYC 9V74 Linux VM, FP32, no GPU. We time full 256-way output distributions, memory updates and a checksum. Setup, allocation of empty tables, training, logging and file reads are outside timing. Six balanced orders per file and seed produce 432 timings. Each mode occupies every position once per file and seed. Timing repeats reuse the same text. They measure runtime variability.

The main comparison used the same predictors, memory capacity and data. The adaptive blend cleared the planned requirement of lower mean loss within each domain and at most 10% median paired time overhead. That tolerance is an engineering choice. The five banks use 90,112 slots of 32 bytes or 2.75 MiB. Dense pairs add 128 KiB and global frequencies 1 KiB. With the active 36,496 neural parameters and a padded gate of 200 floats, the primary predictor has about 3.02 MiB of persistent tables and weights, below the 4 MiB design budget. This is an inventory of active data. The shared benchmark process also loads an unused pilot table, padding, runtime libraries and temporary storage. We did not measure process memory, physical memory traffic or laptop speed.

## Checks and reproduction

The independent review checked the raw samples, rebuilt 54 predictions including high and low probabilities, and verified all 432 timing rows. It identified the delimiter shortcut and the book front matter. A second reviewer reproduced the competing-key inputs and all 256 longest-context predictions. Omitting the seven-byte bank in that independent reconstruction reduced the score to 64/256. After review, the offline report also checks every byte of both generated probes. A test changes a filler byte to verify that check.

The C++ network agreed with a separate batched PyTorch reference on 524,288 correct-byte probabilities, including calibration, with maximum absolute difference below 0.00000471. We verified the original frozen lookup blend, replayed the adaptive decisions from stored features and checked that the carried and reset results agree before the first reset. The only change to the measured C++ source after fitting was a build guard so the synthetic probe could reuse it. Recompiling produced a byte-identical benchmark executable. The archive keeps the original source as online.frozen.cpp.

Use Linux x86-64, Python 3.12, g++ 14.2 and the pilot environment with NumPy 2.3.5 and PyTorch 2.8.0+cpu. The CPU wheel must export the BLAS routine sgemv_. From the extracted archive root, with dependencies installed, verify saved results offline.

```sh
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python multirate/gate/checks.py
python multirate/gate/report.py results
```

To refit and time the system, use a fresh folder. The archive includes the two original Small checkpoints in checkpoints/. From the repository alone, use the [pilot training instructions](../README.md) and point the checkpoints argument to that output folder. Network access is needed for the digest-checked public texts. The archive omits external source texts and executables.

```sh
out=stage2-runs/new-memory-test
python multirate/gate/run.py "$out" checkpoints
python multirate/gate/recall.py "$out"
python multirate/gate/verify.py "$out" checkpoints
python multirate/gate/report.py "$out"
```

The archive contains fitted weights, raw timings, per-byte correct-target probabilities, features, synthetic inputs and guesses, the run metadata and the summary. The source list gives exact revisions where available and checksums for all eight texts. A changed public text will fail the digest check. Timing is specific to the machine and load.
