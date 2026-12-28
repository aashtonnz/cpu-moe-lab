# Can the CPU keep what it has already read?

**Yes, for these short document sessions.** Keeping unchanged input blocks cut the time for 30 answers from 84.94 to 44.93 seconds. The model produced exactly the same tokens on every request. It answered all six corrections and all six withdrawals correctly. It made the same scoring error with and without reuse.

[Explore the sessions](lab.html) · [Decision rule](plan.md) · [Measured counts](results.json) · [Reproduce](reproduce.md) · [Project goal](../goal.md)

This is a gain in time to start the answer. The experiment produced just 56 output tokens per method across the entire set. It provides no evidence of sustained 100-token/s writing on a consumer laptop.

## What the prototype remembers

Each request includes the full current document and question. The CPU compares input tokens with the previous request in the same session. It keeps the model’s internal state for complete, identical 32-token blocks up to the first difference. It discards later state, including the entire old reply. There is no stored answer to look up. When the document changes near the start, the model must process nearly all of it again.

In the repair workshop example, the room changes from Pine to Birch. Then the booking is undecided. The assistant replies Pine, Birch and UNKNOWN. In the last question the subject changes to a delivery van. Only the common instruction block survives.

| Method | Correct /30 | Reused input tokens /2,527 | Total seconds | Median time to first token |
|---|---:|---:|---:|---:|
| Read whole prompt | 29 | 0 | 84.94 | 2.75 s |
| Read in blocks from scratch | 29 | 0 | 88.71 | 2.91 s |
| Keep matching blocks | 29 | 1,344 | 44.93 | 0.97 s |

The split control isolates the effect of batching. Reuse saved 49.4% against that control and 47.1% against whole prompts. All three methods generated identical token IDs and stopping decisions. Reuse was faster in all six sessions, with savings ranging from 43.7% to 51.7% against whole prompts. The only miss was “east gate” when the reference required “east”. We kept the original score.

## How much comes from the instructions?

The first 32 input tokens were identical across all prompts. A [separate control](intro-results.json) retained only that block. It reused 768 tokens and took 59.86 seconds. Keeping matching document blocks as well saved a further 14.94 seconds, about 25% of the instructions-only time. All 30 outputs still matched. This extra run came after the original comparison, so machine load may explain part of the difference.

| Six requests at each stage | Whole seconds | Reuse seconds | Reuse correct |
|---|---:|---:|---:|
| First question | 18.01 | 18.38 | 5/6 |
| Follow-up on the same text | 17.71 | 7.08 | 6/6 |
| Changed fact | 19.02 | 6.99 | 6/6 |
| Withdrawn fact | 18.05 | 6.23 | 6/6 |
| Unrelated question | 12.15 | 6.25 | 6/6 |

The first read cost about the same either way. The unrelated question still shares the instructions. This deliberately favourable layout puts edits toward the end of short, fictional documents. It cannot tell us how much an assistant would save in ordinary conversation, whether it would handle ambiguous corrections, or how persistent memory should work across sessions.

## Decision

The prototype cleared all four predeclared checks. Keep exact reuse for related follow-ups and leave it off for independent benchmark requests. Avoid spending the next round tuning block size. The experiment changes how much input work is repeated. It leaves the cost of generating each new token essentially untouched.

The next research question is whether a smaller number of model decisions can produce a useful paragraph. Test a model that selects source material and a compact plan, then lets CPU software assemble the output. Count every planning step, time until the first useful words and correctness after changes. Include tasks that require new prose, where copying alone should fail. Compare with direct writing from the same model.

One run on four threads of an AMD EPYC 9V74 cloud CPU, no GPU. Model [Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9), revision a06e946b. One warmup, one measurement per method per session, rotated order, model loading excluded. A separate tokenizer verified all input lengths and retained block boundaries.
