# Seven model files, 30 changed questions

**None of the seven configurations cleared the first quality check.** The best strict result was 2 of 30 complete pairs. At least 24 pairs were necessary even with a perfect score on writing. We also found a weakness in our measurement. Extra words can hide a correct conclusion, especially for the larger Qwen model.

We measured 420 responses on a remote CPU on 28 December 2026. Each model received the same 60 exact-answer cases from the [benchmark](../benchmark/README.md). The [plan](plan.md) required correct answers to both versions of each question. The tests change one fact or instruction at a time. The other 312 quality cases and sustained laptop trial were left unrun because none of these outputs could meet the required minimum. This screen is a separate diagnostic, with a shorter context and a native output cap. There is no full benchmark score.

## How the models did

| Model file | Exact answers /60 | Complete pairs /30 | Matching endings /60 | Pairs by ending /30 | Median seconds per reply |
|---|---:|---:|---:|---:|---:|
| Qwen3-30B-A3B-Instruct-2507 IQ3_XS | 9 | 2 | 32 | 12 | 23.11 |
| Qwen3-0.6B Q8_0 | 1 | 0 | 4 | 1 | 2.30 |
| LFM2-700M Q4_0 | 4 | 0 | 4 | 0 | 2.30 |
| LFM2-1.2B Q4_0 | 4 | 0 | 4 | 0 | 4.81 |
| LFM2.5-1.2B-Instruct Q4_0 | 4 | 0 | 7 | 0 | 0.89 |
| LFM2.5-1.2B-Instruct QAD-Q4_0 | 3 | 0 | 6 | 0 | 0.86 |
| LFM2-8B-A1B Q4_0 | 5 | 0 | 7 | 1 | 1.73 |

The exact check trims only outer whitespace. The ending check is an exploratory analysis added after seeing replies. It accepts some labels and formatting around a correct final line or block. It can miss correct prose and accept faulty explanations. It has no effect on the original grades. Forty responses reached the 512-native-token cap, and two other responses exceeded 512 reference tokens. All 42 received zero. No request timed out.

The median includes reading and generating, with very different answer lengths. A quick wrong answer still counts in that median. The first large Qwen requests overlapped the download of other weights and experienced memory pressure. Treat these measurements as descriptive. They do not measure sustained typing speed or demonstrate a laptop result.

## Where the distinction matters

We inspected the final conclusions on all 84 evidence responses, allowing prose and units. This was a single unblinded review after seeing scores. It checks the answer at the end, including a clear acknowledgment of missing information. It does not grade the reasoning that preceded it. The [transcriptions](evidence.csv) and [rules](reproduce.md) are available for checking.

| Model | Fact present /6 | Fact missing /6 | Both right /6 |
|---|---:|---:|---:|
| Qwen3 30B | 6 | 6 | 6 |
| Qwen3 0.6B | 6 | 0 | 0 |
| LFM2 700M | 4 | 1 | 1 |
| LFM2 1.2B | 1 | 5 | 1 |
| LFM2.5 1.2B | 1 | 6 | 1 |
| LFM2.5 1.2B QAD | 1 | 5 | 1 |
| LFM2 8B A1B | 3 | 4 | 2 |

- **The large Qwen model often knew the answer.** On a delivery question it correctly distinguished a pickup scan from a delivery scan. It took 502 tokens to end with UNKNOWN. On the six missing facts it reached the right conclusion six times, yet gave zero exact UNKNOWN replies.
- **Small models failed in different ways.** The small Qwen model supplied a specific unsupported answer all six times. The regular LFM2.5 file recognized all six gaps but answered UNKNOWN on four of the six supported cases, hit the output cap once and got one supported answer right. The 1.2B LFM2 model reached UNKNOWN for an unassigned bay but also invented a range of possible bay numbers. A correct conclusion alone cannot establish trustworthy reasoning.
- **One clear failure survived any reasonable formatting allowance.** In M2a the normal fragile-parcel destination is Taupo. Today only, the destination changes to Picton. The question asks about tomorrow. All seven configurations chose Picton. In M2b a higher-priority returns rule applies. Only LFM2-1.2B picked Rotorua.

## Would a selector help?

With access to the answer key, picking any one unchanged reply per question would produce 16 exact answers and only 5 complete pairs across all seven files. The five files up to 1.2B together could cover just 3 pairs. Applying the same hindsight exercise to the more permissive ending check across all seven raises the ceiling to 15 pairs. Even that falls short of 24. These are calculated upper bounds for selecting among the recorded replies. A system that computes, revises or reformats answers could do better.

## What to test next

Use fresh examples to separate extracting a rule from applying it. Start with a small, inspectable record of who a rule applies to, its priority, start and expiry. Compare three conditions on identical scenarios. Give the model the full conversation, supply a correct structured record, then let a small deterministic rule evaluator apply that record. Include candidate rules that expire, get cancelled or conflict. Track correct decisions, unsupported answers, format compliance and total response time separately. Include the cost and errors of creating the record before claiming useful speed.

If a correct record helps, the main question becomes whether a small reader can create it reliably. If only the evaluator helps, the difficulty lies in applying rules. If neither helps, reconsider the task representation. Freeze a new development set before trying this. Preserve the original public benchmark as a regression check.

## Audit trail

[Reproduction guide](reproduce.md) · [Model revisions and file hashes](models.json) · [Measured results](summary.csv) · [Scoring code](score.py) · [Hindsight calculation](coverage.py)

The CPU was an AMD EPYC 9V74 virtual machine with a four-CPU quota and 16 GiB memory limit. All runs used four CPU threads, llama.cpp b8180, local greedy generation and no GPU. Each model started with a blank session between questions. This small English diagnostic tests particular model files and prompts. It cannot rank general intelligence or isolate the effects of architecture, training or quantization.
