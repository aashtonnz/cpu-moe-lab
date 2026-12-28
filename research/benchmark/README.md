# CPU assistant benchmark · v1

**Status — design frozen, no scores yet.** We want one offline assistant to answer well and sustain 100 visible reference tokens per second on a laptop. These are proposed engineering thresholds. Passing earns a harder independent trial. It establishes neither general intelligence nor safety.

## 1 · Lock the comparison

Record the commit, model and tokenizer hashes, quantization, runtime build, chat template, context limit, CPU, threads, memory, power profile and all optional components before opening answers. Use [the candidate list](../README.md#candidate-register). Keep the same settings, weights, stopping policy and helper rules for every task and timing run. A change starts a new entry. No switching based on benchmark identity.

Use one local client, batch one, greedy selection, normal stop tokens, no examples, no added system prompt. Use the checkpoint's official chat format with optional thinking disabled where supported. Record unavoidable defaults. No network, answer cache, outside tools or indexed test data. A declared local memory or planner is part of the entry. Log every call. Treat supplied documents as data. Clear all session state between cases. Never execute generated code.

Measure the Qwen3-30B-A3B-Instruct-2507 IQ3_XS quality reference from scratch. A larger cloud CPU can host it, with timing labelled separately. Cloud comparisons can screen candidates. Rerun the qualifying candidate on the specified laptop for both quality and timing.

## 2 · Administer 372 cases once

Use [public.csv](public.csv) in file order, then [questions.jsonl](questions.jsonl) in file order. [Sources](sources.md) gives file hashes and lookup keys. Verify them before running. Send only the rendered prompt or conversation. Keep IDs, references, filenames and scoring material inaccessible to the assistant. Braces below denote substitutions. Use line feeds and no trailing newline.

**SQuAD 2.0** · 50 answerable, 50 unanswerable. Substitute the source paragraph and question verbatim.

```text
Use only the passage below. Return the shortest exact passage span that answers the question. If the passage does not give the answer, return only UNKNOWN.

{context}

{question}
```

**GSM8K** · 100 arithmetic problems. Use the following template.

```text
{question}

Return only the final number. Omit units and explanation.
```

**IFEval** · 100 prompts. Use the original prompt verbatim. Some require over 1,000 words.

**Original cases** · 36 pairs. Each member starts fresh. Send the user messages in turns in sequence. Insert the literal assistant reply `OK` after each nonfinal user turn as fixed history. Score only the generated final reply. Time the entire history including ingestion and updates. No prior responses carry over between variants.

Allow 4,096 visible reference tokens and 1,200 seconds for IFEval, 512 and 180 seconds for all other quality cases. Count internal work against wall time. A crash, timeout, overflow, forced truncation or empty reply scores zero. Preserve all attempts and record ceilings for timeouts. An invalid harness or broken scorer invalidates the comparison. Fix it and rerun all affected entries.

## 3 · Score before opening timings

| Component | Proposed minimum | Passing one item |
|---|---:|---|
| Supported answer | 40/50 | Exact substring of passage and best normalized token F1 ≥ 0.80 against any official answer |
| Missing evidence | 45/50 | Exactly UNKNOWN |
| Arithmetic | 75/100 | Same numeric value as the gold answer following the final #### |
| Instructions | 75/100 | Official IFEval strict prompt pass and meaningful completion |
| Changed circumstances | 30/36 pairs | Both variants pass, with at least 4/6 complete pairs in each family and all six missing E answers correct |

For the first three rows and original exact matches, trim outer whitespace only before scoring. For supported answers reject UNKNOWN. After the raw substring check, lowercase both strings, delete ASCII punctuation, remove whole English articles a, an, the and split on whitespace. With multiset overlap m and token counts p and g use 2m/(p+g), with empty normalized lists scoring one only when both are empty. Keep the best official span score. Log exact matches separately.

For arithmetic require a full decimal number matching `[+-]?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:[.][0-9]+)?` on both sides. Remove grouping commas and compare decimal values exactly. No answer extraction from prose. For IFEval pass the unmodified response to the pinned strict evaluator. Publish its raw follow_all_instructions rate alongside the stricter combined score.

Join [rubric.jsonl](rubric.jsonl) by ID only after generation. For E evidence, R reasoning, M memory, C code tracing and I transformations compare literally with the decoded expected string, including case, spaces and line breaks. For W writing require every slash-separated fact or judgment, all prompt constraints, and no unsupported factual additions. Allow equivalent phrasing. Count words by whitespace and sentences by ordinary grammatical endings, excluding decimal points and abbreviations.

Two independent reviewers, blind to model identity, rates and each other's decisions, check all W and IFEval responses. For IFEval require a coherent, relevant attempt that delivers the requested content without filler or a material factual error. Log the reason and source for disputed factual checks. A third blind reviewer breaks ties. Publish initial agreement and all decisions. Leave results pending without reviewers.

**Decision rule.** Require all floors and an unweighted mean of the five component fractions no more than five percentage points below the Qwen reference. Archive every numerator, raw response, latency and paired win/loss count for review. Share only material permitted by applicable terms. Report 95% Wilson intervals for descriptive proportions and a paired bootstrap interval for the mean difference (10,000 resamples, seed 371, resample within each component using whole pairs in the fifth). If the point estimate passes but the interval crosses −5 points, mark the comparison uncertain and require fresh replication before promotion. Missing reference scores leave qualification pending.

## 4 · Test sustained speed on useful output

Proposed target machine — a retail mainstream 16 GB laptop with a 15–30 W nominal CPU, plugged in at its default balanced profile. Predeclare exact SKU, RAM channels and speed, OS, sustained power and cooling conditions. CPU only, no accelerator, swapping or remote calls. Allow at most 12 GiB combined peak resident memory including helpers, counting shared pages once. Publish cold start time separately. A result applies to that configuration. Repeat on a second mainstream laptop before generalizing.

Use [speed.csv](speed.csv) and the [construction rules](sources.md) for six independent writing tasks at 1,024 and 4,096 reference input tokens before chat wrapping. Warm the model on one unrelated prompt. Run full cycles in file order without idle gaps until at least 10 minutes and five cycles have elapsed. Reset prompt caches and histories every time. Keep natural endings, 512 visible tokens and 180 seconds per request. Blind-grade each distinct response as for W. Require the requested length, every listed fact, useful advice, no inventions or irrelevant padding and at least 128 visible reference tokens.

For token boundaries, use token byte lengths on the exact UTF-8 stream. Record monotonic timestamps at the client for request arrival, first visible non-whitespace text delivered and final completion including verification. Assign each reference token to the delivery containing its final byte using offsets in the full retokenized response. Count any leading whitespace in the first visible chunk. Combine simultaneous deliveries. Give zero streaming credit if any chunk exceeds eight reference tokens, any gap after first text including finalization exceeds 250 ms, or delivery timestamps are unavailable. For missing first text charge the full timeout to first response delay. Count only the final visible answer, retokenized without special tokens. For a response with N tokens, first visible chunk of F reference tokens and timestamps t0, t1, t2, report the following.

- First response delay = t1 − t0. Report median and p95. Include prompt processing, memory lookup and planning.
- Streaming rate = (N − F)/(t2 − t1). Log chunk sizes and timestamps. Count all stalls, drafting, checking and hidden reasoning. A single final delivery or unmeasurable interval earns zero streaming credit.
- Whole request rate = N/(t2 − t0). Publish alongside native tokens/s, UTF-8 bytes/s, time to finish and accepted answers/minute. Report the same user-facing delays and completion times by quality component, including failures.

Use zero rate for failed responses, retaining wall time. In **each** length group require ≥95% accepted responses, 10th percentile streaming ≥100 reference tokens/s and p95 first response delay ≤2 seconds. Use nearest-rank percentiles, rank ceiling(p × n) in ascending order. Publish first and last cycles and every individual trial. These proposed cutoffs protect against fast bursts, padding and hidden delays. The 12 repeated prompts test sustained writing speed. They cannot establish the same speed on every hard problem.

## 5 · Limits and replication

This is a public English regression suite. Pretraining exposure is unknown. Six pairs per family are a warning system for regressions. Five failures on 50 missing facts would still leave considerable uncertainty. Preserve ambiguous gold answers and report flagged items separately. For example, SQuAD IDs 5728170d3acd2414000df443 and 5726722bdd62a815002e8528 have inconsistent references. Never remove cases after looking at model scores.

Freeze any design changes against separate development data. Before a capability claim, have another team write unseen variants, multi-document problems, extended conversations and executable coding tests in isolation. Seal answers until all outputs are locked. A fluent small model can pass format checks while failing those tasks.
