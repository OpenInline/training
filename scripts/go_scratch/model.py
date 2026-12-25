"""Go-50 dense causal decoders. Parameter names follow the Llama export layout."""
from dataclasses import dataclass
from math import sqrt

import torch
from torch import nn
from torch.nn import functional as F


@dataclass(frozen=True)
class Shape:
    layers: int
    width: int
    heads: int
    ff: int
    vocab: int = 16384
    context: int = 2048

    @property
    def parameters(self):
        d = self.width
        return self.vocab * d + self.layers * (4*d*d + 3*d*self.ff + 2*d) + d


SHAPES = {"A": Shape(24, 384, 6, 1024), "B": Shape(12, 512, 8, 1536)}
PAD = 4
EOS = 0
EPS = 1e-5
THETA = 10000.0


class Norm(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(width))

    def forward(self, x):
        y = x.float()
        return self.weight * (y * torch.rsqrt(y.square().mean(-1, keepdim=True) + EPS)).to(x.dtype)


def rotate(x, cos, sin):
    first, second = x.chunk(2, dim=-1)
    return (x * cos.to(x.dtype) +
            torch.cat((-second, first), dim=-1) * sin.to(x.dtype))


class Attention(nn.Module):
    def __init__(self, shape):
        super().__init__()
        d = shape.width
        self.heads = shape.heads
        self.q_proj = nn.Linear(d, d, bias=False)
        self.k_proj = nn.Linear(d, d, bias=False)
        self.v_proj = nn.Linear(d, d, bias=False)
        self.o_proj = nn.Linear(d, d, bias=False)

    def forward(self, x, cos, sin):
        batch, length, width = x.shape

        def heads(projection):
            return projection(x).view(batch, length, self.heads, -1).transpose(1, 2)

        q = rotate(heads(self.q_proj), cos, sin)
        k = rotate(heads(self.k_proj), cos, sin)
        attended = F.scaled_dot_product_attention(q, k, heads(self.v_proj), is_causal=True)
        return self.o_proj(attended.transpose(1, 2).reshape(batch, length, width))


class MLP(nn.Module):
    def __init__(self, shape):
        super().__init__()
        self.gate_proj = nn.Linear(shape.width, shape.ff, bias=False)
        self.up_proj = nn.Linear(shape.width, shape.ff, bias=False)
        self.down_proj = nn.Linear(shape.ff, shape.width, bias=False)

    def forward(self, x):
        return self.down_proj(F.silu(self.gate_proj(x)) * self.up_proj(x))


class Block(nn.Module):
    def __init__(self, shape):
        super().__init__()
        self.input_layernorm = Norm(shape.width)
        self.post_attention_layernorm = Norm(shape.width)
        self.self_attn = Attention(shape)
        self.mlp = MLP(shape)

    def forward(self, x, cos, sin):
        x = x + self.self_attn(self.input_layernorm(x), cos, sin)
        return x + self.mlp(self.post_attention_layernorm(x))


class Decoder(nn.Module):
    """One independent sequence per row. Right padding never precedes a live target."""
    def __init__(self, shape):
        super().__init__()
        self.shape = shape
        if shape.width % (2 * shape.heads):
            raise ValueError("need an even rotary head dimension")
        self.embed_tokens = nn.Embedding(shape.vocab, shape.width)
        self.layers = nn.ModuleList(Block(shape) for _ in range(shape.layers))
        self.norm = Norm(shape.width)
        head = shape.width // shape.heads
        angles = torch.outer(torch.arange(shape.context, dtype=torch.float32),
                             THETA ** (-torch.arange(0, head, 2).float() / head))
        self.register_buffer("cos", angles.cos().repeat(1, 2), persistent=False)
        self.register_buffer("sin", angles.sin().repeat(1, 2), persistent=False)
        for name, p in self.named_parameters():
            if p.ndim == 2:
                scale = sqrt(2 * shape.layers) if name.endswith(("o_proj.weight", "down_proj.weight")) else 1
                nn.init.normal_(p, std=0.02 / scale)
        if sum(p.numel() for p in self.parameters()) != shape.parameters:
            raise RuntimeError("parameter count mismatch")

    def forward(self, ids):
        length = ids.size(1)
        if not 0 < length <= self.shape.context:
            raise ValueError("invalid context length")
        x = self.embed_tokens(ids)
        for layer in self.layers:
            x = layer(x, self.cos[:length], self.sin[:length])
        return F.linear(self.norm(x), self.embed_tokens.weight)


def initialize(shape, seed=1702):
    """Initialize on CPU. Do not consume any global CUDA generators."""
    with torch.device("cpu"), torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        return Decoder(shape)
