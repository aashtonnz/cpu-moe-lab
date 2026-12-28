# Can the CPU answer a reading question?

**A 108 KB model trained on the CPU found 28 exact answers in 96 questions. It took about 5 milliseconds per question.** A pretrained Qwen3-0.6B model given two relevant sentences found 30 and took about 897 milliseconds. Both times are medians for warm requests on the same cloud machine. The CPU reader can only copy a phrase. Qwen can generate new words.

This is a useful starting point for reading supplied documents. We have not demonstrated reliable answers, general reasoning or open-ended language generation. Even the best result here misses about two in every three reference answers. Some misses express the right idea with different wording.

## What worked

Giving Qwen just the two highest-ranked sentences cut the total prompt from 21,127 to 12,211 tokens across the 96 questions. It also raised exact matches from 26 to 30. It gained seven answers and lost three versus the whole passage. This is a small sample. The new memory is a question-specific index of sentences in the supplied document. It replaces the previous pilot's table of common byte sequences for this task.

The CPU reader and short-passage Qwen agreed on 16 correct answers. The CPU reader alone matched 12 more, and Qwen alone matched another 14. That adds up to 42 questions where at least one was right. Only a selector with hindsight could simply take all those wins.

**The confidence rule failed.** It asked Qwen for help on the 48 questions where the CPU reader was least confident. On that subset, the reader had nine matches and Qwen had eight. Low confidence identified hard questions, but did not predict whether Qwen would improve the answer. Keep both as baselines. Do not adopt that rule.

### Equal allowance per question

We specified four CPU-seconds per question in the [test plan](protocol.md). Four busy cores can spend that much in roughly one second of elapsed time. Each question gets a fresh allowance. We recorded complete runs and counted late answers as misses. The full-run column ignores the time allowance and keeps the same 24-token generation cap.

| Method | On time | Exact on time | Exact, full run | Mean token F1, full run | Mean elapsed time |
|---|---:|---:|---:|---:|---:|
| Qwen, whole passage | 18 | 4 | 26 | 49.0% | 1,404 ms |
| Qwen, two sentences | 63 | **29** | **30** | **52.2%** | 914 ms |
| CPU reader | 96 | 28 | 28 | 47.4% | 5.4 ms |
| First half to Qwen | 77 | **29** | 29 | 49.9% | 458 ms |
| Alternate questions | 79 | 28 | 29 | 49.7% | 471 ms |
| Least confident half to Qwen | 76 | 26 | 27 | 48.6% | 474 ms |

The last three rows simulate batch policies using the recorded requests. They send 48 questions to short-passage Qwen and answer the rest by extraction. The confidence policy pays for all 96 extractions and the sort. The other half schedules pay for 48 extractions. The comparison applies the same per-request limit. Some methods use far less of it. No live cancellation or production queue was tested.

A single timing pass per question leaves uncertainty near the deadline. Six full-passage and four short-passage requests were within 100 CPU-ms of it. One correct answer at 3,997 CPU-ms crossed to 4,002 when we included the confidence decision. At three CPU-seconds the CPU reader had 28 matches and short-passage Qwen had 14. At five CPU-seconds the counts were 28 and 30. Large differences in deadline scores partly reflect the chosen allowance.

### Where the answers went wrong

- **Lost evidence.** The top two sentences retained an annotated answer at its original position for 86 of 96 questions. For “What surrounds Plastoglobuli?” the full model gave “lipid monolayer.” Retrieval dropped the sentence beginning “They are surrounded” and the shorter version said “a membrane.”
- **Meaning and wording.** Both Qwen paths answered “7” for the number of independent schools in Newcastle. The text and references say “seven.” It is the right number but does not follow the instruction to copy the passage. We kept the standard score. One Jacksonville question has both 28 and 42 in its references even though the year in the question points to the 28-floor building.
- **Instruction following.** Only 37 full and 40 short answers ended naturally with a nonempty literal substring from the supplied passage or the prescribed UNKNOWN response. This is a rough format check. It cannot tell whether the answer was the shortest one. Fourteen full and sixteen short requests hit the 24-token cap. None of those got an exact match. The CPU reader always returns a literal span by construction.
- **Unsupported details.** The model can select a plausible value belonging to a different entity. This is especially concerning when the passage names the requested entity without specifying the requested fact.

## Invented fact checks

These are separate diagnostics. They do not contribute to the SQuAD results.

| Controlled task | Qwen, whole passage | Qwen, two sentences | CPU reader |
|---|---:|---:|---:|
| Correct after substituting facts, normalized | 16/16 | 16/16 | 14/16 |
| Same answers, strict text including punctuation | 6/16 | 6/16 | 14/16 |
| Said UNKNOWN when the named item lacked the detail | 0/8 | 0/8 | 0/8 |

For example, one passage said a different booking used the Red pier and the Birch ferry had a confirmed booking. It did not give a pier for Birch. Both Qwen paths answered “Red.” The CPU reader has no abstention mechanism.

Independent review found that the changed-fact template could be solved just by looking in the second sentence. We added a separate check where the same passage names two bookings and the question changes. Whole-passage Qwen got all 16 known values after normalization and the CPU reader got 15. For eight entirely absent bookings, Qwen expressed uncertainty in all eight replies. Only five used exactly UNKNOWN. Two added a period and one used a sentence. The CPU reader again guessed all eight. These small artificial checks distinguish failure modes without establishing robust understanding.

## Method and verification

We sampled two distinct paragraphs per article from all 48 SQuAD 1.1 development articles and one question per paragraph. The sample was shuffled with a fixed seed. We took the best exact and token-overlap F1 scores against the supplied references after lowercasing and removing ASCII punctuation, English articles and extra spaces. Exact match counts are benchmarks, not a manual truth rating. We cannot exclude exposure to SQuAD during Qwen pretraining.

The CPU reader ranks sentences by rare query words, length-adjusted frequency and shared word pairs, keeping two in source order. We trained 90 shallow boosted trees on 487,953 tokens from 8,000 questions in a disjoint set of training articles. Features include word overlap, neighboring word shapes, question type and position. The model learns which tokens fall inside an annotated answer. It picks a contiguous span of up to 12 tokens in one sentence. A further 400 questions from separate training articles set the length bias. Confidence is the mean classifier score of the selected tokens. This CPU component uses no pretrained embeddings. The 108 KB figure is the serialized tree file. Python and NumPy need additional memory.

Qwen3-0.6B Q8_0 from Qwen/Qwen3-0.6B-GGUF at revision `23749fefcc72300e3a2ad315e1317431b06b590a` used llama.cpp b8180 with four CPU threads, greedy decoding and thinking disabled. The runner cleared attention memory for each question, used the same instruction in both paths and alternated run order. The machine was a Linux VM reporting AMD EPYC 9V74 with four CPUs of quota. No GPU was used. One warmup preceded the main run. CPU measures process time across threads. Elapsed times for retrieval and sorting use their single-thread process times as estimates. We excluded loading and disk access.

Independent review reproduced the sample, split IDs, decisions and scores, checked raw successes and misses and independently traversed the trees on 14 cases. It caught a substring match for “south” in “southern.” We corrected the coverage metric to check annotated positions and the copy check to use the actual passage shown to each model. The offline verifier replays all 144 extractions. The full prompt and generated token logs are in the download.

## Use and reproduce

For the downloadable archive, use Python 3.12 and NumPy. The small CPU reader works offline. Treat its result as a candidate and read the retrieved evidence. It always proposes a span, including when information is missing.

```sh
python reader/answer.py results/extractor.json --passage "The bakery opened in 2011. The museum opened in 1987." --question "When did the museum open?"
python reader/verify.py results
python reader/report.py results
python reader/explore.py results reading.html
```

To reproduce training and inference from the repository, use a new output directory, the pinned model, GCC 14, CMake, Python 3.12, NumPy and scikit-learn 1.8.0. The build script uses the existing CPU benchmark build or compiles llama.cpp. The Python scripts download and verify the SQuAD files. The [model file](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf) must have SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`.

```sh
D=stage2-runs/new-reader
MODEL=models/Qwen3-0.6B-Q8_0.gguf
bash reader/build.sh
python reader/questions.py "$D"
build-stage2/out/generate "$MODEL" "$D/prompts.bin" "$D/answers.tsv"
OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 python reader/extractor.py "$D" --train
python reader/switch.py "$D"
build-stage2/out/generate "$MODEL" "$D/switch.bin" "$D/switch.tsv"
python reader/switch.py "$D" --score
python reader/report.py "$D" --save
python reader/verify.py "$D"
python reader/checks.py
```

Selected passages and human questions and answers come from [SQuAD 1.1](https://rajpurkar.github.io/SQuAD-explorer/) by Rajpurkar et al., based on Wikipedia. We selected and reformatted samples and added predictions and measurements. The dataset and these adaptations are available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See the [dataset paper](https://aclanthology.org/D16-1264/).
