"""Train on one CPU thread per job with matched seeds and training windows."""
import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path

import torch
from torch.nn import functional as F

from model import make_model

URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"
SHA = "86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed"
STEPS, BATCH, LENGTH = 1500, 32, 64
SEEDS = (17, 41)
STRIDES = (0, 1, 8)
MODELS = ("stride0", "stride1", "stride8", "wide")


def dataset(path):
    raw = path.read_bytes() if path.exists() else urllib.request.urlopen(URL, timeout=60).read()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Unexpected Tiny Shakespeare digest")
    if not path.exists():
        path.write_bytes(raw)
    values = torch.tensor(list(raw), dtype=torch.long)
    a, b = len(raw)*9//10, len(raw)*19//20
    return values[:a], values[a:b], values[b:]


def train(folder, seed, variant):
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    data, _, _ = dataset(folder / "corpus.txt")
    g = torch.Generator().manual_seed(seed+100)
    model = make_model(variant)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    offsets = torch.arange(LENGTH+1)
    losses = []
    start = time.monotonic()
    for step in range(1, STEPS+1):
        index = torch.randint(len(data)-LENGTH, (BATCH, 1), generator=g)
        xy = data[index + offsets]
        logits = model(xy[:, :-1])
        loss = F.cross_entropy(logits.flatten(0, 1), xy[:, 1:].flatten())
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        opt.step()
        if step in (10, 50) or step % 250 == 0:
            losses.append([step, loss.item(), time.monotonic()-start])
            print(seed, variant, *losses[-1], flush=True)
    name = folder / f"seed{seed}_{variant}"
    torch.save(model.state_dict(), name.with_suffix(".pt"))
    name.with_suffix(".json").write_text(json.dumps(dict(seed=seed, variant=variant,
        steps=STEPS, batch=BATCH, length=LENGTH, torch=torch.__version__, train_loss_nats=losses), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("seed", type=int)
    parser.add_argument("variant", choices=MODELS)
    args = parser.parse_args()
    args.folder.mkdir(exist_ok=True, parents=True)
    train(args.folder, args.seed, args.variant)
