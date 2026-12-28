# Reproducing Trial 109

[Main report](README.md) · [Pre-run design](plan.md) · [Policies and cases](policies.json) · [Reference decisions](reference109.py) · [Second model](reference.md) · [Learning simulation](adapt.md) · [Answer bias](bias.md)

## Recorded data

The experiment uses Linux x86-64, Python 3.12.14 and one AMD EPYC 9V74 cloud instance with a four-CPU quota, 16 GiB RAM and no GPU. Run commands below from the repository or archive root. Leave Python assertions enabled. No large model files are needed to replay the evidence.

| Model | Environment and load time | Exact token IDs, prompts by hash, scores and times | Scores and disagreements |
|---|---|---|---|
| Qwen3 4B Instruct 2507 Q4_K_M | [Metadata](recorded/small/meta.json) | [Events](recorded/small/events.jsonl) | [Results](recorded/small/results.json) |
| Qwen3 30B A3B Instruct 2507 IQ3_XS | [Metadata](recorded/large/meta.json) | [Events](recorded/large/events.jsonl) | [Results](recorded/large/results.json) |

Each event stores a zero-based policy, version and case index, its answer and end-to-end nanoseconds. A model call records the full prompt IDs, retained prefix length, generated IDs including the stop for expressions, reply bytes in hexadecimal, label logits and unrestricted favourite where applicable. The unrestricted favourite is recorded only at the direct answer step. The memory directories contain the actual persisted files. The integer's bit at the binary index ABCDE gives the answer on that complete input, with A most significant. A null table means the expression was rejected. No generated text is executed.

The code and plan were hashed before writing the cases. The cases and manually coded reference were then locked together. The follow-up with the larger model and the feedback replay have separate manifests because they were added after observing earlier outputs. These hashes support integrity checks. They cannot establish independent authorship or time of creation.

## Verify and rebuild

The direct and rule results, the browser report and six checks per model need only the Python standard library. The seventh check per model requires the reference tokenizer. The separate feedback analysis uses NumPy. The archive also includes raw runtime logs and its own file manifest.

```sh
set -eu
C=research/policies
D="$C/recorded"
export OPENBLAS_NUM_THREADS=1
if test -f SHA256SUMS; then sha256sum -c SHA256SUMS; fi
for name in design lock reference adapt; do sha256sum -c "$C/$name.sha256"; done
python "$C/score109.py" "$D/small" > small-new.json
cmp small-new.json "$D/small/results.json"
python "$C/large109.py" score "$D/large" > large-new.json
cmp large-new.json "$D/large/results.json"
python "$C/check109.py" "$D/small"
python "$C/check109.py" "$D/large"
python "$C/view109.py" replay.html
cmp replay.html "$C/lab.html"
```

To validate every prompt and response using the separate Qwen tokenizer and check all feedback choices, run the following. The tokenizer must match the digest in the test. The Python checks include precedence, parser rejection, unknown facts, reuse after reinstantiating memory, changes to the policy or model, candidate votes, complete and partial cases and all recorded timings.

```sh
python -m pip install numpy==2.3.5 tokenizers==0.21.4
R=reference.json
curl -fLsS https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json -o "$R"
python "$C/check109.py" "$D/small" "$R"
python "$C/check109.py" "$D/large" "$R"
python "$C/delta109.py" "$D/large" > changes-new.json
cmp changes-new.json "$C/changes.json"
python "$C/bias109.py" "$D" > bias-new.json
cmp bias-new.json "$C/bias.json"
python "$C/adapt109.py" "$D" > feedback-new.json
cmp feedback-new.json "$C/feedback.json"
python "$C/check_adapt109.py"
```

For the optional browser test use Node with Playwright 1.62.1 available on the module path. This checks every combination of edited facts on desktop and all recorded cases on narrow screens, both policies per domain, both models, time controls, feedback controls and offline behaviour.

```sh
CHROMIUM=/usr/bin/chromium node "$C/browser.cjs" replay.html
```

## Run new inference

Use the settings above, GNU C++17 with OpenMP and CMake 3.20 or newer. [The build](../../bench/CMakeLists.txt) fetches the pinned llama.cpp b8180 source and uses CPU-native Release settings. Model files must be downloaded separately under their publishers' terms. The two model files take about 15 GB on disk together. The runner checks each file's SHA-256 before load. Run the two processes successively, using empty output folders.

```sh
S=Qwen3-4B-Instruct-2507-Q4_K_M.gguf
L=Qwen_Qwen3-30B-A3B-Instruct-2507-IQ3_XS.gguf
curl -fLsS "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/$S" -o "$S"
curl -fLsS "https://huggingface.co/bartowski/Qwen_Qwen3-30B-A3B-Instruct-2507-GGUF/resolve/6c6e8692f43e4ca663f7ece8229a1361090d3a4c/$L" -o "$L"
bash "$C/build.sh"
N=new-109
mkdir "$N" "$N/small" "$N/large"
python "$C/run109.py" "$S" "$N/small"
python "$C/score109.py" "$N/small" > "$N/small/results.json"
python "$C/large109.py" run "$L" "$N/large"
python "$C/large109.py" score "$N/large" > "$N/large/results.json"
python "$C/check109.py" "$N/small" "$R"
python "$C/check109.py" "$N/large" "$R"
python "$C/adapt109.py" "$N" > "$N/feedback.json"
python "$C/bias109.py" "$N" > "$N/bias.json"
```

The optional delta109.py audit is specific to the original 30B outputs. It checks that the original versions were fully correct before attributing errors to extra changes.

The [runner](run109.py) uses seed 10901 and the same [prompt functions](rule109.py) for both models. Qwen's user and assistant markers are included with no system message or examples. Context is 2,048 tokens and the input batch is at most 256 tokens. The [CPU process](decide.cpp) uses only public llama.cpp calls. Reuse is limited to identical leading input IDs. The previous output is always discarded from the model context. A new topic or method clears all state except the separate rule files. The local directory must be trusted. The study does not evaluate hostile policy text or concurrent writers. Repeats may differ in timing, binary digest, memory key, scores and text. The base ID in the results refers to the parent commit of this experiment.
