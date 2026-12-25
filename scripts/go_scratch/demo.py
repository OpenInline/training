"""Two CPU updates and one replay on a fictional Go function. No network or file access."""
import json
from hashlib import sha256
from time import perf_counter_ns

import torch

from .model import EOS, PAD, Shape
from .outcome_checks import compare
from .training import Infill, Ordinary, Trainer, Update

# This example uses one ID per byte. The historical Go tokenizer is separate.
OFFSET = PAD + 1
TINY = Shape(2, 32, 4, 64, vocab=OFFSET + 256, context=96)


def encode(text):
    return tuple(b + OFFSET for b in text.encode("utf-8"))


def site(prefix, answer, suffix):
    """Build a gap and two intact controls from the same bytes."""
    if not answer:
        raise ValueError("a demonstration site needs a nonempty answer")
    left, target, right = map(encode, (prefix, answer, suffix))
    return {
        "gap": Infill(left, right, target),
        "before": Infill(left, target + right, ()),
        "after": Infill(left + target, right, ()),
    }


def schedule():
    parts = ("func twice(n int) int { return ", "n + n", " }")
    rows = tuple(site(*parts).values())
    ordinary = Ordinary(encode("".join(parts)))
    return (Update((ordinary, *rows), 0.0006),
            Update((*rows, ordinary), 0.0006, answer_weight=8))


@torch.inference_mode()
def generate(model, prompt, limit=12):
    """Preserve invalid output and token caps as failures, even when no text was returned."""
    if type(limit) is not int or limit < 1 or len(prompt) + limit > model.shape.context:
        raise ValueError("invalid generation budget")
    data = bytearray()
    eos = malformed = False
    for _ in range(limit):
        x = torch.tensor([prompt], dtype=torch.long, device="cpu")
        token = int(model(x)[0, -1].argmax())
        if token == EOS:
            eos = True
            break
        if not OFFSET <= token < OFFSET + 256:
            malformed = True
            break
        data.append(token - OFFSET)
        prompt = (*prompt, token)
    capped = not (eos or malformed)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("utf-8", errors="replace")
        malformed = True
    return dict(text=text, eos=eos, malformed=malformed, cap=capped)


def capture(model):
    """Grade an unseen synthetic site without passing its targets to generation."""
    model.eval()
    rows = []
    for kind, example in site("func inc(n int) int { return ", "n + 1", " }").items():
        prompt = example.prompt()
        start = perf_counter_ns()
        result = generate(model, prompt)
        elapsed_ns = perf_counter_ns() - start
        digest = sha256(b"".join(i.to_bytes(2, "little") for i in prompt)).hexdigest()
        target = bytes(i - OFFSET for i in example.answer).decode("utf-8")
        rows.append(dict(panel="fixture", role="expression", owner=1, site=1,
                         kind=kind, prompt=digest, target=target, elapsed_ns=elapsed_ns,
                         invalid=False, stale=False, **result))
    return rows


def check_replay(expected, actual):
    """Check parameters and all AdamW slots, including the step counters."""
    if expected.cursor != actual.cursor:
        raise RuntimeError("cursor changed on replay")
    torch.testing.assert_close(expected.model.state_dict(), actual.model.state_dict(), rtol=0, atol=0)
    torch.testing.assert_close(expected.optimizer.state_dict(), actual.optimizer.state_dict(), rtol=0, atol=0)


def run():
    trainer = Trainer(TINY, schedule(), microbatch=3)
    before = capture(trainer.model)
    first = trainer.step()
    saved = trainer.checkpoint()
    second = trainer.step()
    replay = Trainer(TINY, schedule(), microbatch=3)
    replay.restore(*saved)
    if replay.step() != second:
        raise RuntimeError("update measurements changed on replay")
    check_replay(trainer, replay)
    comparison = compare(before, capture(replay.model))
    return dict(updates=[first, second], replay_exact=True, grading=comparison["overall"]["metrics"])


if __name__ == "__main__":
    torch.set_num_threads(1)
    print(json.dumps(run(), indent=2, allow_nan=False))
