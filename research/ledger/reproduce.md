# Reproduce the evidence index study

[Findings](README.md) · [Plan](plan.md) · [Prototype](index104.py) · [Recorded requests](cases.json)

## Try the arithmetic component without models

From the repository or extracted package root use Python 3.12. The [demo](live104.py) accepts one JSON object per line with the current document in doc and question in q. Add a boolean reset to start a new session. It prints the inferred labels, numbers, source positions, selected pair and answer. It omits neural lookups. The [two examples](example.jsonl) return 55 and UNKNOWN. This is a research prototype that can give incorrect answers.

~~~sh
C=research/ledger
python "$C/live104.py" <"$C/example.jsonl"
~~~

## Sources and setup

Dheeru Dua, Yizhong Wang, Pradeep Dasigi, Gabriel Stanovsky, Sameer Singh and Matt Gardner. [DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning Over Paragraphs](https://aclanthology.org/N19-1246/), NAACL 2019. Passages by Wikipedia contributors. The [dataset card](https://huggingface.co/datasets/ucinlp/drop/blob/95cda593fae71b60b5b19f82de3fcf3298c1239c/README.md) specifies [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Extracts and adaptations here, including the marked blanks, records and viewer, are distributed under the same licence. The eight workplace scenarios and their edits are fictional.

Base commit c5550a5fa0b800f43f3219036832c7f7d5e896fc plus the [design files](design.sha256) fixed before writing the workplace examples, then the [run files](lock.sha256) fixed before inference. These hashes record local file integrity. They are not independent registration timestamps. We inspected eligible counts for the public sample before choosing the length cap. The [builder](cases104.py) excludes DROP sections recorded in T-102 and T-103 including training, both earlier main trials and both T-103 public supplements. It excludes repeated normalized passage text from those validation sections. It requires 3 to 16 detected integers, a single distinct integer answer absent from them, one matching addition or absolute difference, a comparison or addition cue and at most 240 words and 512 MiniLM tokens. The first six distinct sections by SHA-256 of question ID receive direct Qwen calls. The filter uses the labels. Only the passage and question reach each method. Some numerical programs are coincidental. The results do not represent official DROP scores.

The [original MiniLM reader](https://huggingface.co/deepset/minilm-uncased-squad2/tree/934656cdda79824eabf503ed56e15c01ddbdbe3f) by deepset, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), handles ordinary reading. The [T-103 reader](../quantities/README.md) uses this model plus a learned head with SHA-256 5e500396599a8a2127f91d01a4abc7ec3c539fb5a4b206755c86767673f378a5. The package includes that head under CC BY-SA 4.0. [Qwen3-4B-Instruct-2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) is the Unsloth release. Its SHA-256 is 3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597. Respect upstream terms.

## Implementation and costs

The index keeps parsed records for byte-for-byte unchanged sentence strings within a document session. Every request segments the full current input, rebuilds the word-to-record index and resolves current character offsets. No previous answer is kept. Number detection handles unsigned integers, some currency marks, and treats some years as time qualifiers. Names, units and local attributes are guesses from capitalization, position and separators. Word overlap drives matching. There is no general parser, explicit dimensional analysis or guarantee of matching units.

The question compiler uses a fixed cue list for addition and absolute difference. It chooses two contrasting terms around a connective using position, type and overlap. Other recognized question words become shared constraints. Both sets of matching rows must be unique and distinct. The forced version uses the strict result if available. Otherwise it chooses a distinct ordered pair maximizing shared matches plus three points per label hit, breaking ties by position. The [third rule](removal.md) and blank controls are exploratory. [Repeated timings](bench104.py) alternate method order across document and repetition and time the query function with session memory already constructed but empty at the start of each document. The 24 cycles cover 1,920 arithmetic requests.

The [main run](run104.py) used a shared AMD EPYC 9V74 Linux cloud VM with four CPUs of quota, 16 GiB and no GPU. Four inference threads, one interop thread, one user. Native llama.cpp b8180, 2,048-token context, greedy decoding with a 24-token cap, [short answer prompt](../evidence/engine102.py). The [backend](../reuse/session.cpp) retains only common input prefixes in complete 32-token blocks within the same session, always processing at least the final input token. Each public item starts fresh. The order of document and method pairs is shuffled with seed 10401. Methods share a resident reader and backend. Loading the reader and head took 0.24 s and backend startup plus warmup took 7.51 s. Timed intervals begin with a question and passage in memory and end with an encoded reply. Include tokenization, updates, transfers and failed replies. Exclude startup, harness bookkeeping, display and logging. Occasional development activity and a separate tokenizer check ran on the VM. No power or temperature controls. Single main pass and nearest-rank 90th percentiles.

[Scoring](score104.py) checks source positions, weights identifiers, prompt hashes and lengths, independent prefix comparisons, generated bytes, decisions, arithmetic and timing. Use T-102 normalization for case, articles, punctuation and thousands separators. A capped reply fails. A second score also accepts a complete two-number equation with the specified inputs, operation and result. A grounded calculation for an inspectable reader requires both intended values and the correct operation and answer. We cannot see Qwen's internal choices. The public reference pair is inferred from the numerical screen.

## Replay without model inference

Use a clean Python 3.12 environment. The validation file and vocabulary are needed to reconstruct the inputs. The source archive includes all measured answers. The optional viewer test needs Playwright for Node and Chromium.

~~~sh
set -e
C=research/ledger
D="$C/recorded"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 RAYON_NUM_THREADS=1
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==4.57.3 tokenizers==0.22.1 safetensors==0.8.0 huggingface_hub==0.36.2 duckdb==1.4.2 numpy==2.3.5
mkdir -p base
curl -fLsS https://huggingface.co/deepset/minilm-uncased-squad2/resolve/934656cdda79824eabf503ed56e15c01ddbdbe3f/vocab.txt -o base/vocab.txt
curl -fLsS https://huggingface.co/datasets/ucinlp/drop/resolve/95cda593fae71b60b5b19f82de3fcf3298c1239c/data/validation-00000-of-00001.parquet -o validation.parquet
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for f in design lock removal bench; do sha256sum -c "$C/$f.sha256"; done
python "$C/cases104.py" validation.parquet base >inputs.json
cmp inputs.json "$C/cases.json"
python "$C/check104.py" validation.parquet base "$D"
python "$C/score104.py" "$D" >metrics.json
cmp metrics.json "$C/results.json"
python "$C/view104.py" metrics.json test.html
cmp test.html "$C/lab.html"
# Optional
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" test.html metrics.json "$C/cases.json"
~~~

## New measurements

Keep the same variables. Use Linux, CMake 3.20 or later, GCC with OpenMP and the [b8180 Linux x64 release](https://github.com/ggml-org/llama.cpp/releases/tag/b8180) for llama-tokenize. Set B to its folder containing the executable and libraries. The package includes the earlier fitted head in D. From Git alone use the original T-103 checkpoint from [that study](../quantities/reproduce.md). New training can differ numerically. The benchmark checks the original file hash. Use a fresh output directory.

~~~sh
python research/roles/net101.py base
bash research/reuse/build.sh
mkdir -p weights
F=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
curl -fLsS "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/$F" -o "weights/$F"
python "$C/run104.py" base weights "$D/head.safetensors" new
python "$C/score104.py" weights "$B" >new/tokens.json
python "$C/bench104.py" new run >new/bench.json
python "$C/removal.py" >new/removal.json
python "$C/score104.py" new >new/results.json
python "$C/view104.py" new/results.json new/lab.html
~~~
