# Reproduce the calculation study

[Findings](README.md) · [Main plan](plan.md) · [Broad sample](transfer.md) · [Operation control](switch.md)

## Sources

Dheeru Dua, Yizhong Wang, Pradeep Dasigi, Gabriel Stanovsky, Sameer Singh and Matt Gardner. [DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning Over Paragraphs](https://aclanthology.org/N19-1246/), NAACL 2019. Passages by Wikipedia contributors. The [dataset card](https://huggingface.co/datasets/ucinlp/drop/blob/95cda593fae71b60b5b19f82de3fcf3298c1239c/README.md) specifies [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). We distribute the data extracts and adaptations in this study, including those in code, records and HTML, under the same licence. Training data includes artificial withdrawals. The package includes the fitted head under CC BY-SA 4.0. Base weights and full data are separate downloads.

The [input builder](cases.py) selects six DROP validation passages with unique numerical solutions, varied topics and suitable distractors. The six arithmetic and five of the six lookup questions come from DROP. We added a question about death registration. The other four documents and their questions are invented here. Each of the ten documents has three fictional revisions, all made from the original. Some withdrawals change the surrounding wording to remain grammatical. The question IDs and acceptable forms are in [cases.json](cases.json). Two proposed number edits were changed before inference to avoid making the answer available by copying. We inspected the public candidate pool. These public passages could have appeared in pretraining. These results use a custom exact score, separate from the official DROP benchmark.

The frozen base encoder and original question answering layer are from [deepset/minilm-uncased-squad2](https://huggingface.co/deepset/minilm-uncased-squad2/tree/934656cdda79824eabf503ed56e15c01ddbdbe3f) by deepset, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). File checks are in [net101.py](../roles/net101.py). The development reference is [Unsloth Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9). Its SHA-256 is 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597. Respect each upstream model’s terms.

## What the reader learned

[Training selection](trainset.py) uses DROP train exclusively. Limit to 145 passage words, 34 question words, a single distinct answer and 3 to 16 detected integers. A hand-written list of cue words helps choose training questions. For numerical questions require an answer absent from the detected numbers and one to five possible operations yielding it, all of the same type. This gives a derived operation label. It does not establish the intended reasoning. A question about counts can have a coincidental arithmetic match. Copy examples use a unique occurrence of the label string. To make negative examples we remove one of the inferred inputs in problems with only one numerical solution and replace it with one of four explicit markers. Such edits may be unnatural or leave an alternative way to answer. These signals are weak.

[Fitting](fit.py) used seed 10301. We selected 760 differences, 225 sums, 600 copies and 320 artificial missing cases. Of the 985 arithmetic examples, 286 had multiple compatible number pairs. We used a frozen encoder with batches of 12 in length order to store features. We trained only the 116,454 new parameters with AdamW at 0.002, gradient norm clipped to 1, random batches of 48 and 15 epochs. No validation selection. Processing and fitting together took 242 s on the cloud CPU. The training history reports mean loss, action hits and compatible pair hits when given the operation during each training epoch with dropout. It is separate from evaluation.

The [reader](reader.py) processes the question and passage together. One network predicts a distribution over copy, unknown, absolute difference and sum from the classification token and mean question representation. Each integer gets a learned projection of its mean contextual vector, start and end scores, position, digit count, rank and a flag for occurrence of its digits in the question. A shared network uses the sum and absolute difference of the two feature vectors plus the task vector to score unordered pairs for each operation. Training minimizes the negative log probability of the derived action and sums probability over compatible pairs conditional on the operation. At inference take the most probable action and, if needed, the best pair for it. Copy uses the original MiniLM answer, including its option to abstain. No calculator is invoked unless selected. The 16-number cap admits at most 120 pairs. The detector handles unsigned integers, skips decimal fractions and can misinterpret scores, dates and markup. No unit, sign, time or entity consistency check is built in.

## Run and measurement

Base commit ce88c59b95b9396516648931b387f06dc24252c4 plus [training sources](fit.sha256) fixed before fitting and [evaluation sources](lock.sha256) fixed before inference. These are local integrity records. The [operation control](switch.sha256) was specified after some early main replies. The equation sensitivity check was motivated by seeing complete equations in direct replies. Neither changed the primary run.

Linux x86-64 AMD EPYC 9V74 cloud VM with four CPU threads of quota and 16 GiB RAM, no GPU. Python 3.12.14, PyTorch with four compute threads and one interop thread. Native llama.cpp b8180 with four threads and 2,048-token context. [Run](run.py) used one shuffled pass over 150 method and question combinations, seed 10302. Qwen uses the [same short-answer prompt](../evidence/engine102.py) as T-102, a cleared context each time, greedy decoding, 32-token input blocks and up to 24 generated tokens. There is no fallback or session memory. The learned reader and standalone extractor each run the encoder independently. A single unrelated warmup per method precedes measurement. Record elapsed time from in-memory request to encoded response, including model processing, parsing, any interprocess transfers and errors. Exclude loading, harness bookkeeping, display and logging. Shared machine with occasional concurrent development activity and no controlled power or cooling. The [metadata](recorded/meta.json) records startup, model and build details.

[Scoring](score.py) verifies trace order, independent prompt lengths, input hashes, answer bytes, source locations, arithmetic, copies and decisions. Normalize case, articles, punctuation and thousands separators via [data102.py](../evidence/data102.py). A capped reply fails. Use nearest rank for slow replies. The broader [check](transfer.py) repeats the standalone extractor and verifies agreement with the copied candidate on every request. Its literal group uses a string containment or detected number test. A possible pair means at least one program yields the label, which need not be the real question’s solution. Its sampling and the [control](switch.py) exclude all training sections, main sections and T-102 documents. The control gives the right operation to the frozen head. Neither supplement contributes to the main counts.

## Replay the measurements

From the repository or extracted archive root, use Python 3.12 in a fresh environment. Download the two pinned Parquet files or provide local copies with those names. Scoring does not require the base models. Source files and public data are verified before use. The optional UI test uses Playwright for Node and Chromium.

~~~sh
set -e
C=research/quantities
D="$C/recorded"
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==4.57.3 tokenizers==0.22.1 safetensors==0.8.0 huggingface_hub==0.36.2 duckdb==1.4.2 numpy==2.3.5
U=https://huggingface.co/datasets/ucinlp/drop/resolve/95cda593fae71b60b5b19f82de3fcf3298c1239c/data
for f in train validation; do
    test -f "$f.parquet" || curl -fLsS "$U/$f-00000-of-00001.parquet" -o "$f.parquet"
done
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for f in fit lock switch census missing; do sha256sum -c "$C/$f.sha256"; done
python "$C/cases.py" validation.parquet >input.json
cmp input.json "$C/cases.json"
python "$C/score.py" "$D" >metrics.json
cmp metrics.json "$C/results.json"
python "$C/check.py" train.parquet validation.parquet "$D"
python "$C/view.py" metrics.json "$C/general.json" test.html
cmp test.html "$C/lab.html"
# Optional
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" test.html metrics.json "$C/cases.json"
~~~

## Fit again and rerun inference

Use the same variables. Install CMake 3.20 or later, GCC and OpenMP on Linux. Set B to the folder containing llama-tokenize and libraries from the [b8180 Linux x64 release](https://github.com/ggml-org/llama.cpp/releases/tag/b8180). The trained file is supplied with the download. To use it instead of retraining, create an empty new directory and copy head.safetensors, fit.json and ids.json there from D, skipping fit.py. Expect variable elapsed time and possible numerical differences on other builds.

~~~sh
python research/roles/net101.py base
bash research/reuse/build.sh
mkdir -p weights
F=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
curl -fLsS "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/$F" -o "weights/$F"
python "$C/fit.py" base train.parquet new
python "$C/run.py" base weights new
python "$C/score.py" weights "$B" >new/tokens.json
python "$C/score.py" new >new/results.json
python "$C/sensitivity.py" new/results.json >new/sensitivity.json
python "$C/transfer.py" train.parquet validation.parquet new base >new/general.json
python "$C/switch.py" train.parquet validation.parquet new base >new/switch.json
python "$C/view.py" new/results.json new/general.json new/lab.html
~~~

The [census check](census.py) was selected by reading the question pairs and source excerpts before the operation control ran. Many automatically matched differences are dubious. For example, history_920 asks for a count of names, but two years also yield that number by subtraction. For a cleaner comparison we took 11 documents where both questions compare counts of people, households, families or housing units with direct numerical labels. We excluded mixed-year and approximate counts. The check verifies that each answer is the difference of the two numbers immediately preceding the requested terms in the source. This pattern matching is only an audit of the references. The reader receives no labels. The result is a small, structurally similar subset. To regenerate these counts run `python "$C/census.py" train.parquet validation.parquet new >new/census.json` after switch.py.

The [withdrawal diagnostic](missing.py) was added after seeing all ten missing cases fail. It repeats the 320 artificial missing examples from fitting and replaces the edited number in each original test document with each of the four marker strings used during training. These mechanical replacements can leave awkward sentences. The check counts explicit decisions to abstain and all UNKNOWN responses, including any returned by the original copy mechanism. Rerun with `python "$C/missing.py" train.parquet new base >new/missing.json`. These are explanatory checks only.
