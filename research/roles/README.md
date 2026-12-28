# One pass, two roles

**The new reader passed 24 of 32 short requests in a median 28.5 milliseconds. Qwen3 4B passed 28 and got the facts right in all 32.** The reader learned more than the order of the names, but eight factual mistakes and unstable answers under rewording rule it out as a standalone assistant.

[Explore the notes, highlighted words and all 160 replies](lab.html) · [Plan](plan.md) · [Review](review.tsv) · [Reproduction and licences](reproduce.md)

## What changed

In the [previous experiment](../current/README.md), the model chose names from a numbered list. Reordering the choices changed 14 of its answers. This time we trained a reader to point straight into a passage. For example, consider this note.

> At Lark Quarry the deed is held by Birch Holdings. Daily operations are in the hands of Westline Minerals.

The reader located “Birch Holdings” as owner and “Westline Minerals” as operator in one reading pass. It handed the two spans to the [CPU writer](../binding/README.md). When the two jobs were reversed without moving the names, it still gave the same answer. This error is easy to miss when testing only one version of a question.

The prototype uses a 33.4 million parameter MiniLM encoder. We updated 7.3 million parameters, including two projections that let each requested role select the start and end of its answer. Both roles use the same projections. A special position means unknown. No numbered menu or name detector is needed. We used 1,536 generated training notes and 144 more for practice checks. Both fields were correct on every practice note by the second training pass. The fixed four-pass [training run](training.json) took 172 seconds through the last validation.

## Main comparison on fresh notes

Each of 16 fictional situations appears twice. Some versions change the answer, while others move words around without changing the facts. The question uses a fixed form naming the subject and two properties. Half of the 32 requests ask for roles that never occurred in the generated supervision. The labels may be familiar from pretraining and to the shared writer.

| Method | Facts right /32 | Full pass /32 | Both versions /16 | Median reply | Total seconds |
|---|---:|---:|---:|---:|---:|
| One pass, trained reader | 24 | 24 | 10 | 28.5 ms | 1.03 |
| Two questions, original MiniLM | 16 | 16 | 4 | 35.9 ms | 1.23 |
| First two candidate names | 10 | 10 | 0 | 0.065 ms | 0.005 |
| Qwen3 4B direct | 32 | 28 | 13 | 3.74 s | 121.25 |
| Correct record supplied | 32 | 32 | 16 | 0.037 ms | 0.002 |

Times cover the whole response with models loaded on a cloud CPU. The original MiniLM answers two separate questions together in one batch. The new reader processes 1,112 input positions across all 32 requests compared with 2,160 for that batch approach. Total time fell by 16.6%. Training, prompts and answer selection also changed, so the difference cannot be attributed to sharing the passage alone. The last row has the answers in advance and measures writing only.

One AI reviewer graded 107 distinct responses with identities and timing hidden. Style may reveal the method. Full credit requires all current facts in one or two clear sentences. Two Qwen replies used labels and two included superseded information. All four had the correct current facts. Requiring exact extractions as well as passing prose leaves the three extraction scores unchanged.

| Passed requests | Trained roles /16 | New roles /16 | Swapped roles /8 | Note reordered /8 | Corrections /8 | Withdrawal pairs /8 |
|---|---:|---:|---:|---:|---:|---:|
| One pass | 14 | 10 | 6 | 7 | 4 | 7 |
| Two questions | 8 | 8 | 3 | 2 | 6 | 5 |
| First two names | 6 | 4 | 4 | 4 | 1 | 1 |
| Qwen direct | 14 | 14 | 6 | 8 | 7 | 7 |

The trained reader recovered 54/64 fields exactly. It picked seven wrong spans for known values, missed two known values and filled one unknown incorrectly. In the four unconfirmed versions it passed three. Three of its failures put an entire clause or a fragment into a name field. All the names could be copied literally in this study. Free-form questions, longer documents and original writing remain untested.

### Does changing the question change the facts?

Ask for the same roles in reverse order, then compare the extracted names in their original slots.

| Reader | Both right, original | Both right, reversed | Answer changed | Right in both orders |
|---|---:|---:|---:|---:|
| One pass | 24 | 25 | 14 | 18 |
| Two questions | 16 | 16 | 0 | 16 |
| First two names | 10 | 12 | 32 | 0 |

All 18 agreements by the trained reader were correct here. However, it needed at least 24 stable correct answers, 26 full passes, 12 on new roles, 12 complete pairs and a gap of at most two passes from Qwen. It missed all five. It met the remaining requirements for speed, unknowns and beating the position rule. See the [complete results](results.json).

## Two follow-up tests

**Changing only the role labels caused little harm on simple sentences.** In a [controlled check](shift.json) we reused the same names and sentence patterns with trained and unfamiliar roles. The joint reader got both fields right on 64/64 with either set of labels in simple training-style sentences. With two other constructions, that fell to 60/64 and 59/64 respectively. These are repetitive combinations, some with artificial job assignments. The drop on the main notes cannot be explained by unfamiliar role labels alone.

**Agreement sometimes preserves a mistake.** After seeing the main results, we [tested a rule](transfer.md) on all 32 earlier T-100 notes. Read each note twice with the requested roles reversed. If the answers agree, use the first one. Otherwise ask Qwen to write from the original note. We ran the system live, counting both readings and any extra call.

| Earlier development notes | Facts right /32 | Pass /32 | Pairs /16 | Total seconds |
|---|---:|---:|---:|---:|
| Qwen alone, historical T-100 run | 29 | 26 | 12 | 133.31 |
| Agreement with live Qwen fallback | 29 | 29 | 14 | 64.56 |

The reader agreed on 18 and was correct on 17 of them. It missed that the coach and manager had swapped jobs. All 14 calls to Qwen matched the earlier direct replies. The two checks together cost 2.48 seconds across all requests. The median complete reply took 104 ms, but the slowest took 6.11 seconds. The faster path fixed one factual mistake and three format issues while introducing a new factual mistake. [Inspect each routing decision](audit.json).

The earlier cases were known during development, and the rule arose from the main results. This is exploratory evidence. The timing comparison uses separate runs. Agreement alone cannot validate an answer.

## Decision

Retire this standalone reader for general use. Keep it as a baseline for selective computation. Move beyond the two-role exercise. Test whether one local system can answer varied questions about previously unseen documents and recognise when information is missing or changes. Compare with direct generation, freeze the choice of when to use the larger model before evaluation and count the entire cost of mistakes and verification.

The [joint laptop goal](../goal.md) is still open. These are short, whole responses on a four-CPU server allocation. They do not demonstrate sustained 100-token/s writing or comparable general intelligence.

The adapted reader derives from [deepset MiniLM](https://huggingface.co/deepset/minilm-uncased-squad2/tree/934656cdda79824eabf503ed56e15c01ddbdbe3f) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The writer uses WebNLG+ by Castro Ferreira and colleagues (2020) via GEM under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See [attribution and changes](reproduce.md).
