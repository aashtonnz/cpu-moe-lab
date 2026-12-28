# Can a fast laptop assistant still reason well?

**A small model has cleared 100 tokens per second on one premium laptop CPU. Our open question is how much ability survives at that speed on an ordinary laptop.** Test existing CPU-oriented models against the [same quality and speed criteria](benchmark/README.md) before training anything else.

This review separates measurements by the lab, measurements by other teams and proposed experiments. A subsequent [remote screen](screen/README.md) tested 60 of the 372 cases across seven configurations. None has completed the full benchmark. The target is one useful, offline assistant for one person. Batching many users together would answer a different question.

The [second review](review/README.md) revisits the decision after the language, memory and rule experiments. It includes a 96-request comparison and separate 1K and 4K generation probes.

## What changes the decision

Liquid AI's [LFM2 report, Table 3](https://arxiv.org/pdf/2511.23404v1#page=8) measured 100 generated tokens after two input lengths on a Ryzen AI 9 HX 370 laptop CPU. All used llama.cpp, four-bit Q4_0 weights and batch one. The last columns come from **separate evaluations** in [Tables 6 and 7](https://arxiv.org/pdf/2511.23404v1#page=15). The report does not establish those scores on the timed files. These are publisher results in each model's own tokens.

| Model | 1K input, tokens/s | 4K input, tokens/s | GSM8K math % | IFEval % | MMLU-Pro % |
|---|---:|---:|---:|---:|---:|
| Qwen3-0.6B | 116.0 | 53.4 | 36.47 | 64.24 | 27.02 |
| LFM2-700M | 134.6 | **118.4** | 46.40 | 72.23 | 18.65 |
| LFM2-1.2B | 99.7 | 89.0 | 58.30 | 74.89 | 19.71 |
| LFM2-2.6B | 50.3 | 46.8 | 82.41 | 79.56 | 25.96 |
| LFM2-8B-A1B | 74.9 | 69.1 | 84.38 | 77.58 | 37.42 |

Three observations matter.

1. **Start with a CPU-specific baseline.** LFM2-700M uses ten short gated convolution blocks and six grouped-query attention blocks. The local blocks process nearby words cheaply. Attention can connect distant parts of a prompt. The authors included actual hardware performance in architecture selection. Its speed fell 12% between these prompt lengths, against 54% for Qwen3-0.6B. This comparison cannot isolate the contribution of any single design feature.
2. **Check what the small model loses.** LFM2-700M trails Qwen3-0.6B on MMLU-Pro despite stronger reported math and instruction scores. The LFM2-8B-A1B model uses about 1.5B of 8.3B parameters per step. Its 4K speed would need a factor of 1.45 on that exact test to reach 100. It is worth testing from the quality end too.
3. **Buying speed with a bigger machine can obscure the problem.** The newer [LFM2.5-1.2B-Instruct card](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct/blob/b9d816ab510f9a28dca37cb182e9da8b0226e13c/README.md) shows 239 tokens/s at 4K on a Ryzen AI Max+ 395 CPU with four-bit weights. That is a different, high-end processor. Test both available Q4_0 variants independently. The claimed rate cannot be assigned to either file without reproduction.

The 700M model was trained on 11 trillion tokens. This matters for interpreting our small pilots. A failed toy generator says little about the ceiling of a trained architecture. Existing checkpoints let us investigate that ceiling before making a major training investment.

## Start from the cost of one answer

At 100 output tokens per second the average budget is **10 milliseconds per token**. For an answer with N visible tokens, the user waits for the prompt, any planning, every output step, all checks and any final delay. A fast writer attached to a slow reasoner can still feel slow. Measure both.

If a step needs B bytes from main memory and the sustained available bandwidth is W bytes/s, transferring them alone takes at least B/W seconds. Compute and memory access can overlap. For a memory-limited design the following are optimistic budgets in decimal units, assuming all available bandwidth goes to generation.

| Assumed available bandwidth | Maximum traffic at 100 tokens/s |
|---:|---:|
| 25 GB/s | 250 MB/token |
| 50 GB/s | 500 MB/token |
| 80 GB/s | 800 MB/token |

Our [weight trace](../bench/traffic.md) counted 1.555 GB of distinct weights per ordinary Qwen3-30B-A3B-Instruct-2507 IQ3_XS step. The eight chosen experts out of 128 accounted for 736.1 MB. The model also used 819.2 MB of shared weights. **If each byte had to come from RAM once per step**, those weights would need about 155.5 GB/s at the goal. Even the shared portion alone would need 81.9 GB/s. That explains why changing only the number of experts looks unpromising. Caches, reuse across predictions, attention history and other transfers change actual traffic. We lack physical memory counters. These calculations set conditions for this design and give no universal limit on intelligence.

In our [64-token cloud run](../bench/cloud.md), a four-thread AMD EPYC VM achieved a median 6.86 native tokens/s on three prompts. The numerical gap to 100 is 14.6× on that setup. Its sequential read probe measured 24.20 GB/s. Neither figure predicts consumer laptop performance. [Changing the worker pool](../bench/workers.md) barely moved the median. [Using four experts](../bench/experts.md) sped up replays but changed predictions. Neither experiment established useful answer quality.

**What if expensive reasoning happens occasionally?** As an illustrative budget, a writer taking 2 ms per token leaves 8 ms for everything else. A separate 146 ms operation then needs to benefit at least 19 visible tokens on average, before any extra costs. A correction that invalidates earlier words can consume the saving. The relevant quantity is useful output per costly decision, including rejected work.

## Which ideas deserve an experiment?

### 1 · Separate stored facts from the ability to use them

[RETRO](https://arxiv.org/abs/2112.04426v3) used a two-trillion-token index and reported competitive Pile language prediction with 25× fewer parameters than its comparator. Its large external store still carries a cost. [Engram, Tables 1 and 4](https://arxiv.org/abs/2601.07372v2) learned fast lookups for recurring sequences. At matched total and active sizes the 27B comparison improved MMLU from 57.4 to 60.4 and GSM8K from 58.4 to 60.6. The separate 2.8% throughput cost for host memory used an H800 GPU and 512 sequences. That result cannot establish single-user CPU latency.

A CPU can follow an index and branch on a few records without multiplying through a large network each time. Our [reader](../reader/README.md) found 28 of 96 exact answers in a median 5 ms. Qwen3-0.6B found 30 with two retrieved sentences and 26 with the full passage. The two fast readers shared only 16 successes. The best possible selection between their recorded answers was 42. The confidence rule failed to identify those opportunities. In one diagnostic the language model copied a decoy on all eight missing facts.

**Proposed first design if failures center on evidence.** Keep a source-linked record of entity, relation, value, time and negation. Retrieve possible evidence, verify the precise relation and return UNKNOWN when it is unsupported. Keep quoted instructions inert. Test distractors, revoked facts, changed names and the same question with the key sentence removed. Compare against full text, simple two-sentence retrieval and hand-selected evidence. Charge index creation to the request. If perfect retrieval still leaves the model unable to answer, stop tuning the index. If the benefit vanishes on new entities or harms supported answers, drop the record layer.

### 2 · Carry understanding through a conversation

[RecurrentGemma, Table 1](https://arxiv.org/abs/2404.07839v2) combines a fixed recurrent state with a sliding attention window of 2,048 tokens. [Mamba](https://arxiv.org/abs/2312.00752v2) makes the state update depend on the input. Both are ways to limit the growing cost of history. They still use learned weights each step. A compact state can lose an old name or preserve an outdated instruction.

**Proposed test if revisions fail.** Compare replaying the whole conversation, a rolling summary and an append-only event log with a bounded working state. Record who said what, when it applied and what it replaced. Scope state to the current session, support deletion and rebuild from valid events. Change one fact early, in the middle or late, then ask for the current answer and the history. Include conflicting sources and unrelated users. Measure stale answers, memory growth and cumulative wait across turns. Any cross-user recall disqualifies the system. Drop it if it cannot reduce waiting without increasing stale answers. The six short memory pairs only screen for basic mistakes.

### 3 · Let a small planner reason before fluent writing

[Coconut, Table 1](https://arxiv.org/abs/2412.06769v4) replaced some written reasoning with internal vectors. On GSM8K it scored 34.1% with 8.2 reported steps/tokens against 42.9% with 25.0 for written reasoning and 16.5% with direct answers. On synthetic ProsQA it reached 97.0%, but a pause control reached 96.6%. [Recurrent depth, Table 1](https://arxiv.org/abs/2502.05171v2) improved a 3.5B model's MMLU score from 23.39 at four repeats to 31.38 at 32. Reusing parameters saves storage while each repeat consumes time.

**Proposed test if reasoning fails despite correct evidence.** Give a small writer either no plan, a short explicit plan, a fixed pause or a bounded internal state updated only at decision points. Match elapsed budgets and training information. Include tasks where one changed condition reverses the conclusion. Record time before the first word, total time, correctness and repairs. A hand-supplied correct plan is an upper-bound diagnostic. If the writer cannot use it, stop. If the compact state cannot beat the explicit plan or the pause at equal cost, drop it. This is the highest training-risk option.

### Other ways to reduce work

- [BitNet b1.58 2B4T](https://arxiv.org/abs/2504.12285v2) trains ternary weights. Table 1 and the CPU setup report 29 ms/token, about 34.5 tokens/s, over 128 tokens on an i7-13800H with eight threads. The 0.4 GB figure excludes embeddings. Low weight precision alone offers no guarantee of the target.
- [Byte Latent Transformer](https://arxiv.org/abs/2412.09871v1) groups predictable bytes into larger units and reports up to 50% fewer floating-point operations. Local encoding and decoding still cost time. Our [skip pilot](../multirate/skip/README.md) saved 46% of CPU time on books and 43% on code while missing its prediction target. These were different architectures and tasks. Neither result demonstrates a usable fast assistant.
- [Speculative decoding](https://arxiv.org/abs/2211.17192v2) produced a 2–3× speedup for T5-XXL in the authors' setup. Our cloud run lost all nine comparisons with identical output. The other nine diverged. Revisit only if a timed verification pass can produce enough accepted output to pay for both models.

## Candidate register

These are proposed inputs for a later comparison. The Git revisions pin available files. They do not attest to the specific builds used by paper authors. Verify file digests and upstream license terms before evaluation or redistribution.

| Role | Repository at revision | GGUF filename |
|---|---|---|
| Quality reference | [bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF](https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/tree/6c6e8692f43e4ca663f7ece8229a1361090d3a4c) | Qwen_Qwen3-30B-A3B-Instruct-2507-IQ3_XS.gguf |
| Existing small control | [Qwen/Qwen3-0.6B-GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) | Qwen3-0.6B-Q8_0.gguf |
| Speed candidate | [LiquidAI/LFM2-700M-GGUF](https://huggingface.co/LiquidAI/LFM2-700M-GGUF/tree/fd39e80d7a5ac61494ffff577e61bbbfddbd0d02) | LFM2-700M-Q4_0.gguf |
| Intermediate size | [LiquidAI/LFM2-1.2B-GGUF](https://huggingface.co/LiquidAI/LFM2-1.2B-GGUF/tree/5399e76c648f4eb8c053feb1ab747277dea5bf8b) | LFM2-1.2B-Q4_0.gguf |
| Newer training | [LiquidAI/LFM2.5-1.2B-Instruct-GGUF](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct-GGUF/tree/8ed288026e23958ad9dfa92d53ed773a8eee7125) | LFM2.5-1.2B-Instruct-Q4_0.gguf and LFM2.5-1.2B-Instruct-QAD-Q4_0.gguf separately |
| Larger sparse candidate | [LiquidAI/LFM2-8B-A1B-GGUF](https://huggingface.co/LiquidAI/LFM2-8B-A1B-GGUF/tree/145e98524a2ed11d35a45e0080febcee063749b6) | LFM2-8B-A1B-Q4_0.gguf |

The existing Qwen small control uses eight-bit weights. It preserves continuity with our earlier pilot. Add a matching Q4_0 conversion from the [pinned original](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca) with a logged converter build before attributing a speed gap to architecture. Differences in training still confound that claim.

## Decision order

1. Run the quality reference and small controls remotely first. Start with the 700M and both newer 1.2B files. Include the sparse model to see what quality costs. Publish failures as well as successes. Use [the protocol](benchmark/README.md) unchanged.
2. If one entry clears the quality criteria, verify that exact entry on representative laptop hardware. If it also sustains the target, prioritize independent replication on unseen tasks and a second machine.
3. If the fastest models fail, classify their mistakes using separate development examples. Select the simplest intervention above that addresses the largest measured loss. If every fast writer fails even with correct evidence and plans, reconsider the writer or the target before investing in a custom architecture.

The review is selective. The public benchmark measures English tasks, with limited coverage of writing, coding and long-term memory. The next result worth celebrating is a reproducible speed and quality measurement on the same system.
