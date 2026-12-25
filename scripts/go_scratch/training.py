"""CPU reference for mixed causal and suffix-first updates on small, pretokenized inputs."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from io import BytesIO
import json
import math

import torch
from torch.nn import functional as F
from torch.nn.utils.rnn import pad_sequence

from .model import EOS, PAD, Shape, initialize

PREFIX, SUFFIX, MIDDLE = 1, 2, 3


@dataclass(frozen=True)
class Ordinary:
    """A complete sequence of content IDs. Packing adds its final EOS."""
    tokens: tuple[int, ...]


@dataclass(frozen=True)
class Infill:
    """Content IDs only. An empty answer explicitly trains an immediate stop."""
    prefix: tuple[int, ...]
    suffix: tuple[int, ...]
    answer: tuple[int, ...]

    def prompt(self):
        return (SUFFIX, *self.suffix, PREFIX, *self.prefix, MIDDLE)


@dataclass(frozen=True)
class Update:
    rows: tuple[Ordinary | Infill, ...]
    learning_rate: float
    answer_weight: int = 1


def _encode(row, shape):
    if isinstance(row, Infill):
        parts = row.prefix, row.suffix, row.answer
        if not row.prefix or not row.suffix:
            raise ValueError("infill requires both sides")
    elif isinstance(row, Ordinary):
        parts = (row.tokens,)
        if not row.tokens:
            raise ValueError("empty ordinary sequence")
    else:
        raise TypeError("expected Ordinary or Infill")
    for part in parts:
        if not isinstance(part, tuple) or any(type(i) is not int or not PAD < i < shape.vocab for i in part):
            raise ValueError("expected tuples of in-vocabulary content IDs above PAD")
    sequence = (*row.prompt(), *row.answer, EOS) if isinstance(row, Infill) else (*row.tokens, EOS)
    if len(sequence) > shape.context:
        raise ValueError("serialized sequence exceeds context")
    return sequence


def _validate(update, shape):
    if not isinstance(update, Update) or not isinstance(update.rows, tuple) or not update.rows:
        raise ValueError("an update requires a nonempty tuple of rows")
    if type(update.learning_rate) not in (int, float) or not (
        0 < update.learning_rate < math.inf
    ):
        raise ValueError("learning rate must be finite and positive")
    if type(update.answer_weight) is not int or update.answer_weight < 1:
        raise ValueError("answer weight must be a positive integer")
    return [_encode(row, shape) for row in update.rows]


def pack(update, shape, microbatch):
    """Return CPU (input, target, weight) batches and one denominator for the entire update."""
    if type(microbatch) is not int or microbatch < 1:
        raise ValueError("microbatch must be a positive integer")
    sequences = _validate(update, shape)
    batches = []
    denominator = 0
    for start in range(0, len(sequences), microbatch):
        group = sequences[start:start + microbatch]
        rows = [torch.tensor(s, dtype=torch.long, device="cpu") for s in group]
        batch = pad_sequence(rows, batch_first=True, padding_value=PAD)
        x, y = batch[:, :-1], batch[:, 1:]
        # Drop a shorter row's trailing EOS input only where its next token is padding.
        # Supplied prefix and middle markers stay visible to attention.
        x = x.masked_fill(y == PAD, PAD)
        y = y.masked_fill((y == PREFIX) | (y == MIDDLE), PAD)
        answer = x.eq(MIDDLE).cumsum(dim=1).gt(0) & y.ne(PAD)
        weights = y.ne(PAD).long() + (update.answer_weight - 1) * answer.long()
        denominator += int(weights.sum())
        batches.append((x, y, weights))
    return batches, denominator


def loss_sum(logits, targets, weights):
    """Weighted numerator. Divide each microbatch by the same update denominator."""
    losses = F.cross_entropy(logits.float().flatten(0, 1), targets.flatten(),
                             reduction="none", ignore_index=PAD)
    return (losses * weights.flatten()).sum()


def _optimizer(model):
    decay, fixed = [], []
    for name, p in model.named_parameters():
        group = decay if p.ndim == 2 and name != "embed_tokens.weight" else fixed
        group.append(p)
    return torch.optim.AdamW(
        [{"params": decay, "weight_decay": 0.1}, {"params": fixed, "weight_decay": 0.0}],
        lr=0.0, betas=(0.9, 0.95), eps=1e-8, foreach=False, fused=False,
    )


class Trainer:
    """One deterministic, ordered CPU schedule. No shuffling, dropout or external I/O."""

    def __init__(self, shape: Shape, updates, *, microbatch=2, seed=1702):
        if type(microbatch) is not int or microbatch < 1:
            raise ValueError("microbatch must be a positive integer")
        self.updates = tuple(updates)
        if not self.updates:
            raise ValueError("empty schedule")
        self.microbatch = microbatch
        self.shape = shape
        # Include actual framed IDs, boundaries, weights and rates. Save no examples in checkpoints.
        identity = sha256(json.dumps([1, str(torch.__version__), asdict(shape), seed, microbatch],
                                     sort_keys=True).encode())
        for update in self.updates:
            encoded = _validate(update, shape)
            identity.update(json.dumps([encoded, update.learning_rate, update.answer_weight]).encode())
        self.identity = identity.hexdigest()
        self.model = initialize(shape, seed)
        self.optimizer = _optimizer(self.model)
        self.cursor = 0

    def step(self):
        if self.cursor == len(self.updates):
            raise StopIteration("schedule complete")
        update = self.updates[self.cursor]
        batches, denominator = pack(update, self.shape, self.microbatch)
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        for group in self.optimizer.param_groups:
            group["lr"] = update.learning_rate
        value = 0.0
        for x, y, weights in batches:
            loss = loss_sum(self.model(x), y, weights) / denominator
            if not torch.isfinite(loss):
                raise FloatingPointError("non-finite loss")
            loss.backward()
            value += loss.item()
        norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0, error_if_nonfinite=True,
                                             foreach=False)
        self.optimizer.step()
        self.cursor += 1
        return dict(step=self.cursor, loss=value, grad_norm=float(norm), weight_sum=denominator,
                    targets=sum(int(y.ne(PAD).sum()) for _, y, _ in batches))

    def checkpoint(self):
        """Return an in-memory checkpoint for this schedule and its detached digest."""
        stream = BytesIO()
        torch.save(dict(identity=self.identity, cursor=self.cursor, model=self.model.state_dict(),
                        optimizer=self.optimizer.state_dict()), stream)
        data = stream.getvalue()
        return data, sha256(data).hexdigest()

    def restore(self, data, expected_digest):
        """Only use trusted local snapshots. Verify before loading into a fresh training state."""
        if sha256(data).hexdigest() != expected_digest:
            raise ValueError("checkpoint digest mismatch")
        state = torch.load(BytesIO(data), map_location="cpu", weights_only=True)
        if state["identity"] != self.identity:
            raise ValueError("checkpoint schedule mismatch")
        cursor = state["cursor"]
        if type(cursor) is not int or not 0 <= cursor <= len(self.updates):
            raise ValueError("invalid update cursor")
        model = initialize(self.shape)
        model.load_state_dict(state["model"], strict=True)
        optimizer = _optimizer(model)
        optimizer.load_state_dict(state["optimizer"])
        self.model, self.optimizer, self.cursor = model, optimizer, cursor
