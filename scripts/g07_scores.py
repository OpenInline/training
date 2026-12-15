"""G07 scoring primitives for already aligned, editor-filtered responses."""

from collections import defaultdict
import random

from common import check
from decisions import EOS


def grade(case, gap, response):
    text = response["visible"]
    trimmed = text.strip()
    visible = bool(trimmed)
    immediate = response["first_token_id"] == EOS
    check(not (immediate and visible), "Visible response after immediate EOS")
    supported = case["answerable"]
    exact = supported and visible and text == case["answer"]
    wrong = supported and visible and not exact
    repeated = len(trimmed) >= 4 and (trimmed in gap["left"] or trimmed in gap["right"])
    return dict(
        case, exact=exact, visible=visible, wrong=wrong, silent=supported and not visible,
        immediate=immediate, wrong_literal_repeat=wrong and repeated,
        passed=exact if supported else immediate,
    )


def paired_natural(reference, candidate):
    """Percentage-point differences, resampling whole owners with replacement."""
    metrics = ("exact", "visible", "wrong")
    owners = defaultdict(lambda: [0, 0, 0, 0])
    seen = set()
    wins = losses = 0
    for a, b in zip(reference, candidate, strict=True):
        check(a["id"] == b["id"] and a["suite"] == b["suite"], "Unmatched cases")
        if a["suite"] != "natural":
            continue
        check(a["cluster"] == b["cluster"] and a["id"] not in seen, "Invalid owner pairing")
        seen.add(a["id"])
        group = owners[a["cluster"]]
        group[0] += 1
        for i, metric in enumerate(metrics, 1):
            group[i] += b[metric] - a[metric]
        wins += int(b["exact"] and not a["exact"])
        losses += int(a["exact"] and not b["exact"])
    check(owners, "Missing natural pairs")

    def rates(sample):
        count, *diffs = map(sum, zip(*sample))
        return [100 * d / count for d in diffs]

    groups = list(owners.values())
    point = rates(groups)
    rng = random.Random(702)
    samples = [rates(rng.choices(groups, k=len(groups))) for _ in range(10000)]
    result = dict(wins=wins, losses=losses, owners=len(groups))
    for i, metric in enumerate(metrics):
        values = sorted(s[i] for s in samples)
        result[metric] = dict(pp=point[i], lo95=values[249], hi95=values[9749])
    return result
