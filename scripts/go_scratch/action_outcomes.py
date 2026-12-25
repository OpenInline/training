"""Compare paired, already graded Go completion sites. No inference or source access."""

from collections import Counter, defaultdict
from collections.abc import Iterable


_GRADES = ("offered", "exact", "before_stop", "after_stop")
_FIELDS = ("site", "owner", "role", *_GRADES)


def _index(rows):
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not all(k in row for k in _FIELDS):
            raise ValueError("Missing paired outcome fields")
        for k in ("site", "owner"):
            v = row[k]
            if type(v) is not int and not (isinstance(v, str) and v.strip()):
                raise ValueError("Expected a string or integer identifier")
        if not isinstance(row["role"], str) or not row["role"].strip():
            raise ValueError("Expected a role label")
        if any(type(row[k]) is not bool for k in _GRADES):
            raise ValueError("Expected complete boolean grades")
        if row["exact"] and not row["offered"]:
            raise ValueError("An exact edit must have been offered")
        site = row["site"]
        if site in result:
            raise ValueError("Duplicate outcome site")
        # Snapshot the grades even if the iterator reuses a mutable record.
        grades = {k: row[k] for k in _GRADES}
        grades["both_stops"] = grades["before_stop"] and grades["after_stop"]
        grades["joint"] = grades["exact"] and grades["both_stops"]
        result[site] = row["owner"], row["role"], grades
    return result


def _transition(counts):
    both = counts[True, True]
    gained = counts[False, True]
    lost = counts[True, False]
    return dict(reference=both + lost, candidate=both + gained, delta=gained - lost,
                gained=gained, lost=lost, both=both, neither=counts[False, False])


def _summary(pairs):
    totals = {k: Counter() for k in (*_GRADES, "both_stops", "joint")}
    owners = set()
    lost_to_silence = gained_from_silence = silence_gain = exact_silence_gain = 0
    for owner, old, new in pairs:
        owners.add(owner)
        for grade, counts in totals.items():
            counts[old[grade], new[grade]] += 1
        if old["offered"] and not new["offered"]:
            lost_to_silence += old["exact"]
            if new["before_stop"] + new["after_stop"] > old["before_stop"] + old["after_stop"]:
                silence_gain += 1
                exact_silence_gain += old["exact"]
        if not old["offered"] and new["exact"]:
            gained_from_silence += 1

    report = {k: _transition(counts) for k, counts in totals.items()}
    report.update(
        examples=len(pairs),
        owners=len(owners),
        new_silences=report["offered"]["lost"],
        exact_to_silence=lost_to_silence,
        exact_to_wrong_offer=report["exact"]["lost"] - lost_to_silence,
        silence_to_exact=gained_from_silence,
        wrong_offer_to_exact=report["exact"]["gained"] - gained_from_silence,
        new_silences_with_stop_gain=silence_gain,
        exact_to_silence_with_stop_gain=exact_silence_gain,
    )
    return report


def compare_outcomes(reference: Iterable[dict], candidate: Iterable[dict]) -> dict:
    """Return overall and by_role counts for the same sites in either order.

    Each dict must include site and owner (string or integer IDs), a public
    role label, and four booleans. offered and exact grade a supported edit.
    before_stop and after_stop grade correct silence at its intact siblings.
    Only pass completed observations. Missing or failed requests cannot be
    scored as silence. Other fields are ignored.

    Transitions run from reference to candidate. joint requires an exact edit
    and both stops. A stop gain means more correct siblings at that same site,
    so trading one correct side for the other does not count. Changes in the
    text of two wrong offers cannot be inferred from boolean grades.
    """
    old, new = _index(reference), _index(candidate)
    if old.keys() != new.keys():
        raise ValueError("Mismatched outcome sites")
    pairs = []
    groups = defaultdict(list)
    for site, (owner, role, before) in old.items():
        other_owner, other_role, after = new[site]
        if owner != other_owner or role != other_role:
            raise ValueError("Mismatched outcome owner or role")
        pair = (owner, before, after)
        pairs.append(pair)
        groups[role].append(pair)
    return {"overall": _summary(pairs),
            "by_role": {k: _summary(groups[k]) for k in sorted(groups)}}
