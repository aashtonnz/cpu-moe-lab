# Reproduce the source-bound writer trial

[Report](README.md) · [Plan](plan.md) · [Frozen files](lock.sha256) · [Fictional edits](edits.json) · [Grading](grade.md) · [Review](review.tsv) · [All answers](results.json)

The starting revision was 031811ca3cad4d599933427fc0e316f95b9ec7ea. The learner, data selection, authored inputs, launcher, study plan and inference sources were hashed before the evaluation. The study design used training examples, counts of topics and relationships and examples of possible learned wording. The operational review guidance, scorer, analysis and viewer came later. The repetition sensitivity and the death date check are exploratory.

## Sources and modifications

This noncommercial experiment uses the English [GEM WebNLG dataset](https://huggingface.co/datasets/GEM/web_nlg/blob/1d41f28b06efb62d39cc83a0c00b231e825720fe/README.md) under [Creative Commons Attribution–NonCommercial 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Credit to Thiago Castro Ferreira, Claire Gardent, Nikolai Ilinykh, Chris van der Lee, Simon Mille, Diego Moussallem and Anastasia Shimorina, *The 2020 Bilingual, Bi-Directional WebNLG+ Shared Task Overview and Evaluation Results*, WebNLG+ 2020, and the GEM maintainers. The adapted public sample remains under CC BY-NC 4.0. No endorsement is implied. The training data would need a separate rights review before any commercial use.

[Data preparation](data99.py) checks both source hashes, replaces underscores in entity names and values with spaces, strips outer double quotes and samples twelve test inputs. The descriptions in the results are new outputs. The archive omits the full datasets. The test references supplied ordering evidence for the separate audit and helped interpret runtime units during grading. They were never passed to a writer or used for fitting.

The fictional pairs contain four role reversals, four changes of value and four withdrawals. A reversal sometimes changes the subject of a connected fact too. Version B applies only the edits in the file. For Film, Scientist and MusicalWork, draw two examples each with two facts and two with three facts, without replacement within each stratum, using Python seed 9901. Require distinct subject-property pairs and short fields without angle brackets or line breaks. Public records can share entities. These topics were absent from the learner's training set. Neural pretraining exposure is unknown.

## Learning and measurement

For a one-fact example, require unique, non-overlapping literal mentions of the subject and object with word boundaries. Replace them with two markers. Keep short constructions containing only allowed letters, spaces, apostrophes, hyphens and markers. Select by distinct supporting entity pairs, then shorter text, then alphabetical order, requiring two pairs. Learn a general construction by replacing an explicit property name and allowing a small vocabulary of function words in the remainder. Count distinct supporting properties. The general-only control removes the property table. Both methods use an explicit rule for nulls.

For two properties of the same subject, count the order of distinct object strings in each description where both occur once and are at least three characters long. Exclude substring pairs. With a and b observations of the two possible orders, score the first property by (a − b)/(a + b + 2) and sum over its competitors. Group by subject frequency, following a connection from the preceding object when possible. Ties preserve source order. The public [audit](audit99.py) compares votes directly with observed order. Literal coverage is a case-insensitive substring check on all non-null endpoints. It cannot establish meaning.

## Hardware and models

One AMD EPYC 9V74 Linux cloud VM, four CPUs of quota, 16 GiB RAM limit, no accelerator. Four inference threads, one sequence, 2,048-token context, 256-token prompt batches, native llama.cpp b8180 from the pinned CMake archive. C++17, GCC and OpenMP. Python 3.12.14 and tokenizers 0.21.4. Light development on this VM. No power or thermal controls. One neural call per case and method.

| Model | Revision |
|---|---|
| [SmolLM2 135M Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/tree/09816acd5d99df7be770d85ea30822623dab342c) | 09816acd5d99df7be770d85ea30822623dab342c |
| [LFM2.5 350M QAD Q4_0](https://huggingface.co/LiquidAI/LFM2.5-350M-GGUF/tree/657e078c94084481950a2d555a941481f715536b) | 657e078c94084481950a2d555a941481f715536b |
| [Qwen3 4B Instruct 2507 Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) | a06e946bb6b655725eafa393f4a9745d460374c9 |

The shared [backend](../writers/write.cpp) loads all three files in about 5.00 s. Smol is unused in this study. Warm up Liquid and Qwen once each, then shuffle the 72 requests with seed 9912. Clear memory for each. Use greedy generation, up to 128 decisions including termination. All finished naturally. Elapsed time starts at the in-memory list of facts before building the prompt and ends on receipt of the stop line. It includes local pipes, tokenisation and streamed output. Exclude load, warmup, logging and display.

Fitting from loaded examples took 0.433 s. With seed 9911 shuffle 108 combinations of task and program on each of 101 passes. Discard the first timing for each. Time through ordering, composing, recording phrase choices and encoding the complete answer to bytes. Assert stable answers and choices. Use each request's median over the remaining 100 passes, then take the median across requests. This is an in-process operation without transport. The program does no natural-language reading. Reference token counts use trimmed neural answers and complete program text. They measure output volume only.

## Replay the archive

Use Python 3.11 or later from the extracted archive root. The Git checkout has the code, aggregate data and all graded answers. The accompanying archive adds the raw run and checksums.

```sh
C=research/binding
D=stage2-runs/binding
sha256sum -c SHA256SUMS
sha256sum -c "$C/lock.sha256"
python -m pip install tokenizers==0.21.4
python "$C/data99.py" web99
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o reference.json
python "$C/score99.py" web99 "$D" reference.json > recount.json
cmp recount.json "$C/results.json"
python "$C/audit99.py" web99 > audit.json
cmp audit.json "$C/coverage.json"
python "$C/sensitivity99.py" recount.json > sensitivity.json
cmp sensitivity.json "$C/sensitivity.json"
python "$C/checks99.py" web99 "$D" reference.json
python "$C/view99.py" recount.json replay.html
cmp replay.html "$C/lab.html"
# Optional with Chromium, Playwright and Node
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html recount.json
```

## Fresh inference

Prepare web99 and reference.json as above. Check the applicable model terms. Allow about 2.83 GB for weights plus build space. Install CMake 3.20 or newer, GCC with OpenMP and curl. Run from the archive or project root.

```sh
C=research/binding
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
python "$C/run99.py" web99 weights new-binding-run
python "$C/score99.py" web99 new-binding-run
```

The last command shows the distinct answers by opaque key without method labels. Have a reviewer follow grade.md before inspecting method identities. In a working copy, supply review.tsv with one tab-separated row per distinct key containing key, verdict and reason. Identical answers share a verdict within a request. Use + for pass or combine O for omission, X for false information and P for unsuitable prose. Score with the reference tokenizer as above. Fresh answers and timing can vary. The sensitivity script matches the original repetition reason verbatim. The archived equality tests apply only to the original run.
