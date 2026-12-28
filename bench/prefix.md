# Reusing instructions on the cloud CPU

**The model started answering follow-up questions sooner when it could keep the shared instructions in memory.** All nine short outputs matched when we compared the same two-part prompt with and without reuse.

| Measured time | Read both parts every time | Reuse instructions | Faster pairs |
|---|---:|---:|---:|
| Start of a follow-up answer | 7.77 s | 2.49 s | 6/6 |
| Three questions including the first | 32.75 s | 22.48 s | 3/3 |

Each column shows the median. Comparing each session with its own reference, the median reduction in total time was 31.8%. The gain comes from skipping repeated reading. It does not establish a higher rate of writing new text or predict laptop speeds.

**Keep this experimental.** The original method reads the entire prompt in one batch. Only three of nine outputs matched that method. Splitting the prompt alone changed the reasoning answer at token 20 and the prose answer at token 10 in every round, even without reuse. No entire session qualified for a speed comparison with the original method. Different output does not establish which answer was better. This short timing test did not grade complete answers.

## What the test measured

The [benchmark source](https://github.com/aashtonnz/cpu-moe-lab/tree/aba53097826ee43ddd6758d9608c82782aa622c2) uses Qwen3-30B-A3B-Instruct-2507 IQ3_XS at [revision 6c6e869](https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/tree/6c6e8692f43e4ca663f7ece8229a1361090d3a4c) with llama.cpp b8180. The Linux cloud VM reported an AMD EPYC 9V74, a four-CPU quota and 16 GiB of memory. The run used four CPU threads with no GPU or draft model.

The same 46 tokens of instructions preceded questions on code, reasoning and prose. Each question had 24 output tokens. There were three rounds, rotating both the order of the methods and which question went first. Each method ran one three-question session per round.

- **Whole** read the entire prompt at once for each question.
- **Split** read the instructions and the question separately every time.
- **Reuse** started like Split, then kept only the instructions in memory for the next two questions. The benchmark checked that the instructions matched token for token before reuse.

The timer includes clearing or trimming the context, prompt computation, greedy selection and generation. Loading, tokenisation, initial warm-up and file operations are excluded. End tokens were masked to keep workloads equal. No generated code ran. Each pair used the same question and round. The session comparison includes the first request and requires all three outputs to match.

## Where generation spends CPU time

In a separate exploratory check, two routines for multiplying compressed weights accounted for 1,915 of 2,861 samples (67%) during 40 ordinary decoding steps on the train question. The profiler sampled the CPU instruction pointer with a 1 ms process timer. Signals may combine, and the count is an approximate sample share. Time spent waiting for memory within those routines remains unknown.

A short thread placement test gave inconsistent results. We kept four threads with automatic placement. Improving generation speed remains a separate task, pending the independent review of the evidence.

[Reproduction instructions](README.md#separate-test-for-repeated-instructions)
