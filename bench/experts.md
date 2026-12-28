# Fewer experts on the cloud CPU

**Six active experts are worth testing further. Keep eight as the default.** Reducing the number of experts improved speed in every matched replay. Four was fastest and changed more predictions. The short answer check was too limited to establish that either change preserves quality.

## Speed and weight use

| Experts per layer | Weights per step | Reduction | Replay tokens/s | Paired speed | Matching choices | Short answers passed |
|---|---:|---:|---:|---:|---:|---:|
| 8 | 1.555 GB | 0.0% | 6.61 | 1.00× | 75/75 | 2/9 |
| 6 | 1.371 GB | 11.8% | 7.95 | 1.21× | 70/75 | 2/9 |
| 4 | 1.187 GB | 23.7% | 10.40 | 1.57× | 56/75 | 2/9 |

Each setting ran nine timed replays, covering three prompts in three orders. Numbers are medians. Six and four experts each beat the original setting in all nine comparisons. The median improvement including prompt processing was 22% with six experts and 60% with four. These rates describe a four-thread cloud CPU with the same text supplied to every setting.

The model uses about 819 MB of shared weights per step regardless of expert count. Six experts reduce the rest from 736 MB to 552 MB. Four reduce it to 368 MB. These figures describe the portions of the model involved in each prediction. Actual memory bus traffic remains unmeasured.

## Answer quality

The test required a short, exact answer within 32 tokens. A limit means generation was cut off and we cannot judge the intended final answer. A miss means the response ended but failed the check. Both count against strict task completion.

| Question | Group | Eight experts | Six experts | Four experts |
|---|---|---|---|---|
| Fence | math | Limit | Limit | Limit |
| Train | math | Limit | Limit | Limit |
| Count | math | Miss | Miss | Limit |
| Seats | logic | Limit | Limit | Limit |
| Order | logic | Limit | Limit | Limit |
| Day | logic | Miss | Miss | Miss |
| Sort | data | Pass | Pass | Pass |
| Object | data | Miss | Miss | Miss |
| Filter | data | Pass | Pass | Pass |

All settings passed the sorting and prime filtering tasks. All missed the weekday question. Thursday plus 17 days is Sunday. Eight and six answered Thursday, while four answered Saturday. On the digit count, eight and six answered 10 instead of 20. Four ran out of space.

The object question left the meaning of `name` ambiguous. The scorer expected Mia and all three gave apple. All three returned the correct quantity of two. Four also added Markdown fences. We retained the original grading and checked the wording separately.

An independent AI reviewer checked the implementation and replay timings and decoded the 27 short responses directly from the model vocabulary. The reviewer confirmed the strict scores and flagged the length limit and ambiguous field. The grader now verifies the recorded question set and the source hashes before recalculating results. The results archive also records the exact grader revision.

## Follow-up checks

These questions were selected after seeing the short answers. They are excluded from the original score. The train question was repeated with the same prompt and a 512-token limit. Each setting reproduced its original 32 tokens before continuing. The request time includes reading the prompt and generating the answer, excluding model loading and tokenisation.

| Experts | Generated tokens | Request time | Final answer |
|---|---:|---:|---:|
| 8 | 184 | 30.0 s | 48 km/h |
| 6 | 240 | 31.7 s | 48 km/h |
| 4 | 224 | 24.7 s | 48 km/h |

All three correctly divided 240 km by five hours and ended naturally. Each gave an explanation despite the instruction to return only the number. Six experts generated more text and took longer to finish than eight in this example. This is one observation per setting. It shows why time to a correct answer matters alongside token speed.

When the object question specified the buyer's name, every setting returned Mia and two in valid JSON. The original miss is weak evidence about reasoning ability.

## What the settings change

The Qwen model normally selects eight out of 128 expert networks at each of its 48 layers. This experiment asks the existing llama.cpp router to select six or four. It still ranks the experts and normalises the selected weights. The override applies both when the model reads the question and when it generates text. The original GGUF file and the normal benchmark remain unchanged.

A check in the CPU backend verifies the number selected for every routed multiplication. On each single-token step it counts 144 expert projections and checks the weight sizes against the pinned model. The shared portion includes the input embedding row, attention, router, normalisation and output weights. Each expert slot adds 92,012,544 bytes across all layers. The total is a count of logical model weights used per step. It cannot measure physical RAM transfers or cache hits. The model file stays the same size and all expert weights remain available.

## How the speed comparison works

The benchmark replays the first 24 generated tokens from each original eight-expert run for code, reasoning and prose. At each step it records what the model would choose next, then supplies the reference token so all three settings see exactly the same history. This is often called teacher forcing. We checked the reference against the original 64-token trials.

Each setting made 25 predictions per prompt, including the first prediction after reading the prompt. The generation timer covers the following 24 single-token steps. The request timer includes reading the prompt and selecting the first token. Neither includes model loading or tokenisation. A short untimed warm-up ran for each setting. Each prompt started with a cleared context. Three repetitions rotated the settings through each position in the running order. Ratios compare settings on the same prompt and repeat. The median of the paired ratios can differ from the ratio of the medians.

Agreement compares the greedy next-token choice to the baseline on 75 distinct prompt positions. It counts each position once across the three repeats. An alternative word can be equally valid. The comparison measures sensitivity to routing changes, and cannot establish answer quality.

## How the answer check works

Each setting separately answered the same nine short questions without replay. The questions cover arithmetic, logic and structured data. They use the Qwen chat format, greedy selection and natural end tokens. A reply reaching 32 tokens without an end token fails. Text answers must match after ignoring case and outer whitespace. JSON answers must have the correct values and types, with no duplicate keys or extra text. No generated code runs. Responses, stop reasons, questions and expected answers are included in the downloadable results.

The questions are a small informal check. Three overlap with earlier reasoning examples, and several are easy to answer in a single word. This does not test sustained writing, long conversations or executable code.

## Reproduction

The run on 28 December 2026 used [Qwen3-30B-A3B-Instruct-2507 IQ3_XS](https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/tree/6c6e8692f43e4ca663f7ece8229a1361090d3a4c), llama.cpp b8180, GCC 14.2 and four CPU threads on a Linux AMD EPYC 9V74 VM with 16 GiB of RAM and a four-CPU quota. No GPU or draft model was used.

Use the [Stage 2 prerequisites](README.md) on Linux with GNU ld, GCC and OpenMP. The first command downloads the target if needed and verifies the pinned file. The second can run offline from saved results. Choose a new directory for each run.

```sh
python experts.py stage2-runs/experts --download
python compare_experts.py stage2-runs/experts
```
