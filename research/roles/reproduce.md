# Reproduce the role reader

[Report](README.md) · [Main plan](plan.md) · [Training](training.json) · [Inputs](pairs.json) · [Grading](review.tsv) · [Results](results.json) · [Follow-up](transfer.md)

Based on 761539143a3c6478dd300cc267fd07854ec56da1. The [training manifest](fit.sha256) was generated after resolving ambiguous synthetic names and before the successful run. The launcher was written before the test notes. The [evaluation manifest](lock.sha256) was generated during training before inference. The [controlled check](shift.sha256) was specified during evaluation. The [routing rule](transfer.sha256) was frozen after scoring the main result and before trying it on T-100. These are local integrity records. They carry no independent registration timestamp.

## Data and licences

- The base model and vocabulary come from [deepset/minilm-uncased-squad2](https://huggingface.co/deepset/minilm-uncased-squad2/tree/934656cdda79824eabf503ed56e15c01ddbdbe3f), trained for SQuAD 2.0 and distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The archive supplies adapter.safetensors under the same licence. It contains the updated highest four encoder layers and new projections. We omitted the frozen layers and original QA output layer. The base model must be downloaded separately. A warning about unused pooler weights during QA model loading is expected.
- The synthetic reader supervision and evaluation passages are original fictional examples. [T-100](../current/README.md) supplies a separate set of authored notes, its direct results and the original grading for identical replies. Both sets were authored within this project. Prior model exposure to similar language is possible.
- The noncommercial [T-99 writer](../binding/reproduce.md) uses English WebNLG+ by Castro Ferreira and colleagues (2020) from GEM under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). It learns constructions from the training split. No WebNLG data was used to fit the reader. The archive excludes external corpora and full checkpoints.

## System and training

Linux x86-64, AMD EPYC 9V74 cloud VM, four CPUs of quota, 16 GiB memory limit, no accelerator. The VM also handled light development work. Power, cooling and load were uncontrolled. Python 3.12.14, PyTorch 2.8.0+cpu, Transformers 4.57.3, tokenizers 0.22.1, safetensors 0.8.0, ONNX Runtime 1.23.2, NumPy 2.3.5. Four PyTorch computation threads and one interop thread. Native llama.cpp b8180 with 4 threads and a 2,048-token context. The reused [backend](../writers/write.cpp) loads three model files. Only Qwen receives generation requests.

| Model | Revision |
|---|---|
| [SmolLM2 135M Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c) | 09816acd5d99df7be770d85ea30822623dab342c |
| [LFM2.5 350M QAD Q4_0](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/tree/657e078c94084481950a2d555a941481f715536b) | 657e078c94084481950a2d555a941481f715536b |
| [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | a06e946bb6b655725eafa393f4a9745d460374c9 |

The [generator](synth101.py) draws two of twelve roles, randomises question order and creates brief notes with changes or missing values. Seeds 10101 and 10102 generate training and validation data respectively. The [network](net101.py) encodes one question paired with one note. Average the final states for the word pieces of each role in the question. Project each role and each token to separate 128-dimensional vectors for start and end. Dot products scaled by the square root of 128 give the two boundary scores. Training uses mean cross-entropy over the four decisions. At inference, take the highest sum over valid contiguous spans of up to 12 word pieces entirely inside the note, or both boundaries on the classification token for unknown. Each role is decoded independently. Duplicate and overlapping spans are possible. Margins in the trace compare the best and second-best spans and have no confidence calibration.

[Training](fit101.py) freezes embeddings and eight lower layers, fits the top four layers at 0.00005 and the projection heads at 0.001 with AdamW, clips the gradient norm at 1 and uses batches of 24. Four epochs, fixed seed 10101. No early stopping. Reruns can differ numerically. The [launcher](run101.py) applies the unmodified model's two QA heads to two separate questions in the same batch for comparison. It uses the same maximum span length and absent option. The position baseline takes the first two multiword candidates from T-100's capitalisation heuristic and pads with unknown. Direct Qwen uses T-100's prompt, greedy generation to a natural stop or 96 decisions, fresh context per request. The supplied control gets the correct record.

The main comparison uses one warmup per method and a common shuffle, seed 10103. Each timing starts with the question and note in memory. Extraction includes parsing, tokenisation, model inference, selecting spans and composing and encoding the final string. Direct time includes assembling the prompt, model processing, local communication and receiving the stop line. Exclude setup, warmups, logging and display. The trained model loaded in 120 ms, the QA model in 73 ms and the writer fitted from disk in 730 ms. The resident generation backend loaded in 5.23 s. Reverse-order tests are separate from primary time.

The [controlled variation](shift101.py) changes role labels, presentation order, question order and explicit uncertainty in repeated patterns with seed 10104. The [live policy](route101.py) shuffles all 32 earlier requests with seed 10105. It checks both role orders, including writing each answer, and pays for direct generation on disagreement. All replies matched prior reviewed text on the same inputs. The [audit](audit101.py) reuses those grades and checks the trace against model prompts. The direct baseline times in this follow-up come from the earlier experiment.

## Replay the recorded run

Use a fresh Python 3.12 environment, from the extracted archive root. The Git checkout has the code, training record, reviewed answers and summaries. The package also has the trained parameters, traces and file checksums.

```sh
C=research/roles
D=stage2-runs/roles
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==4.57.3 tokenizers==0.22.1 safetensors==0.8.0 onnxruntime==1.23.2 numpy==2.3.5
sha256sum -c SHA256SUMS
for f in fit lock shift transfer; do sha256sum -c "$C/$f.sha256"; done
python "$C/net101.py" base
python research/binding/data99.py web99
python "$C/score101.py" "$D" > masked.txt
python "$C/score101.py" web99 "$D" > recount.json
cmp recount.json "$C/results.json"
python "$C/shift101.py" "$D" > shift.json
cmp shift.json "$C/shift.json"
python "$C/audit101.py" web99 "$D" > audit.json
cmp audit.json "$C/audit.json"
python "$C/checks101.py" web99 "$D" base
python "$C/view101.py" recount.json replay.html
cmp replay.html "$C/lab.html"
# Optional with Node, Playwright and Chromium
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

The checks rerun the original and trained readers on each question in both orders. They verify the recorded Qwen inputs and output bytes without generating again. The web99 preparation script downloads both T-99 data files and this trial uses only training.

## Train and evaluate again

Prepare base and web99 as above. Allow at least 3 GB for model downloads, plus dependencies, build space and traces. Install CMake 3.20 or newer, GCC with OpenMP and curl. Check each model's terms. Run from the archive or checkout root. Use a new run directory.

```sh
C=research/roles
bash research/writers/build.sh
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
python "$C/fit101.py" base fresh
python "$C/run101.py" base web99 weights fresh
python "$C/score101.py" fresh > masked.txt
python "$C/shift101.py" base web99 fresh > fresh-shift.json
python "$C/route101.py" base web99 weights fresh
```

Grade the distinct strings in masked.txt before inspecting identities. Follow the [rubric](plan.md) and use a working copy of review.tsv with key, code and reason separated by tabs. Use + for a pass or combine O for omissions, X for false assertions and P for unsuitable prose. For previously unseen follow-up responses, supply extra.tsv in the same directory with zero-based case index, verdict and note. Score as above against the fresh directory. Archive comparison and replay assertions apply only to the original run.
