# Can one calculation write ahead?

**Stop this version of parallel prediction.** It reproduced every token of the ordinary model's replies, including the mistakes, and made every reply slower. Across 15 new requests the time rose from 38.12 to 54.26 seconds, a 42.3% increase.

[Inspect each prediction offline](lab.html) · [Study plan](plan.md) · [Full results](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

## Why try it?

Ordinary language models read a large set of weights again and again as they write. If a single pass reveals several upcoming words, small predictors could guess them in advance. The CPU could then check those guesses together while the weights are available.

We added three independent predictors to an unchanged Qwen3-0.6B model. Each sees the same internal state that chose the next token, a short piece of text. Each predicts a different position after that token. The original model checks the batch. At the first wrong guess we discard it and everything after it, then continue from the last correct position. The predictors learned from 48 examples of the model's own writing. They had no access to the 15 test answers.

## Measured on a cloud CPU

| Method | Total seconds | Seconds after first tokens | Tokens/s after first tokens | Replies identical to serial |
|---|---:|---:|---:|---:|
| Ordinary generation | 38.12 | 34.08 | 40.81 | 15/15 |
| Up to three learned guesses | 54.26 | 50.33 | 27.64 | 15/15 |
| Three guesses supplied from answer | 20.97 | 16.96 | 82.04 | 15/15 |
| Seven guesses supplied from answer | 17.88 | 13.80 | 100.79 | 15/15 |

**The last two rows are ineligible.** They read future tokens from a previous run of the same question. All supplied guesses were right and the preparation time is excluded. These rows measure what verification cost in a particularly favourable case. Even the seven-guess run averaged 78.63 tokens/s when prompt processing was included. It reached 95.73 tokens/s after the first token on prose alone.

Rates pool 1,406 visible tokens from 15 short replies. The after-first rates exclude one token and the corresponding initial delay per request. There was no quality filter, long-context trial, sustained session or measurement of delivery to a client. Nothing here establishes the 100-token/s [laptop requirement](../benchmark/README.md).

## What consumed the time?

| Task | Ordinary seconds | Learned seconds | First guess wrong | Extra tokens kept |
|---|---:|---:|---:|---:|
| Prose | 7.50 | 12.95 | 207/232 | 30 |
| Python | 16.91 | 21.68 | 310/426 | 202 |
| Arithmetic | 13.71 | 19.63 | 296/378 | 111 |
| **All** | **38.12** | **54.26** | **813/1,036** | **343** |

The predictors offered 3,092 tokens. Verification kept 343. On 141 attempts one token survived, on 44 two survived and on 38 all three survived. The other 813 attempts contributed nothing. This reduced model rounds from 1,383 to 1,040, excluding the initial steps and final token at the length limit. But each learned round required processing several positions. Prediction took 1.04 seconds in total. Model work in the loop, including checking and recovery, took 48.93 seconds compared with 33.72 seconds for ordinary writing. Removing even the entire prediction time would leave the design slower.

Of the 343 kept tokens, 245 ended five-token sequences absent from the prompt, preceding answer and recorded training sequences. Another 22 ended sequences seen in the prompt or earlier answer and 62 matched training, with some overlap. Eighteen were too early to form a five-token sequence. The predictors could sometimes generate fresh text. They rarely did so for long enough to pay for checking.

### Could better training change this?

An additional [calculation](coverage.json) made after the trial gives the predictor the correct continuation and asks how many rounds it needs to reproduce each fixed answer. The predictor can select only 384 common tokens. They cover 992 of the 1,406 test tokens and just 140 of 267 prose tokens. Even with perfect choices it would need at least 557 rounds, versus 353 with unrestricted three-token guesses. This calculation minimises rounds, not seconds. It assumes free access to the right answers. More data, conditional predictions or a different model could change the outcome. The evidence rules out this particular design as tested.

## What still blocks the goal?

The model's mistakes survived exactly. For example, the cafe paid $126 for seven boxes, received an $18 refund and sold six boxes for $144. Profit was $36. Every method said $24. In the orchard example, the answer credited bees while overlooking increased watering. Eight outputs reached the 128-token limit, including every code request. We did not execute any generated code. Exact agreement measures preservation only. This small model already failed our [quality screen](../screen/README.md).

One interleaved run on four CPU threads, AMD EPYC 9V74 cloud VM, 16 GiB memory limit, no GPU. Qwen3-0.6B Q8_0 revision `23749fefcc72300e3a2ad315e1317431b06b590a`, llama.cpp b8180. The test prompts were analyst-written, held out from this training and similar in subject to the training set. The original model's pretraining is unknown. There is no independent quality grade.

**Next decision** · Test whether a stronger reader can pass information to a lightweight writer in one step per request. Check the effect of removing or swapping that information on new situations, and charge for both models. This addresses a different cost from checking every written token.
