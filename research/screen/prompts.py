"""Build a fixed subset of the public v1 protocol, without passing keys to the model."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "benchmark"


def read(name):
    return [json.loads(s) for s in (ROOT / (name + ".jsonl")).read_text().splitlines()]


def render(turns, template):
    if template not in ("lfm", "small", "large"):
        raise ValueError("Unknown template")
    prompt = "<|startoftext|>" if template == "lfm" else ""
    for i, text in enumerate(turns):
        if i:
            prompt += "OK<|im_end|>\n"
        prompt += f"<|im_start|>user\n{text}<|im_end|>\n<|im_start|>assistant\n"
    if template == "small":
        prompt += "<think>\n\n</think>\n\n"
    return prompt


def subset():
    ids = {q["id"] for q in read("rubric") if not q["pair"].startswith("W")}
    cases = [(q["id"], q["turns"]) for q in read("questions") if q["id"] in ids]
    if len(ids) != 60 or len(cases) != 60:
        raise ValueError("Unexpected v1 cases")
    return cases


def write(cases, template, stream):
    for key, turns in [("warm", ["Return only the word READY."]), *cases]:
        prompt = render(turns, template).encode()
        stream.write(f"{key} {len(prompt)}\n".encode() + prompt)


if __name__ == "__main__":
    write(subset(), sys.argv[1], sys.stdout.buffer)
