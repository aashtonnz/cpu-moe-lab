"""Causal byte model with a fast GRU and an optional less frequent GRU."""
import torch
from torch import nn
from torch.nn import functional as F

WINDOW = 8
EMBED = 16
SLOW = 192
CONTEXT = 48
FAST = 64
PAD = 256


class ByteModel(nn.Module):
    def __init__(self, stride):
        super().__init__()
        if stride not in (0, 1, 8):
            raise ValueError("Use 0 for fast-only, 1 for every byte or 8 for every eighth byte")
        self.stride = stride
        self.embed = nn.Embedding(257, EMBED, padding_idx=PAD)
        self.fast = nn.GRU(EMBED + CONTEXT, FAST, batch_first=True)
        self.head = nn.Linear(FAST, 256)
        if stride:
            self.slow = nn.GRU(WINDOW * EMBED, SLOW, batch_first=True)
            self.project = nn.Linear(SLOW, CONTEXT)

    def forward(self, x):
        # Input at t is the latest observed byte. Predict the byte at t + 1.
        e = self.embed(x)
        if self.stride:
            recent = F.pad(e, (0, 0, WINDOW-1, 0)).unfold(1, WINDOW, self.stride)
            windows = recent.transpose(-1, -2).flatten(2)
            h, _ = self.slow(windows)
            context = self.project(h).repeat_interleave(self.stride, dim=1)[:, :x.size(1)]
        else:
            context = e.new_zeros((*e.shape[:2], CONTEXT))
        h, _ = self.fast(torch.cat([e, context], dim=2))
        return self.head(h)


class WideModel(nn.Module):
    """Single-rate alternative, matching stride 8 within 0.25% in matrix MACs."""
    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(257, EMBED, padding_idx=PAD)
        self.fast = nn.GRU(EMBED, 105, batch_first=True)
        self.head = nn.Linear(105, 256)

    def forward(self, x):
        h, _ = self.fast(self.embed(x))
        return self.head(h)


def make_model(name):
    if name == "wide":
        return WideModel()
    return ByteModel({f"stride{s}": s for s in (0, 1, 8)}[name])
