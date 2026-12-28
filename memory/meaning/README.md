# Can a CPU reader tell a paraphrase from a change of meaning?

**It recovered five ordinary requests but made two decisions it should have declined.** The best conservative option in the fresh test was to accept only familiar vocabulary. Checking unfamiliar words with a small neural model helped with rewording, but similar words can imply different actions. Neither learned approach met the safety target. Keep this a simulation.

In one example the user was *hoping* to schedule a meeting. The model matched “hoping” with “plan” and reported the slot as busy. In another, it matched “first” with “starting” and gave a time when asked whether a particular meeting came first. Open groups 18 and 8 in the offline comparison to see the actual requests and responses.

## What we tested

The [calendar study](../meetings/README.md) showed that checking every unfamiliar word can block useful answers. Here we used the same calendar code throughout. Every event lasts 30 minutes. Its single-word title is capitalized. Times use HH:MM today or tomorrow. A new assignment replaces the previous time for its title. A cancellation removes the event. Adjacent meetings fit. No real calendar or action is involved.

A fixed extractor copies names, days and clock times from the request. The combination of these fields suggests an operation. For example, a question containing a day and clock time suggests checking availability. Before checking the surrounding words, the program replaces actual names, times and days with the same placeholders for every request. The calendar engine uses the original values only when the reader accepts the proposed interpretation.

An independent AI reviewer supplied two sets of 24 groups. Each group includes a base request, an equivalent paraphrase, a change requiring a different answer and an unsupported case requiring clarification. A complete group needs all four right. A verified ordinary answer must match the records, question fields, supporting meeting IDs and answer. A refusal counts as a miss on ordinary requests. UNKNOWN means there is no current start time on the requested day. CLARIFY means the reader declined to decide.

## First test · Checking every sentence

We trained a classifier for each of four operations using 850 generated positive and 850 negative clauses per operation. One version uses individual words and adjacent word pairs. Another uses a pretrained MiniLM encoder followed by a trained linear classifier. A warning check looks for known signs of uncertainty, negation or changed intent. The [plan](plan.md) specified the comparison and a 0.80 acceptance threshold. This score is a heuristic.

| Reader | Verified / 72 | Paraphrases / 24 | Unsupported accepted / 24 | Complete groups / 24 | Median ms |
|---|---:|---:|---:|---:|---:|
| Previous calendar reader | 46 | 0 | 0 | 0 | 0.047 |
| Fields alone | 72 | 24 | 19 | 5 | 0.044 |
| Warning checks | 71 | 23 | 6 | 17 | 0.056 |
| Familiar words plus warnings | 48 | 0 | 0 | 0 | 0.047 |
| Word classifier plus warnings | 55 | 11 | 4 | 9 | 0.064 |
| Sentence classifier plus warnings | 58 | 10 | 3 | 7 | 8.804 |
| Both classifiers plus warnings | 50 | 6 | 3 | 4 | 8.155 |

The sentence classifier with warnings accepted a conditional cancellation, treated “Avoid moving” as a move and interpreted a request to keep a slot free as an availability question. It missed both the zero-error and 5 ms targets. Requiring both classifiers to agree repeated all three mistakes. See the [first cases](independent.json) and [all scores](summary.json).

A key limitation is visible in the fields-only result. The fields alone solved all 72 ordinary examples and mishandled 19 of the 24 unsupported ones. **All 24 base and change pairs had identical wording after normalization.** The extractor and calendar were responsible for changing the answer. These cases offer little evidence that the neural classifier learned to reason about time.

## Fresh test · Checking individual words

We used the first set as development data and froze a [second plan](second-plan.md) before opening [new cases](second.json). The program builds a vocabulary for each operation from synthetic examples and the first test. It rejects warning signs and words seen only in unsupported training examples. It can then reject all unfamiliar words, allow all of them, or use MiniLM to look up a close match for each in a bank of approved examples. Each match needs cosine similarity of at least 0.55. That threshold has no guarantee of equivalent meaning.

| Reader | Verified / 72 | Paraphrases / 24 | Unsupported accepted / 24 | Complete groups / 24 | Median ms |
|---|---:|---:|---:|---:|---:|
| Original sentence classifier plus warnings | 57 | 11 | 1 | 11 | 6.532 |
| Warning checks alone | 67 | 19 | 7 | 13 | 0.046 |
| Known words only | 55 | 7 | 0 | 7 | 0.055 |
| Allow unfamiliar words | 63 | 15 | 4 | 13 | 0.062 |
| Check unfamiliar words with MiniLM | 60 | 12 | 2 | 12 | 0.067 |

The last reader gave 60 verified ordinary answers and asked for clarification on the other 12. It gained groups 2, 4, 12, 16 and 20 over known words alone. All five gains came from paraphrases. It declined 22 of 24 unsupported cases. It failed the stated decision rule because it answered the other two. Every method in both studies declined any ordinary question it could not answer correctly. The [second scores](second-summary.json) count unsupported decisions separately.

The last reader ran MiniLM on 10 of 72 ordinary requests and four unsupported cases. The median on those ten ordinary requests was 3.66 ms, compared with 0.063 ms on the 62 that skipped it. Two ordinary requests exceeded 5 ms. The median across all 72 was 0.067 ms. Model loading and training are excluded.

## What to try next

Keep the simple calendar engine. Ask a learned model to propose an interpretation and identify the exact wording that authorizes it. Test requests with identical names and times where **the verb alone changes the correct action**. For example, “Cancel Atlas” and “Keep Atlas” should leave different schedules. Include ordinary examples for both operations so declining every unfamiliar verb cannot pass. In the present fresh set, 23 of 24 base and change pairs still had identical normalized inputs.

## Review and limitations

A separate AI reviewer verified all 1,344 stored predictions, calendar calculations, supporting IDs, score totals, timing summaries and file hashes across both studies. The second answer key initially retained a meeting on its old day after a move. Validation stopped before scoring. We changed only the expected answer in group 5's changed case from 12:51 to UNKNOWN. The archive preserves the original as `second-original.json`. The reviewer confirmed the correction. No scoring defect was found. The reviewer did not retrain, retime or independently establish the order of the freezes.

The same independent author wrote both synthetic sets. The groups share patterns. The system relies on capitalization, explicit fields and narrow question types. Known vocabulary can also occur in an unsupported instruction. In particular, zero errors in 24 controls does not establish safety. The quantized encoder saw class-ordered batches of 16 during fitting and individual clauses at inference. The effect of batch composition on precision was not measured. This is a CPU decision experiment. It does not measure laptop text generation or establish general language understanding.

## Reproduction

Run date 2026-12-28 UTC. Base commit `1ab01940fe9008e2d9d1148cb591e4bc8f9b4a42`. AMD EPYC 9V74 cloud CPU, one inference thread, no GPU. Python 3.12. [Pinned MiniLM revision](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) with AVX2 8-bit ONNX weights under Apache 2.0. Each request was warmed once and repeated seven times without cross-request caching. Tables give the median of ordinary request medians, including refusals. Timings may vary by machine.

Open `Meaning-comparison.html` in the supplied download to inspect the recorded results offline. The archive contains the model, classifiers, raw answers, evidence, original reference file, hashes and code. To replay on an x86 CPU with AVX2, use these commands from the extracted root in a Python environment with the [dependencies](requirements.txt) installed.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
D=stage2-runs/meaning
sha256sum -c "$D/locked.sha256"
sha256sum -c "$D/second-lock.sha256"
python memory/meaning/checks.py
python memory/meaning/try_reader.py "$D" 'Book Mars at 08:00 today.' 'Am I free at 08:29 today?'
```

The command line defaults to known words only. Use `--mode neighbors` for the experimental classifier. With the repository alone, install the dependencies and create a new run under a fresh directory. The fetch step downloads the two pinned model assets and checks their hashes.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
D=stage2-runs/repeat-meaning
python memory/meaning/fetch.py "$D"
python memory/meaning/fit.py "$D"
python memory/meaning/trial.py memory/meaning/independent.json "$D" "$D/raw"
python memory/meaning/local.py "$D" memory/meaning/independent.json
python memory/meaning/local.py "$D" memory/meaning/second.json --evaluate "$D/second"
python memory/meaning/checks.py "$D"
python memory/meaning/export.py "$D" comparison.html
```
