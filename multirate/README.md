# Designing a language model for a CPU

**Start with a small recurrent model and a table of familiar sequences. Test when the model should trust that table.** On held-out Shakespeare, the smallest network with the table was 5.29 times as fast as the full network alone and predicted the text better. Giving both networks the table put the full network back ahead on prediction quality. The smaller one remained 5.39 times as fast.

This is a CPU architecture pilot trained from scratch, revision 1, on the Stage 2 development branch based on `801685e`. The largest network has about 240,000 parameters. It predicts text one byte at a time. **None of the speed ratios describe Qwen, chatbot performance or a laptop.** The full network below is another small experimental model.

## What we measured

We trained four designs twice. Small and Wide run one network per byte. Full runs a small and a larger network every byte. Periodic runs the larger network only once every eight bytes. Lookup remembers which characters often came next in the training text.

Lower numbers are better in every column. Prediction scores are the mean bits per byte over two training seeds. Times are median microseconds per byte for each seed on Shakespeare, measured on one cloud CPU thread. The other two texts test whether prediction quality carries over.

| Model | Shakespeare | Alice | Python source | µs/byte, seed 17 | µs/byte, seed 41 |
|---|---:|---:|---:|---:|---:|
| Lookup alone | 4.290 | 5.622 | 6.731 | 0.23 | 0.23 |
| Small | 2.881 | 4.387 | 8.306 | 5.57 | 5.65 |
| Small + lookup | 2.646 | 4.032 | 5.689 | 5.91 | 5.98 |
| Wide | 2.775 | 4.565 | 9.275 | 8.98 | 8.97 |
| Wide + lookup | 2.600 | 4.083 | 5.844 | 9.39 | 9.21 |
| Periodic | 2.857 | 4.285 | 8.023 | 9.77 | 9.56 |
| Periodic + lookup | 2.630 | 3.997 | 5.633 | 9.94 | 9.86 |
| Full | 2.774 | 4.239 | 7.650 | 30.05 | 32.31 |
| Full + lookup | 2.600 | 3.972 | 5.652 | 31.35 | 32.42 |

### Three findings

1. **Updating the larger network less often works, with a cost.** Periodic ran 3.18 times as fast as Full in the median paired comparison and won all 44 timing pairs. Prediction loss rose by 0.083 bits per byte. With lookup, the speed ratio was 3.21 and the gap fell to 0.030.
2. **A simpler network is a strong competitor.** Wide used nearly the same matrix arithmetic per byte as Periodic. With lookup, Wide was 1.07 times as fast in the median pair and beat Periodic on Shakespeare in both seeds. Its average Shakespeare score was within 0.001 of Full with lookup, with the winner switching between seeds. Periodic with lookup did better than Wide with lookup on both unfamiliar texts. Two seeds cannot establish equivalence or a universal winner.
3. **Where the weights live matters.** We made the Full model read identical weights from a much larger set of addresses. Its median time rose from about 30–32 to 125–126 µs per byte. Under the same stress Periodic took about 21–22 µs. Its paired speed advantage over Full grew to 5.79 times. All recorded correct-byte probabilities matched the original models bit for bit. The test changes memory access, without giving the model any extra knowledge.

### Does the table remember useful patterns?

A model can benefit from simply becoming less certain. To check that explanation we replaced the table with overall byte frequencies from the same training data. The three rows below use the **same Small network**. The last two give half the probability weight to the extra source. No weights were selected on these test samples.

| Small model variant | Shakespeare | Alice | Python source |
|---|---:|---:|---:|
| Neural predictions alone | 2.881 | 4.387 | 8.306 |
| Half overall byte frequencies | 3.353 | 4.442 | **5.189** |
| Half sequence lookup | **2.646** | **4.032** | 5.689 |

The sequence matches helped on the English samples. On Python, the plain frequency blend did better than the sequence blend in all four architectures and both seeds. A second control tuned the frequency blend on Shakespeare validation alone. It chose zero weight for every model on the 0.05 grid. The fixed-weight comparison above is a diagnostic of the mechanism. It gives no rule for recognizing unfamiliar input in advance.

### Decision

Keep the existing Qwen CPU baseline for answering questions. For architecture research, take Small plus lookup forward as the low-cost baseline. The 3.125 MiB table costs real memory. A fair scaling test should give a competing model the same total storage and compare both at the same measured latency.

Next, train a small gate that uses only past inputs, such as match length, number of examples and disagreement between predictors, to allocate trust between the network, suffix counts and global frequencies. Compare it with the best fixed blend and a strong count-based language model on completely new books and code repositories. Freeze the rules before evaluation. Require a benefit on both types of writing at the same latency and memory budget before adding more machinery. Include a task that needs information from well beyond 64 bytes before making claims about long-term memory.

## Why this design

The earlier [Qwen3 weight trace](https://github.com/aashtonnz/cpu-moe-lab/blob/801685e0942c6f64dd02a824590a63233e4cb7f7/bench/traffic.md) counted 1.555 GB of distinct weights per ordinary output step. Even deleting all eight active experts leaves about 819 MB of shared weights per step. Those are logical sizes. Physical memory traffic depends on reuse and was unavailable on this host.

At 100 tokens per second we have **10 ms per token**. If a small network takes F milliseconds every step and a larger update costs S every k steps, the serial average is F + S/k, including any work to bring the slow state up to date. As an illustration, the [earlier 6.86 tokens/s](https://github.com/aashtonnz/cpu-moe-lab/blob/801685e0942c6f64dd02a824590a63233e4cb7f7/bench/cloud.md) implies roughly 146 ms per token. Even assuming a 2 ms fast path and an entire refresh for 146 ms, we would need at least 19 useful tokens per refresh. Running the large model separately over all 19 positions would destroy that saving. A slow update must be able to digest a group cheaply.

This suggests three CPU design choices for one user at a time.

1. Keep the part that runs on every character small enough to reuse its weights from nearby cache. Carry a fixed amount of state forward.
2. Spend more computation only periodically. Train the model with that schedule so it learns what to retain between updates.
3. Let the processor look up familiar sequences with a few direct memory accesses. CPUs handle branching and irregular reads well at small batch sizes. GPUs can also implement these ideas. This experiment makes no hardware superiority claim.

## What ran

The pilot predicts the next byte given the previous bytes. On this English text, a byte is usually a character. All models produce a full 256-way distribution at every position. They process one position at a time. No future inputs, draft verification or parallel output heads are used.

- **Small** uses a 16-number embedding and a 64-unit gated recurrent network (GRU). Its training graph has 45,712 parameters. The CPU runner removes 9,216 weights connected only to zeros, leaving 36,496 including the padding row.
- **Full** adds a 192-unit GRU that reads the most recent eight embeddings, including the current input, with left padding. It sends 48 numbers to the small GRU every step.
- **Periodic** has exactly the same 240,448 parameters as Full. It updates the large GRU on inputs 0, 8, 16 and so on, holding the 48 numbers fixed in between. Full and Periodic start with identical weights for each seed and train separately.
- **Wide** uses one 105-unit GRU with a 16-number input. Its width was chosen by arithmetic cost after the first experiment. It requires 64,995 matrix multiply-accumulates per byte versus 65,152 for Periodic, within 0.25%. This count includes the output projection and excludes biases, nonlinear operations, lookup and data movement. The designs differ in parameter count and execution time.
- **Lookup** stores what followed the last 2, 4 and 7 bytes in the training text. Three fixed arrays hold 4,096, 32,768 and 65,536 slots of 32 bytes each. A key collision evicts the old entry. Each slot tracks its first six distinct successors with saturating 16-bit counts. Start with add-one byte frequencies, then smooth each exact match toward the previous distribution with weight four. Storage costs 3.125 MiB plus a 1 KiB prior. This extra memory exceeds the neural weights in every model here.
- **Blends** mix distributions with one fixed coefficient per model and seed. We choose it from 0 to 1 in steps of 0.05 by minimum validation loss. The table is frozen. Neither its counts nor its mixture weights adapt to test inputs.

### Data and controls

We used the SHA-256 pinned [Tiny Shakespeare corpus](https://github.com/karpathy/char-rnn/tree/master/data/tinyshakespeare), split in source order into 1,003,854 training, 55,770 validation and 55,770 test bytes. Training used AdamW at 0.003 with gradient norm clipping at 1, 1,500 updates and 32 random 64-input windows per update. That is 3,072,000 next-byte targets per run, including repeats. All four architectures saw the same sampled windows for a given seed. Seeds 17 and 41 change initialization and training windows. Both use the same test passage.

Testing resets recurrent state and suffix history every 64 inputs. We score all 55,769 next bytes, including the last partial segment. Bits per byte is the mean negative base-two logarithm of the probability assigned to the correct byte. A lower score means less surprise. It measures prediction on supplied text. Reasoning, conversational ability, sustained generation and long context remain untested.

The transfer check uses bytes [10000, 65770) from [Alice’s Adventures in Wonderland](https://www.gutenberg.org/files/11/11-0.txt) and [CPython 3.12.0 argparse.py](https://github.com/python/cpython/blob/v3.12.0/Lib/argparse.py). Both inputs are pinned by digest. We chose these extra samples after the initial comparison. They use the PyTorch reference for the trained networks and the C++ table. We did no further training or tuning.

### CPU method

One inference thread, one stream, FP32, AMD EPYC 9V74 Linux cloud VM, no GPU. The runner uses C++17 and the BLAS matrix-vector routine from the CPU PyTorch wheel. Timings include recurrent state, embedding reads, output projection, normalization, any lookup or blending, and a checksum. They exclude training, loading, table construction, tuning, token sampling and file output.

Each seed uses 22 rounds of 2,496 consecutive test inputs. Every mode gets the same passage within a round. The order rotates and reverses so every mode appears twice in every position. Timings use distinct segments across rounds and cover 54,912 inputs per mode per seed. Speed ratios pair the same seed and round. These 44 pairs measure timing variation across two training seeds. They share the same test data. The VM can experience scheduling noise.

The stress test rotates 128 identical copies of the larger GRU matrices and biases, about 90.6 MiB versus a reported 32 MiB last-level cache. Projection and recurrent state stay shared within each predictor. This deliberately changes the addresses used without adding learned capacity. It checks sensitivity to the working set. It cannot isolate DRAM bandwidth or predict the speed of a much larger trained model.

The C++ correct-byte probabilities for all eight fitted models agreed with a separate batched PyTorch evaluation on all 55,769 targets per model. The largest absolute difference was 0.00000507. We checked blends against their components, checked complete timing pairs and recomputed loss from saved probabilities. Seven offline pilot tests cover causality, window boundaries, shared initialization, unused columns, matrix cost and malformed results.

### Research context

The design draws on existing ideas. [Clockwork RNN](https://arxiv.org/abs/1402.3511) uses different update rates. [MEGABYTE](https://arxiv.org/abs/2305.07185) combines local and global byte modeling. [SpaceByte](https://arxiv.org/abs/2404.14408), [Byte Latent Transformer](https://arxiv.org/abs/2412.09871) and [H-Net](https://arxiv.org/abs/2507.07955) motivate data-dependent boundaries. [Engram](https://arxiv.org/abs/2601.07372) explores learned conditional memory. Our table uses simple counts. [Multi-token prediction](https://arxiv.org/abs/2404.19737) is a separate way to train parallel predictions. Those heads would need their own quality and inference test. This is a small comparative experiment, with no claim of a new research result at language-model scale.

## Reproduce

Tested on x86-64 Linux with Python 3.12, g++ 14.2, NumPy 2.3.5 and PyTorch 2.8.0+cpu. The runner needs a CPU PyTorch library exporting `sgemv_`. Other builds may require a separate BLAS link. Run from the repository root or the extracted archive in a clean environment.

```sh
python -m pip install numpy==2.3.5
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python multirate/checks.py
out=stage2-runs/new-pilot
bash multirate/train.sh "$out"
python multirate/evaluate.py "$out"
python multirate/transfer.py "$out"
python multirate/ablation.py "$out"
python multirate/report.py "$out"
```

Use a new output folder for each run. Training launches four single-threaded jobs at a time. Evaluation runs alone. The first six checkpoints in this pilot were trained before adding Wide, using the same training loop with three concurrent jobs. The two Wide checkpoints were then trained separately. The reported comparison reran all predictors together. The archive includes the original training source for the first six and the final source. The file labels stride0, stride1 and stride8 mean Small, Full and Periodic respectively.

To verify saved results offline from the extracted archive, run `python multirate/report.py results` and `python multirate/ablation.py results --offline` with the dependencies above. To repeat inference without training, copy the eight `.pt` files into a fresh output directory, skip the training command and run evaluation, transfer, ablation and reporting there. Evaluation downloads the text inputs and checks their hashes. The archive omits source texts, executables and temporary binary exports.
