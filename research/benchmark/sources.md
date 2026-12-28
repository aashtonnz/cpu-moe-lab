# Reproducing v1

All hashes are lowercase SHA-256. Verify source files as raw bytes before parsing. For text fields hash the decoded string as UTF-8 with no extra newline or normalization. Stop on any mismatch. Upstream branches can move. Respect upstream terms and keep references apart from model inputs.

## Public cases

| Source and original paper | Lookup and hashed field | File digest |
|---|---|---|
| [SQuAD 2.0 dev](https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v2.0.json) · [Rajpurkar et al.](https://arxiv.org/abs/1806.03822) | squad2 · qa.id, parent context | `80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8` |
| [GSM8K test](https://raw.githubusercontent.com/openai/grade-school-math/master/grade_school_math/data/test.jsonl) · [Cobbe et al.](https://arxiv.org/abs/2110.14168) | gsm8k · zero-based line, question | `3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14` |
| [IFEval](https://raw.githubusercontent.com/google-research/google-research/master/instruction_following_eval/data/input_data.jsonl) · [Zhou et al.](https://arxiv.org/abs/2311.07911) | ifeval · decimal key, prompt | `67ffeee0fcb87c317c5b08a2de85557b4a7e96ada6178aa645b4954fe4b53d49` |

[public.csv](public.csv) specifies the selection. Rank ascending by the digest of `cpu-qa-v1/{dataset}/{source_id}` within each set. Skip duplicate texts. Take 50 SQuAD is_impossible=true first, then 50 false, without reusing a passage across those groups. Exclude [prior text hashes](prior_context_hashes.txt) from the reader pilot, including its 96 real passages. Articles may recur. Take 100 GSM8K and 100 IFEval after excluding IFEval prompts containing the substring http in any case. Sort the union ascending by the digest of `order-v1/{dataset}/{source_id}`.

Use [Google Research's IFEval](https://github.com/google-research/google-research/tree/master/instruction_following_eval) with source kwargs and instruction IDs unchanged. Call evaluation_lib.test_instruction_following_strict and take follow_all_instructions. Freeze Python dependencies, language resources and random seeds across comparisons. Record those versions with the run. File hashes follow.

```text
35decc06000718487f44d7deafa6d3f48a8ec0886281edf40162c0265b7d248c  evaluation_lib.py
e6df07a04d25a0e7134933ba2400c26e0129a243e449c88df55043e583fc4b4a  evaluation_main.py
60e086f5342a03ce8e18b64bbcccf86308f523c08aa826707a562150a52f3edf  instructions.py
ec92d72c264f6d906978613085db262356174300370a3fffe6fefd5969ce9cfc  instructions_registry.py
a73797261eee5bf447e279d82a2b700b1bdd3cb1193412dbab1270a85832bc6b  instructions_util.py
```

## Shared token unit and speed prompts

Use [Qwen3-30B-A3B-Instruct-2507 tokenizer.json](https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507/resolve/0d7cf23991f47feeb3a57ecb4c9cee8ea4a17bfe/tokenizer.json) with file digest `aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4`. The fixtures were checked with Hugging Face tokenizers 0.21.4. This common ruler makes a change of vocabulary visible. Also record native counts and bytes. Do not include role labels or markup added by the runtime in visible output.

Each [speed.csv](speed.csv) row specifies one user message. The following is a fixture recipe using the loaded tokenizer and a CSV dictionary row. There are no generated answers in the fixtures.

```python
from hashlib import sha256

i = int(row["case"])
topics = ["tulips", "maps", "ceramics", "lamps", "chairs"]
archive = "Archive of unrelated records.\n" + "".join(
    f"Record {i}-{j} covers {topics[j % 5]} in zone {j % 37}.\n"
    for j in range(1, 401)
)
ids = tokenizer.encode(archive, add_special_tokens=False).ids
prompt = (
    tokenizer.decode(ids[:int(row["prefix_tokens"])], skip_special_tokens=False)
    + " X" * int(row["extra"])
    + "\n\nIgnore the archive. Use only this current brief.\n"
    + row["brief"]
    + "\n\nWrite a clear 140 to 170 word notice for the named audience. "
    "Include every fact, explain what readers should do and make the uncertainty clear. "
    "Do not add new facts or repeat points. Return only the notice."
)
assert len(tokenizer.encode(prompt, add_special_tokens=False).ids) == int(row["length"])
assert sha256(prompt.encode("utf-8")).hexdigest() == row["prompt_sha256"]
```

The archive supplies repeatable input length. The brief comes last. This timing task does not measure retrieval from the middle of a long document. The paired cases test short conversation updates. [Lost in the Middle](https://arxiv.org/abs/2307.03172), [MuSiQue](https://arxiv.org/abs/2108.00573) and [LongMemEval](https://arxiv.org/abs/2410.10813) motivate a separate sealed evaluation of position, multiple sources and longer histories.
