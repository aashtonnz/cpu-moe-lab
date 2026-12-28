# Reproduce the changing evidence study

[Findings](README.md) · [Plan](plan.md) · [Inputs](cases.json) · [Source manifest](lock.sha256)

## Sources and adaptations

Dheeru Dua, Yizhong Wang, Pradeep Dasigi, Gabriel Stanovsky, Sameer Singh and Matt Gardner. [DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning Over Paragraphs](https://aclanthology.org/N19-1246/), NAACL 2019. Passages from Wikipedia contributors. The [dataset card](https://huggingface.co/datasets/ucinlp/drop/blob/95cda593fae71b60b5b19f82de3fcf3298c1239c/README.md) specifies [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The extracts and adapted data in the source, cases, traces and viewer carry that same licence. The [selection script](data102.py) records the dataset revision and SHA-256, passage sections, question positions, changes and aliases. Cases include source question identifiers. Sixteen fictional versions alter or remove a detail. Treat them as test data only.

We inspected the candidate pool before fixing the engine. We then chose eight short validation passages by hand for topic coverage and editable facts. They contain five history or economy passages and three sports passages. Each of the 24 source questions had one distinct reference string among its supplied spans. We retained original wording including spelling errors. The numerical turn was chosen to go beyond copying. The same target question appears on three different inputs. The score uses the locked forms, case folding, article removal, numeric comma removal and punctuation handling in data102.py. It is specific to this experiment. Do not compare it with official DROP metrics.

Use the original [deepset MiniLM question answering model](https://huggingface.co/deepset/minilm-uncased-squad2/tree/934656cdda79824eabf503ed56e15c01ddbdbe3f) by deepset, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), without further training. [Model loading](../roles/net101.py) checks file hashes. The [comparison model](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) is Qwen3-4B-Instruct-2507, Unsloth Q4_K_M. Its file SHA-256 is 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597. Respect the upstream terms. Full weights and the full validation dataset are separate downloads.

## Recorded run

Base commit 66450fa30753e9fbd94afc7401b4c39d14eec248 plus the files in lock.sha256. Linux x86-64 cloud VM, AMD EPYC 9V74, four CPU threads, 16 GiB, no GPU. Python 3.12.14, llama.cpp b8180 native build. The [session process](../reuse/session.cpp) uses a 2,048-token context, 32-token input blocks and up to 24 greedy output tokens. Each call keeps only complete common blocks from the last prompt in the same session, excluding at least the last input token. Generated positions are discarded. The [engine](engine102.py) uses the same instruction and [chat format](../writers/launch98.py) for both Qwen paths.

MiniLM picks the best start plus end score over up to 16 contiguous word pieces, including the separate option of position zero for UNKNOWN. Its margin is the gap to the runner-up. The combined system reads the full passage first, then batches unseen sentence checks. Only an exact sentence and question match within a session permits reuse. Deleted sentences are evicted. No complete reply is cached.

[Run order](run102.py) uses seed 10201 for 24 shuffled combinations of document and method, with turns in order. Each method sees an unrelated warmup. One timed pass. Reading and verifying the reader took 0.242 s, starting the backend and warming all paths took another 7.815 s. Measured times begin with a question and document in memory. They include preprocessing, reader work where used, routing, transfers to the resident process, generation, parsing and encoding the reply. They exclude startup, test harness bookkeeping, trace writes and display. The 90th percentile is nearest rank. The shared machine had occasional concurrent development activity and no power or cooling controls.

The archive contains meta.json, trace.jsonl, independent input tokens in tokens.json and backend logs. [Replay](score102.py) checks input hashes, order, every prefix length, answer bytes, source spans, evidence reuse and decisions. Two supplementary runs have their own source hashes. [Memory](memory102.py) alternates the order of fresh and reused evidence for two cycles with seed 10202 and generation disabled. [Reset](reset102.py) gives every withdrawal its own empty context. Paired counts and alternate scoring are exploratory.

## Rescore the archive or repository

Run from the repository or extracted package root with Python 3.12 in a fresh environment. The first data command downloads the pinned validation file if absent. To work offline, supply that file at validation.parquet. The [recorded traces](recorded) are included with the code. The package also includes backend logs and a file manifest.

~~~sh
set -e
C=research/evidence
D="$C/recorded"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 RAYON_NUM_THREADS=1
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==4.57.3 tokenizers==0.22.1 safetensors==0.8.0 huggingface_hub==0.36.2 duckdb==1.4.2 numpy==2.3.5
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for name in lock memory reset; do sha256sum -c "$C/$name.sha256"; done
python "$C/data102.py" validation.parquet >inputs.json
cmp inputs.json "$C/cases.json"
python "$C/score102.py" "$D" >metrics.json
cmp metrics.json "$C/results.json"
for name in memory reset; do
    python "$C/${name}102.py" "$D" >"$name.json"
    cmp "$name.json" "$C/$name.json"
done
for name in paired sensitivity; do
    python "$C/${name}102.py" metrics.json >"$name.json"
    cmp "$name.json" "$C/$name.json"
done
python "$C/checks102.py" "$D" validation.parquet
python "$C/view102.py" metrics.json test.html
cmp test.html "$C/lab.html"
~~~

The optional viewer test needs Playwright for Node and Chromium. Run `CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" test.html metrics.json "$C/cases.json"`. It checks 120 replies at each of three widths.

## Run inference again

Use the same environment and variables. Install GCC with OpenMP and CMake 3.20 or later on Linux. Set B to the extracted directory containing llama-tokenize and shared libraries from the [b8180 Linux x64 release](https://github.com/ggml-org/llama.cpp/releases/tag/b8180). Use an unused output directory. Replies and timings may vary with hardware and builds.

~~~sh
python research/roles/net101.py base
bash research/reuse/build.sh
mkdir -p weights
F=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
curl -fLsS "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/$F" -o "weights/$F"
python "$C/run102.py" base weights new
python "$C/score102.py" weights "$B" >new/tokens.json
python "$C/memory102.py" base new >new/memory.json
python "$C/reset102.py" weights new >new/reset.json
python "$C/score102.py" new >new/results.json
python "$C/paired102.py" new/results.json >new/paired.json
python "$C/view102.py" new/results.json new/lab.html
~~~
