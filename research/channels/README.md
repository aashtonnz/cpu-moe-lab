# Can the CPU skip most feed-forward channels?

[Compare replies and channel selections](lab.html) · [Design](plan.md) · [Tasks](tasks.json) · [Ratings](review.tsv) · [Results](results.json) · [Reproduce](reproduce.md) · [Goal](../goal.md)

**Stop pruning this model.** We made two physically smaller copies of LFM2 700M. Keeping one quarter of the feed-forward channels almost doubled the rate of predictions on identical input. When the model wrote its own answers, three messages repeated fragments and the fourth was empty. It passed none of the 12 decisions. The original also struggled, so preserving its behaviour alone would still leave a quality problem.

## What got faster?

A channel is one intermediate value inside a layer. For each channel we can remove two rows of weights used to produce it and one column used to combine it with others. In this model the columns are packed in groups of 32. Removing whole groups allowed the existing CPU code to run on genuinely smaller matrices.

| Channels retained | Tensor MB | Median positions/s | Range over three runs | Agreed with original /128 |
|---|---:|---:|---:|---:|
| 100% | 443.94 | 66.98 | 57.72–73.57 | 128 |
| 75% | 372.27 | 84.31 | 75.77–87.07 | 50 |
| 25% | 228.95 | 126.11 | 124.40–130.22 | 5 |

In this [controlled test](pace.md) we supplied the same [passage](passage.txt) one token at a time after 16 starting tokens, rotating the three models. Each file made the same choices across all three runs. Agreement checks the favourite next token given identical text. Several continuations may be valid. The rate excludes delivery and does not measure useful writing.

We [ranked groups](fit.md) by summed squared activation across 48 separate calibration prompts before writing the evaluation questions. We saw 1,805 rows in each of the first 15 layers and 432 in the last, where the backend returns only the final prompt row. Each layer kept 54 or 162 of its 216 groups. We copied the original Q4_0 blocks and scales without retraining. An [independent array check](recorded/weights.json) verified all 48 changed and 100 unchanged tensors in each file. Zeroing the same discarded channels in the full network reproduced all 16 replies of the smallest file, including token IDs and stopping decisions.

## What reached the reader?

We asked six practical yes/no questions and requested two short notices, each twice with a deciding fact changed. Methods saw the same 16 prompts in a fixed shuffled order. We allowed 12 model tokens for each decision and 96 for each message. The [strict score](analysis.md) requires a natural ending, exact YES or NO, or a coherent 35–60 word paragraph following all instructions.

| Model or intervention | Exact /12 | Correct opening /12 | Notices /4 | Median stream tokens/s | Including wait, pooled tokens/s |
|---|---:|---:|---:|---:|---:|
| LFM2 full | 1 | 8 | 0 | 62.2 | 43.1 |
| Compact 75% | 0 | 6 | 0 | 73.6 | 55.4 |
| Compact 25% | 0 | 0 | 0 | 108.6 | 83.5 |
| Full with fixed 25% mask | 0 | 0 | 0 | 60.7 | 44.0 |
| Full with prompt selection | 0 | 7 | 0 | 58.7 | 45.2 |
| Full with current selection | 1 | 8 | 0 | 57.9 | 42.4 |
| Qwen3 4B Instruct 2507 Q4_K_M | 6 | 6 | 2 | 11.2 | 6.8 |

The [opening check](diagnostic.json) was added after scoring. It accepts the right first word regardless of case, extra words or truncation. Full LFM2 got both openings right in only two of six pairs. Compact 25% never even began with YES or NO. Both dynamic selections read the full prompt and leave the first prediction intact, limiting what this check can reveal about them.

The writing columns count visible Qwen reference tokens, including errors. The stream rate excludes the initial wait and first delivery. The pooled rate includes prompt processing through completion. Compact 25% delivered 112.5, 106.3, 0 and 111.0 tokens/s after first text and hit its token cap on 15 of 16 total requests. **Every method scored zero at the tenth percentile after counting failed or uneven messages as zero.** With four messages that statistic is the minimum. All [advance criteria](plan.md) failed.

For example, when high tide moved a beach cleanup, full LFM2 gave two meeting places and added a picnic. Qwen gave the right place but mentioned the unused pier despite an explicit instruction to omit it. Another Qwen reply got the logistics right but omitted the broken heater. The strict grades include such omissions. One AI wrote the requests and rated distinct messages with method names hidden. The small sample, short limits and recognisable styles rule out general quality rankings.

## Why choosing channels on demand fell short

A few large values can carry most of the activity. The CPU needs to know which ones to compute in advance. We [measured the share of squared activity](energy.json) retained in an untouched run, which matched all 16 original answers.

| How channels were chosen | Keep 25% | Keep 50% | Keep 75% |
|---|---:|---:|---:|
| Fixed groups from calibration | 29.44% | 54.81% | 77.74% |
| Individual channels from the request | 50.78% | 72.28% | 88.07% |
| Individual channels from the preceding step | 51.59% | 72.06% | 87.40% |
| Best current groups of 32 | 51.75% | 73.98% | 89.87% |
| Best current individual channels | 91.23% | 98.63% | 99.91% |

The last two choices require current activations. They maximize this measure for their respective layouts. They cannot guarantee correct output. Only the fixed 25% and 75% selections became smaller files. Both individual interventions at 25% still used full matrices and zeroed unwanted values. Copying, scoring and selecting took 6.28 ms per request for prompt selection and 1.69 ms per later step for current selection across all layers. Live timing also includes applying the masks.

The model has 286.65 MB of feed-forward weights and 157.28 MB of other tensors. The prompt's top quarter touched 99.996% of packed groups in the final feed-forward matrix. Even if the first two matrices cost only one quarter each, that leaves 300.61 MB per step under a one-read scenario. Current selection first requires both full matrices and touches 99.989% of groups in the third, leaving 443.93 MB. At the earlier [24.20 GB/s sequential read rate](../../bench/cloud.md), those scenarios take 12.42 and 18.34 ms against a 10 ms budget. These are estimates for this layout. Cache reuse and actual reads were unmeasured. Even the full model ran faster than the simple projection.

## Measurement correction and limits

The original diagnostic logger stored powers of two and their following steps. The first attempt to compare with the preceding step lacked step 7. We [changed only the sampling predicate](build_pairs.sh) and [repeated the untouched observer](recorded/paired.json). All 16 token sequences, byte boundaries, texts and stops matched. All 101 shared activation records matched exactly. The corrected trace added 25 records. The live timings and ratings stayed unchanged.

We measured 71 dependent positions at steps 1, 2, 4, 8, 16, 32 and 64 as reached. We averaged across layers and sampled steps within each request, then across requests. Step 1 uses the prompt for the preceding selection. Excluding it left 55 positions, with 50.75% retained from the preceding step, 49.82% from the prompt and 91.17% from the current step at quarter width.

This was a four-thread AMD EPYC 9V74 cloud VM trial with a four-CPU quota, 16 GiB of RAM and no GPU. We used stock llama.cpp b8180 operations. The results reject these particular selections on LFM2 700M. Models trained for sparse groups remain an open question. No consumer laptop or sustained general-purpose trial has passed.
