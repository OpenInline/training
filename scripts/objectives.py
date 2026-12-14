"""Optional R4 losses. All terms share the unmodified update token count."""

from dataclasses import dataclass
import json

import torch
from torch.nn import functional as F

from common import check, sha, unique_fields
from decisions import EOS

MODES = ("plain", "weight5", "binary", "rank")


@dataclass(frozen=True)
class Objective:
    mode: str
    unresolved: frozenset
    partners: dict


def make_objective(mode, kinds, rows, pairs=None):
    check(mode in MODES and len(kinds) == len(rows), "Invalid objective or index")
    selected = frozenset(i for i, k in enumerate(kinds) if k in ("missing", "conflict"))
    for i, k in enumerate(kinds):
        check(k in ("answer", "missing", "conflict", "intact"), "Unknown study label")
        check(
            rows[i].target[-1] == EOS and (len(rows[i].target) == 1) == (k != "answer"),
            "Mismatched stop target",
        )
    if mode != "plain":
        check(selected, "No unresolved training rows")
    if mode in ("plain", "weight5"):
        check(pairs is None, "Only binary and rank accept pair maps")
        return Objective(mode, selected, {})
    check(isinstance(pairs, list), "Provide a list of training pairs")
    partners = {}
    for item in pairs:
        check(
            isinstance(item, dict) and item.keys() == {"unresolved", "supported"},
            "Invalid training pair",
        )
        i, j = item["unresolved"], item["supported"]
        check(
            type(i) is int
            and type(j) is int
            and i in selected
            and i not in partners
            and 0 <= j < len(rows)
            and kinds[j] == "answer",
            "Invalid pair indices",
        )
        check(rows[i].prompt != rows[j].prompt, "Identical paired prompts")
        partners[i] = j
    check(
        partners.keys() == selected and len(set(partners.values())) == len(selected),
        "Pair each unresolved row with a distinct supported partner",
    )
    return Objective(mode, selected, partners)


def read_objective(mode, folder, inputs, rows, path, pin):
    # Read the labels from the same frozen train bytes as the tokenized rows.
    payload = (folder / "train.jsonl").read_bytes()
    check(sha(payload) == inputs["splits"]["train"]["sha256"], "Changed training data")
    kinds = [
        json.loads(s, object_pairs_hook=unique_fields)["kind"]
        for s in payload.splitlines()
    ]
    pairs = None
    check(bool(path) == bool(pin), "Provide both pair file and digest")
    if path:
        data = path.read_bytes()
        check(sha(data) == pin, "Pair digest mismatch")
        pairs = json.loads(data, object_pairs_hook=unique_fields)
    return make_objective(mode, kinds, rows, pairs)


def terms(logits, mode, eos=EOS):
    """Two last-prompt logits [unresolved, supported]. All non-EOS tokens compete."""
    check(mode in ("binary", "rank") and logits.shape[0] == 2, "Expected a prompt pair")
    other = torch.cat((logits[:, :eos], logits[:, eos + 1 :]), dim=1)
    u, s = logits[:, eos] - torch.logsumexp(other, dim=1)
    continuation = 4 * F.softplus(s)
    ranking = 2 * F.softplus(1 - (u - s)) if mode == "rank" else logits.new_zeros(())
    return continuation, ranking


def auxiliary(model, first, second, mode):
    prompts = [first.prompt, second.prompt]
    width = max(map(len, prompts))
    device = next(model.parameters()).device
    inputs = torch.tensor([p + [0] * (width - len(p)) for p in prompts], device=device)
    positions = torch.tensor(
        [len(prompts[0]) - 1, width + len(prompts[1]) - 1], device=device
    )
    base = model.get_base_model()
    hidden = base.model(input_ids=inputs, use_cache=False).last_hidden_state
    last = hidden.flatten(0, 1).index_select(0, positions)
    return terms(base.lm_head(last).float(), mode, EOS), 2 * width


def offsets(batch, rows, objective):
    start = 0
    for i in batch:
        if i in objective.unresolved:
            yield start
        start += len(rows[i].target)


def backward(model, rows, group, batches, objective, n, project):
    """Accumulate base CE then any paired prompt gradients before one clip and step."""
    base = []
    weight = []
    keep = []
    margin = []
    slots = 0
    for indices, tensors in zip(group, batches, strict=True):
        logits = project(model, tensors)
        loss = F.cross_entropy(logits, tensors[2], reduction="sum")
        base.append(loss.detach() / n)
        if objective.mode != "plain":
            for k in offsets(indices, rows, objective):
                extra = -4 * F.log_softmax(logits[k], dim=0)[EOS]
                weight.append(extra.detach() / n)
                loss = loss + extra
        (loss / n).backward()
    for indices in group:
        for i in indices:
            if i in objective.partners:
                (positive, rank), width = auxiliary(
                    model, rows[i], rows[objective.partners[i]], objective.mode
                )
                ((positive + rank) / n).backward()
                keep.append(positive.detach() / n)
                margin.append(rank.detach() / n)
                slots += width

    def total(xs):
        return sum(torch.stack(xs).cpu().tolist()) if xs else 0.0

    ce, w, c, r = map(total, (base, weight, keep, margin))
    return dict(
        train_loss=ce,
        extra_unresolved=w,
        extra_continue=c,
        extra_rank=r,
        objective_loss=ce + w + c + r,
        auxiliary_pairs=len(keep),
        auxiliary_slots=slots,
        unresolved_rows=sum(i in objective.unresolved for b in group for i in b),
    )
