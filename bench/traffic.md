# How much of Qwen3 does each token use?

**Ordinary decoding used 1.555 GB of distinct model weights per step on all three prompts.** Active experts accounted for 736.1 MB, shared weights for 819.2 MB and the input embedding for 880 bytes. These are decimal units. The run traced 189 ordinary generation steps across code, reasoning and prose.

**Physical memory traffic remains unknown.** The Linux VM exposed only breakpoint, MSR and software event sources. The only named MSR event was the timestamp counter. No memory controller counters were available. We can count the weight rows used by the model. Cache hits, repeated transfers, intermediate values and attention history all affect the bytes that actually cross the memory bus.

## Does drafting ahead reduce work?

The table compares runs with identical output token IDs. Values are GB per generated token after the first. The target and draft columns count each weight once per model call, then sum over calls. The IQ3 column counts the weight bytes supplied to the two IQ3 math routines, including repeated rows. These routines cover expert and attention query weights. The column overlaps with the target column and should never be added to the total.

| Prompt | Max proposals | Target | Drafter | Combined | IQ3 dot inputs |
|---|---:|---:|---:|---:|---:|
| Code | 0 | 1.555 | 0.000 | 1.555 | 0.890 |
| Code | 2 | 1.045 | 0.583 | 1.628 | 1.229 |
| Code | 4 | 1.098 | 0.975 | 2.073 | 1.724 |
| Reasoning | 0 | 1.555 | 0.000 | 1.555 | 0.890 |
| Prose | 0 | 1.555 | 0.000 | 1.555 | 0.890 |
| Prose | 2 | 1.237 | 0.704 | 1.941 | 1.484 |

The code prompt shows the tradeoff. Checking several positions together reduced the target's distinct weight volume per output token. The smaller model used enough additional weights to outweigh those savings. With four proposals the target evaluated 122 positions to produce 63 new tokens, nearly doubling the input volume of the IQ3 routines. Two proposals matched only on code and prose. Four matched only on code. The remaining three speculative outputs differed and are excluded from this table. See the raw summary for all nine trials.

## How often do nearby tokens pick the same experts?

Each token selects eight of 128 experts per layer. These counts average distinct experts per layer in consecutive six-position windows, across the 48 layers. The comparison uses the same selections shuffled within each prompt. It preserves how often every expert is picked.

| Prompt | Actual order | Shuffled expectation | Fewer distinct experts |
|---|---:|---:|---:|
| Code | 23.52 | 27.98 | 16.0% |
| Reasoning | 26.60 | 30.34 | 12.3% |
| Prose | 21.38 | 23.86 | 10.4% |
| Mean | 23.83 | 27.39 | 13.0% |

This comparison accounts for popular experts. The earlier GPU trace used a uniform random baseline and a different weight format, so the two percentages answer different questions.

The shuffled expectation is exact. If an expert appears in c of n positions, the chance it is absent from a random six-position window is C(n−c, 6) / C(n, 6). Summing the complementary probabilities gives the expected number of distinct experts. These overlapping windows come from only three answers. Repeated choices do not guarantee that weights are still in cache.

## Decision

Keep ordinary decoding for this setup. To reach 100 tokens/s while moving the full traced weight volume once per step would require about 155.5 GB/s for weights alone. That is a conditional calculation. It gives no measurement of the host's bandwidth, the cause of stalls or a laptop speed. A hardware comparison still needs memory controller readings with background traffic accounted for.

## Method and checks

On 28 December 2026 the experiment ran on a Linux AMD EPYC 9V74 VM with a four-CPU quota, four threads, 16 GiB of RAM and no GPU. The target was [Qwen3-30B-A3B-Instruct-2507 IQ3_XS](https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/tree/6c6e8692f43e4ca663f7ece8229a1361090d3a4c) and the drafter was [Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a). The pinned llama.cpp b8180 benchmark generated 64 greedy tokens per trial with end tokens masked. Warm-ups and prompt processing were excluded. Generation supplied 63 new tokens after the first. All nine sequences matched their corresponding mode in each of the three earlier runs. Instrumentation adds overhead, so these timing fields are for diagnostics only.

A GNU linker wrapper records the weight inputs to each CPU operation and the actual routed IDs on each verification pass, including rejected positions. The analysis checks all three projections per layer and the draft acceptance counts. For IQ3_S and IQ3_XXS it counts every dot-product call and cross-checks its logical payload against the operation trace. The separate distinct-weight calculation counts an expert once per call even when multiple positions use it. The drafter shares its input and output table, counted once per call.

An independent AI reviewer reproduced the counts and overlap estimates from the raw trace. The analysis now checks the input history of each draft call against the verification batch, with a regression test for missing calls.

### Reproduction

Use the [Stage 2 prerequisites](README.md) on Linux with GCC, GNU ld and OpenMP. The first command verifies both model files and downloads any missing ones. Use a new folder for a new trace.

```sh
python traffic.py stage2-runs/traffic --download
python traffic.py stage2-runs/traffic --analyse
```

The raw files include inputs and per-layer selections in batches.csv and operations.csv, generated IDs in trials.csv, host and source details in run.json and per-trial calculations in summary.json.
