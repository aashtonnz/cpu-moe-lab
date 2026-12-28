# Reproduce the current facts trial

[Report](README.md) · [Study plan](plan.md) · [Inputs](pairs.json) · [Scoring code](score100.py) · [Review](review.tsv) · [Results](results.json) · [Option order](order.json)

The project started from ac62d74a5791a1cbd9e97b3e91ff7fa15c3be791. A local hash snapshot of the [reader](read100.py), [launcher](run100.py), [backend](choose.cpp) and [build script](build.sh) preceded authoring the cases. One smoke example used Snow Park. The [main manifest](lock.sha256) includes those sources, the plan and the authored inputs before evaluation. During inference, a [separate diagnostic](flip100.py) was added and hashed before execution. The review, analysis and viewer came later. Local hashes provide integrity checks, without an independent preregistration timestamp.

## Environment

AMD EPYC 9V74 cloud VM with four CPUs of quota, 16 GiB of memory and no GPU. Python 3.12.14. GCC, CMake 3.20 or newer and OpenMP. Native llama.cpp b8180 from the project's pinned CMake archive, four threads, 2,048 tokens of context, 256-token prompt batches, one request at a time. ONNX Runtime used four threads within each operation and one across operations. Other development took place on the VM. Power and cooling were uncontrolled. Times can vary substantially.

| Model | Revision |
|---|---|
| [SmolLM2 135M Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c) | 09816acd5d99df7be770d85ea30822623dab342c |
| [LFM2.5 350M QAD Q4_0](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/tree/657e078c94084481950a2d555a941481f715536b) | 657e078c94084481950a2d555a941481f715536b |
| [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | a06e946bb6b655725eafa393f4a9745d460374c9 |
| [MiniLM2 L6 H768 NLI, unsigned 8-bit AVX2](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/tree/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d) | b95119ce93d3e065de6214e38cd4a97b0f2f2c6d |

The backend retains the T-98 three-file interface. Smol loads but receives no requests. The writer uses the unchanged [T-99 learner](../binding/learn99.py) trained from English WebNLG+ via GEM, Castro Ferreira and colleagues (2020), under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). See the [training source and modifications](../binding/reproduce.md). This is a noncommercial research experiment. All trial notes and keys are newly authored fictional examples. The archive omits the model weights and external datasets.

## What each method receives

Each request gives a named subject and two single-word properties in fixed English wording. The reading problem is to identify their current values, not to infer the user's intent or choose the properties. The request parser requires that exact grammar. Direct controls receive the same question and note with instructions for a written reply. They can write arbitrary words. The selection methods use a simple capitalisation rule to find possible values in the note. It removes a small list of sentence openers, skips the requested subject, collapses repeated names and retains up to nine in order of appearance. The trace records zero-based start and exclusive end offsets in Python characters. A mention alone does not prove the relationship. The supplied control bypasses extraction and receives the answer key. No live system reads the key.

- **MiniLM** checks one batch of all candidate claims per note. For each property and name, the T-99 writer makes a single English statement. Encode each pair with the entire note first and the statement second. Softmax class 1 is the entailment score. Require the best score to reach 0.80 with a lead of at least 0.15. Otherwise return unknown. These cutoffs are design choices. Scores have no calibration guarantee.
- **Liquid and Qwen selection** see a numbered option list ending the user prompt. Use the standard user and assistant chat markers and Liquid's beginning-of-sequence token. Assign zero to unknown. For the first property, read the model's logits only at the valid digits and choose the highest. Resolve ties in favour of the first option. Feed that digit and a comma together. Repeat the constrained choice for the second property. There is no further generation. This still uses a full model forward pass for the prompt and another for two tokens. The [backend](choose.cpp) records every eligible score. The Python client verifies the response shape and chooses the indices. The final writer uses the selected values in the same way as MiniLM.
- **Direct answers** use the same resident weights, chat markers, memory clearing, and local pipes, with unrestricted greedy decoding to natural termination or 96 decisions. The prompt asks for one or two sentences, including any unknown. Native token IDs, cumulative byte counts and elapsed times appear in the raw trace.
- **Reversed list** repeats both digit readers with the nonzero choices in reverse order. The text, question, decoding rule and unknown index stay unchanged. Compare selected strings and both-field accuracy without regrading prose. This diagnostic does not enter the original scores or timing.

Each main method runs one warmup and then one request per note in a common shuffle with seed 10001. Reversal uses seed 10002. Exclude setup, file I/O for logging, review and display. The request clock begins with an in-memory question and note. Direct time includes prompt assembly, tokenisation, streaming through the local pipe and receipt of the terminal line. Selection time includes parsing, finding candidates, all scoring, converting choices into facts, writing and encoding the result. Neural choices include two-way pipe communication. MiniLM runs in the client. The supplied control includes parsing the question and writing only. All failures contribute to elapsed time. Accepted replies per minute is 60 times the number of passes divided by total seconds. No throughput number here can certify sustained delivery.

## Replay from the extracted package

Use Python 3.12 from the archive root. A repository checkout has code, answers and aggregate measurements. The downloadable archive adds raw traces, run metadata and checksums. The following downloads the hash-checked training and test files used by T-99. Only the training split is read for the writer.

```sh
C=research/current
D=stage2-runs/current
sha256sum -c SHA256SUMS
sha256sum -c "$C/lock.sha256"
sha256sum -c "$C/flip.sha256"
python -m pip install numpy==2.3.5 tokenizers==0.22.1 onnxruntime==1.23.2
python research/binding/data99.py web99
python "$C/score100.py" "$D" > masked.txt
python "$C/score100.py" web99 "$D" > recount.json
cmp recount.json "$C/results.json"
python "$C/order100.py" "$D" > order.json
cmp order.json "$C/order.json"
python "$C/checks100.py" web99 "$D"
python "$C/view100.py" recount.json order.json replay.html
cmp replay.html "$C/lab.html"
# Optional with Playwright, Chromium and Node
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

## Run fresh inference

Install the dependencies and prepare web99 as above. Check the applicable model terms and have room for at least 3 GB of weights plus build and dataset storage. Start with a new output directory.

```sh
C=research/current
python "$C/read100.py" nli
bash "$C/build.sh"
PYTHONPATH=research/writers python - <<'PY'
from launch98 import Path,MODELS,sha
import subprocess
folder=Path('weights')
folder.mkdir(exist_ok=True)
for repo,revision,name,digest in MODELS.values():
    p=folder/name
    if not p.exists():
        subprocess.run(['curl','-fsSL','--retry','2',f'https://huggingface.co/{repo}/resolve/{revision}/{name}','-o',p],check=True)
    assert sha(p)==digest
PY
python "$C/run100.py" web99 nli weights fresh-run
python "$C/flip100.py" weights fresh-run
python "$C/score100.py" fresh-run > masked.txt
```

Read the masked output before opening the traces. Grade each distinct key once following the [plan](plan.md). Write three tab-separated fields per response in a working copy of review.tsv with the key, code and a brief reason. Use + for a pass or combine O for missing information, X for unsupported or incorrect claims, P for unsuitable prose. Score and build the viewer as above with the new directory. Different machines can change selections, text and timing. Exact comparisons and archived tests apply to the original run only.
