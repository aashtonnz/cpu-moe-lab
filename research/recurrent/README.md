# Can a small recurrent model keep track of a correction?

**RWKV kept most of its writing speed as the history grew. It failed every long request.** The tested model reached 44.64 displayed tokens per second after reading the longer prompts on a cloud CPU. Its replies often repeated the bulletin or contradicted a correction. Stop this configuration as a standalone assistant.

[Compare all 60 replies offline](lab.html) · [Study plan](plan.md) · [Cases](cases.tsv) · [Judgements](review.tsv) · [Measurements](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## Why test this?

As a transformer writes, it can consult stored information about each earlier token. That work tends to grow with the conversation. A recurrent model continually updates a compact state. It can save memory and keep the cost of writing more predictable. The difficult part is deciding what to retain, what to discard and what to replace.

We gave each model six new situations twice. One follow-up was neutral and the other changed the correct answer. We asked for a reminder, a message about a call, a purchase calculation, an eligibility judgement, a visitor notice and a travel recommendation. We repeated the small-model trials with [20 unrelated notes](archive.txt) inserted after the follow-up and before the question. Every request started with empty memory. The larger Qwen ran the short cases to check their difficulty.

## Measured on a four-thread EPYC cloud CPU

| Model and history | Passed /12 | Both versions /6 | Writing tokens/s | Overall tokens/s | Median seconds to first text |
|---|---:|---:|---:|---:|---:|
| RWKV7-G1 0.4B short | 3 | 1 | 47.99 | 38.36 | 0.28 |
| RWKV7-G1 0.4B long | 0 | 0 | 44.64 | 13.08 | 3.49 |
| Qwen3 0.6B short | 1 | 0 | 37.74 | 27.66 | 0.41 |
| Qwen3 0.6B long | 3 | 0 | 22.38 | 4.95 | 5.26 |
| Qwen3 4B Instruct short | 6 | 2 | 10.61 | 7.59 | 2.27 |

Writing counts displayed text after the first piece with a non-space character. Overall includes reading, the first piece and all remaining work through stopping. Both use the same reference tokenizer and include wrong and unfinished text. The runner displayed two unfinished reasoning traces on short RWKV arithmetic requests. Giving those traces zero credit while charging their full time reduces its short overall rate to 26.09 tokens/s. Rates describe short replies pooled across tasks. They cannot certify sustained useful delivery.

The bulletin added 811 common tokens, 850 in RWKV's vocabulary and 811 in Qwen's. RWKV prompts went from 55–90 to 905–940 native tokens. Small Qwen went from 57–97 to 868–908. Writing speed fell by 7% for RWKV and 41% for small Qwen. They wrote different replies, so this measures the whole configurations. The runtime allocated 6.19 MiB of recurrent state for RWKV and 224 MiB of key and value storage for small Qwen at its configured 2,048-token capacity. Those allocations exclude weights and other working memory.

## What happened to the facts?

- **Delivery.** A glass map originally due at South Pier was redirected to Fox Lane. RWKV got both short reminders right. After the bulletin it claimed that the archive had moved to an adult education centre, a location from a pottery club item.
- **Evidence.** A clinic withdrew a medical report. Short RWKV correctly declined to confirm the diver's eligibility but invented a reason for the retraction. After the bulletin it confirmed eligibility outright. Small Qwen claimed the diver still had a current check in both versions with the withdrawal. Large Qwen explained the uncertainty correctly.
- **Deadline.** A cheaper train was delayed to exactly noon. The passenger needed to arrive before noon. Long RWKV repeated the old 11:45 arrival. Large Qwen chose the right train after the change but called 11:45 am later than noon in the unchanged case.

| Model and history | Neutral passed /6 | Changed passed /6 | Explicit obsolete claims /6 changed | Hit limit /12 | Pairs if every capped reply passed /6 |
|---|---:|---:|---:|---:|---:|
| RWKV short | 2 | 1 | 1 | 3 | 3 |
| RWKV long | 0 | 0 | 2 | 7 | 3 |
| Small Qwen short | 1 | 0 | 2 | 2 | 1 |
| Small Qwen long | 2 | 1 | 2 | 0 | 0 |
| Large Qwen short | 2 | 4 | 0 | 3 | 4 |

One reviewer graded 58 distinct question and reply combinations with model and history labels hidden. Two duplicates received the same grades. Delivery reminders needed to address the driver in a friendly way in one sentence. The larger model's correct delivery details lost credit for a separate greeting. Allowing that greeting raises its score to 8/12 and 3/6 pairs. A stale claim means the reply explicitly presented an obsolete fact or instruction as current. Missing information or unsupported decisions can still fail without meeting that definition.

The last column is a deliberately generous sensitivity check calculated after the run. Granting every reply cut off at 96 native pieces a pass would still leave RWKV below the planned minimum of five pairs at either length. Even among its five long answers that finished naturally, it gave an unsupported clearance, a contradictory packing list and a budget with no purchase quantity.

## Decision and limits

The two small checkpoints differ in parameter count, tokenizer, training and chat behaviour. RWKV7-G1 is a base checkpoint trained with some chat data. The larger Qwen uses a different quantisation. See [revisions and settings](reproduce.md). These six analyst-written cases are a screening test with a single reviewer and one timing run. The bulletin changes both distance and content. The weak short scores make it impossible to isolate how much of the failure came from lost memory. The results rule out this setup for further qualification. They do not establish a limit on recurrent models.

Our next question is whether one expensive pass can produce several final words at once. Test a model trained to fill missing positions in a block together. Charge every repeat pass and check whether words agreed with one another after a change. The [earlier parallel experiment](../parallel/README.md) spent more time verifying guesses than it saved. A block model must earn its advantage on independently generated replies without access to a prior answer.

The [full benchmark](../benchmark/README.md) still requires quality against Qwen3-30B and sustained speed on the same mainstream laptop configuration. Neither has been demonstrated here.
