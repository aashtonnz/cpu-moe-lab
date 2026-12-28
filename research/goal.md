# One offline assistant on a mainstream laptop

**Goal** · Develop and experimentally validate an architecture that delivers useful general-purpose intelligence at 100 or more visible tokens per second on an ordinary consumer laptop CPU without a dedicated GPU. The same system must demonstrate both quality and speed.

A fast model that guesses, a calculator that solves only known operations and a capable model that pauses for long periods all miss the goal. A new result needs to explain which constraint it changes. Compare real outputs with established models on unfamiliar requests. Include corrections, changed priorities, missing evidence, arithmetic, instructions, writing and reasoning.

## Evidence needed to finish

Use the existing [joint benchmark](benchmark/README.md) as the working protocol. These are the lab’s engineering choices for testing the goal. An experiment on a cloud CPU can reject a candidate or justify a laptop test. It cannot establish success.

- Freeze one assistant, including its local models, memory, operating policy and helpers. Measure capability against Qwen3-30B-A3B-Instruct-2507 on the same tasks. Require the component minimums and an overall quality gap within five percentage points. Validate on independently authored unfamiliar tasks before claiming general capability.
- Use a retail mainstream 16 GB laptop CPU at its normal power setting. Report the specific configuration, memory, power and cooling. Keep all inference local. Count time spent on reading, planning, validation and errors. No GPU, external assistant, cached answers or pooled throughput across users.
- Measure sustained single-user delivery of useful writing. Require at least 100 visible reference tokens/s at the tenth percentile at both context lengths, at least 95% accepted writing and first visible output within two seconds at the 95th percentile. Include cold start and complete response latency separately. Repeat on another mainstream laptop before generalising.

## Research decisions

Treat these constraints as separate until the same prototype passes them together.

| Constraint | Evidence so far | Research direction |
|---|---|---|
| Interpretation | A [stronger reader](readers/README.md) completed 15/24 model-only pairs with room to calculate, versus 3/24 for the small model in short mode. | A [trained reader](roles/README.md) passed 24/32 but was correct in both question orders on only 18. The [calculation reader](quantities/README.md) selected the right operation and numbers on 26/30 calculations but guessed on all ten withdrawals. The [source index](ledger/README.md) withheld all eight missing answers but only solved 4/62 public questions. Retire strict word matching. |
| Selective computation | [Automatic calculations](workpad/README.md) improved full answers from 8 to 10 of 24. Hand-written evidence reached 15. The larger model alone reached 21. | [Selective calls](evidence/README.md) saved 15.8% of time but both models missed 11/40 requests. Retire this rule. One learned computation took 69 ms at the median on the cloud CPU across short questions. Keep the executor and measure complete answers when reusing evidence. |
| Reusable knowledge | The [session study](reuse/README.md) measures reuse up to an edit. A changed input can invalidate everything after it. | [Reusing sentence checks](evidence/memory.json) roughly halved check time on edits. Keep exact source links and retest when inputs or models change. |
| Sustained generation | [Early exits](depth/README.md) projected 14.68 tokens/s even with perfect foreknowledge. The shorter model reached 15.62 but changed every reply. | The [tiny writer](writers/README.md) exceeded 100 tokens/s on six direct requests but failed every one. The [learned writer](binding/README.md) passed 29/36 short descriptions from supplied facts. With [live selection](current/README.md), Qwen passed 21/32 versus 26 direct. Retire numbered choices. [Sentence edits](patches/README.md) took 186 s versus 177 s direct and passed 0/8 versus 4/8. Perfect reuse of the input still requires 249 decisions for 334 tokens on two fresh explanations. |
| Alternatives to transformers | The [pretrained recurrent model](recurrent/README.md) retained 93% of its writing speed with extra history but passed none of 12 long requests. [Rule learning](../concepts/select/README.md) failed when facts were missing. | Stop this compact recurrent configuration. Keep source references when writing. A single pass improved on word order alone. Reusing sentence records saved 1.41 ms over 40 arithmetic requests. Retire sentence scripts. The [guided recurrent writer](guidance/README.md) passed 0/8 and repeated practice material. Retire this version. Batched reading cost 7.78 ms per token at 16 positions. [Simultaneous sections](sections/README.md) saved 37.4% on fixed histories but failed every live request, with 70% of generated tokens waiting behind earlier text. Retire independent paragraphs. Check selective feed-forward computation inside a single ordered prediction. |

After each study, publish the inputs, result, limitations and resulting decision. Stop expanding approaches that cannot plausibly close the gap. Use the [task board](../TASKS.md) for current work and the [risk register](../RISKS.md) for unresolved failure modes.
