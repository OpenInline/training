"""Fictional Markdown editing tasks with independently authored checks and outcomes."""

import csv
import random
import re
from pathlib import Path

from .actions import decide, finding
from .authored import MONTHS, NAMES, cap, make, scenario_bank

with Path(__file__).with_name("observations.tsv").open() as f:
    OBS = {k: (test, result) for k, test, result in csv.reader(f, delimiter="\t")}

# Each description and question refer to the same role using different wording.
ROLES = {
    "docs": [
        [
            ("Input", "load the original"),
            ("Preview", "inspect the proposed changes"),
            ("Archive", "recover the last saved copy"),
        ],
        [
            ("Offline", "work without a connection"),
            ("Shared", "make the result visible to the team"),
            ("Private", "keep the result to yourself"),
        ],
        [
            ("Audit", "trace an earlier edit"),
            ("Draft", "continue an unfinished edit"),
            ("Export", "send a copy to another tool"),
        ],
    ],
    "notes": [
        [
            ("Facilitator", "lead the discussion"),
            ("Recorder", "take minutes"),
            ("Timekeeper", "keep the meeting on schedule"),
        ],
        [
            ("First draft", "write the initial version"),
            ("Sign-off", "give final approval"),
            ("Distribution", "send the approved version around"),
        ],
        [
            ("Reproduction", "confirm the original problem"),
            ("Implementation", "make the change"),
            ("Verification", "check the fix once it lands"),
        ],
    ],
    "reports": [
        [
            ("Pending", "are still awaiting a decision"),
            ("Excluded", "fell outside the study"),
            ("Accepted", "passed the review"),
        ],
        [
            ("Incomplete", "had missing fields"),
            ("Duplicate", "appeared more than once"),
            ("Late", "arrived after the deadline"),
        ],
        [
            ("Manual", "needed a human check"),
            ("Automatic", "were processed without intervention"),
            ("Deferred", "were moved to the next cycle"),
        ],
    ],
}
OTHER = {
    "docs": [
        ("Stable", "run the supported release"),
        ("Beta", "try the upcoming changes"),
        ("Legacy", "reproduce the old behavior"),
    ],
    "notes": [
        ("Venue", "book the room"),
        ("Catering", "arrange lunch"),
        ("Invitations", "contact the guests"),
    ],
    "reports": [
        ("Early", "arrived ahead of schedule"),
        ("On time", "met the scheduled time exactly"),
        ("Delayed", "missed the scheduled time"),
    ],
}


def choose(rng, domain, val, topic, things, issue, action, item, test, result):
    roles = OTHER[domain] if val else rng.choice(ROLES[domain])
    if domain == "notes":
        values = [
            f"{v} {rng.choice(['Park', 'Chen', 'Lee', 'Wells', 'King', 'Stone', 'Moss', 'Gray', 'Long', 'Reed', 'Cole', 'Patel', 'Fox', 'Lane', 'Hart', 'Diaz', 'Ray', 'Bell', 'Hill', 'Ford', 'Blake', 'Walsh', 'Wood', 'Shaw', 'Day', 'Quinn', 'Lin', 'Grant', 'Rivers', 'Miles', 'Rice', 'Hughes', 'Snow', 'Ward', 'May'])}"
            for v in rng.sample(NAMES, 3)
        ]
        title = "Responsibility | Owner"
    elif domain == "reports":
        values = list(map(str, rng.sample(range(101, 950), 3)))
        title = "Category | Count"
    else:
        slug = topic.lower().replace(" ", "-")
        values = [f"{slug}-{v}.md" for v in rng.sample(range(10, 99), 3)]
        title = "Profile | File"
    entries = list(zip(roles, values, strict=True))
    rng.shuffle(entries)
    which = rng.randrange(2 if domain == "docs" else 3)
    (_, desc), target = entries[which]

    def show(v):
        return f"`{v}`" if domain == "docs" else v

    table = (
        "| "
        + title
        + " |\n| --- | --- |\n"
        + "\n".join(f"| {k} | {show(v)} |" for (k, _), v in entries)
    )
    if rng.random() < 0.45:
        table = "\n".join(f"- **{k}** — {show(v)}" for (k, _), v in entries)
    question = {
        "notes": rng.choice(
            [
                f"We agreed that the person to {desc} would be ",
                f"- [ ] Ask whoever will {desc} to confirm by Friday — ",
                f"To {desc}, we assigned ",
                f"Who will {desc}? ",
            ]
        ),
        "docs": rng.choice(
            [
                f"To {desc}, select ",
                f"If you need to {desc}, open ",
                f"The file to use when you want to {desc} is ",
            ]
        ),
        "reports": rng.choice(
            [
                f"The number of {things} that {desc} was ",
                f"Of the {things} in this sample, the number that {desc} was ",
                f"Count of {things} that {desc} — ",
            ]
        ),
    }[domain]
    if domain == "reports":
        middle = rng.choice(
            [
                f"We counted each of the {things} once. Where several categories applied, the reviewers used the first matching category.",
                f"The figures cover one reporting period. We kept the {item} from the previous period separate to avoid counting the same entries twice.",
                f"Two reviewers assigned a category to each entry in the {item}. They resolved disagreements before we compiled the totals.",
            ]
        )
    else:
        middle = rng.choice(
            [
                f"{issue}. The team agreed to {action}.\n\nTo check the change, {test}.",
                f"## Background\n\n{issue}.\n\n## Check\n\nWhen we {test}, {result}.",
                f"**Open question**\n\nCan we {action} without changing the {item}? The first step is to {test}.",
            ]
        )
    if val and domain == "reports":
        middle = f"We sorted the {things} by their arrival times. The figures in this report reflect the original schedule, even when a later adjustment was agreed."
    lead = rng.choice(
        [f"# {topic}", f"# {topic} · {rng.choice(MONTHS)}", f"## {cap(item)}"]
    )
    if rng.random() < 0.15:
        side = "after"
        left = lead + "\n\n" + question
        right = ".\n\n" + middle + "\n\n" + table
    else:
        side = "before"
        left = f"{lead}\n\n{table}\n\n{middle}\n\n{question}"
        right = rng.choice([".", "", ""])
    return (
        left,
        show(target) + ("" if right else "."),
        right,
        {
            "side": side,
            "role": roles.index(entries[which][0]),
            "family": 0 if val else ROLES[domain].index(roles),
            "slot": which,
        },
    )


def span(rng, line, eof):
    # Leave a lead-in at the cursor. Keep a substantial, natural phrase as the label.
    words = list(re.finditer(r"\S+", line))
    if len(words) < 6:
        return
    start = rng.randint(1, len(words) - 4)
    end = len(words) if eof else rng.randint(start + 3, min(start + 11, len(words) - 1))
    a, b = words[start].start(), words[end - 1].end()
    return line[:a], line[a:b], line[b:]


def generate(split, domain, index, kind):
    val = split == "validation"
    rng = random.Random(f"v2/{split}/{domain}/{kind}/{index}")
    pick = rng.choice
    topic, things, issue, action, item = pick(scenario_bank(split))
    test, result = OBS[topic]
    slug = topic.lower().replace(" ", "-")
    name, peer = rng.sample(NAMES, 2)
    month = pick(MONTHS)
    date = f"{month} {rng.randint(1, 28)}"
    lead = pick(
        [
            f"# {topic}",
            f"## {topic} / {date}",
            f"# {topic} · {month}",
            f"## {cap(item)}",
            f"# {topic} — {name} and {peer}",
        ]
    )
    meta = {}
    if kind == "choice":
        l, a, r, meta = choose(
            rng, domain, val, topic, things, issue, action, item, test, result
        )
    elif kind == "derive":
        l, a, r = decide(rng, domain, val, topic, things, item, name, peer)
    elif kind == "edit":
        old = make(split, domain, index)
        if not old or old["kind"] not in ("partial", "prose", "facts", "structure"):
            return
        if old["kind"] == "facts" and domain == "notes" and " on " in old["answer"]:
            return
        if (
            old["kind"] == "structure"
            and "(#" not in old["left"]
            and "|" not in old["left"]
        ):
            return
        # Editing inside a word is handled separately by the copy filter.
        old["format"] = old["kind"]
        old["kind"] = "edit"
        return old
    else:
        if kind == "reasoning":
            # The initial problem and a proposed test let the writer infer the expected behavior.
            context = pick(
                [
                    f"{issue}. We decided to {action}.",
                    f"### Problem\n\n{issue}.",
                    f"> {issue}.\n\nSuggested fix — {cap(action)}.",
                ]
            )
            context += "\n\n" + pick(
                [
                    f"To reproduce it, {test}.",
                    f"**Test case**\n\n{cap(test)}.",
                    f"Next, {test}.",
                ]
            )
            if domain == "docs":
                line = pick(
                    [
                        f"If the fix is working, {result}.",
                        f"After the change, {result}.",
                        f"In the updated version, {result}.",
                        f"Expected behavior — {cap(result)}.",
                    ]
                )
            elif domain == "notes":
                line = pick(
                    [
                        f"{name} pointed out that {result}.",
                        f"Before we sign off, remember that {result}.",
                        f"With the proposed fix, {result}.",
                        f"We agreed on one check — {result}.",
                    ]
                )
            else:
                line = pick(
                    [
                        f"Under the revised procedure, {result}.",
                        f"The acceptance criterion is that {result}.",
                        f"If the change addresses the problem, {result}.",
                        f"Our expectation was clear — {result}.",
                    ]
                )
            if val:
                line = pick(
                    {
                        "docs": [
                            f"The test is straightforward — {result}.",
                            f"On a clean install, {result}.",
                        ],
                        "notes": [
                            f"{name} thinks that {result}.",
                            f"We wrote down one requirement — {result}.",
                            f"According to {peer}, {result}.",
                        ],
                        "reports": [
                            f"The team expects that {result}.",
                            f"In the revised version, {result}.",
                            f"Our working assumption is that {result}.",
                        ],
                    }[domain]
                )
        elif kind == "followup":
            context = pick(
                [
                    f"{issue}. {name} suggested we {action}.",
                    f"**Issue**\n\n{issue}.\n\n**Decision**\n\n{cap(action)}.",
                    f"{issue}.\n\nExpected outcome — {cap(result)}.",
                ]
            )
            if domain == "notes":
                line = pick(
                    [
                        f"- [ ] {peer} will {test} before the next meeting.",
                        f"Can we {test} together on {date}?",
                        f"I’ll ask {name} to {test} and bring the results.",
                        f"To see if this works, we should {test}.",
                        f"Next time we meet, let’s {test}.",
                        f"One thing to try before Friday is to {test}.",
                        f"- [ ] Find time to {test} with {peer}.",
                        f"{peer} wants to {test} before we commit to the change.",
                    ]
                )
            else:
                line = pick(
                    [
                        f"To check the fix, {test} and compare the results.",
                        f"As a quick test, {test}.",
                        f"Before publishing the new version, {test}.",
                        f"To reproduce the issue, {test}.",
                    ]
                )
            if val:
                line = pick(
                    [
                        f"We still need to {test} on a fresh copy.",
                        f"Could {name} {test} before {date}?",
                    ]
                )
        elif kind == "finding":
            context, line = finding(rng, things, item, month, name, val)
            context += "\n\n" + pick(
                [
                    "### Limitations",
                    "## Interpretation",
                    "**What this means**",
                    "### Discussion",
                ]
            )
        elif kind == "analysis":
            # Draw a conclusion or compute a difference from two comparable samples.
            n = rng.randint(110, 650)
            base = rng.randint(8, n // 2)
            later = rng.randint(1, n // 2)
            delta = abs(base - later)
            if delta < 2:
                return
            down = later < base
            trend = "fell" if down else "rose"
            change = "decrease" if down else "increase"
            adj = "fewer" if down else "more"
            context = pick(
                [
                    f"Each round covered {n} {things}. The first round flagged {base} and the second flagged {later}.",
                    f"Reviewed {things} by round\n\n| Round | Reviewed | Flagged |\n| --- | ---: | ---: |\n| First | {n} | {base} |\n| Second | {n} | {later} |",
                    f"We checked two batches of {n} {things} each. In the earlier batch {base} needed attention, compared with {later} in the later batch.",
                ]
            )
            line = pick(
                [
                    f"The number of flagged {things} {trend} by {delta}.",
                    f"That represents a {change} of {delta} flagged {things}.",
                    f"The second round produced {delta} {adj} flags than the first.",
                    f"With the sample size unchanged, the number of flags {trend} by {delta}.",
                    f"Across the two rounds, we reviewed {n * 2} {things} in total.",
                    f"Of the second set of {things}, {n - later} passed without a flag.",
                    f"The two rounds produced a combined total of {base + later} flags.",
                    f"The first round left {n - base} {things} unflagged.",
                    f"## Change in flagged {things}\n\nThe count {trend} by {delta} between rounds.",
                ]
            )
            if val:
                line = pick(
                    [
                        f"We saw {delta} {adj} flags in the later batch.",
                        f"A total of {2 * n - base - later} {things} went through without a flag.",
                    ]
                )
            if "\n" in line:
                head, line = line.split("\n\n")
                context += "\n\n" + head
            meta.update(first=base, second=later, size=n)
        else:
            raise ValueError(kind)
        eof = rng.random() < 0.45
        pieces = span(rng, line, eof)
        if not pieces:
            return
        l, a, r = pieces
        if l.rstrip().endswith(("-", "[", "]")):
            return
        if kind == "analysis" and not re.search(r"\d", a):
            return
        if kind in ("reasoning", "followup") and not set(
            a.casefold().split()
        ).intersection((result if kind == "reasoning" else test).split()):
            return
        l = lead + "\n\n" + context + "\n\n" + l
    return dict(
        domain=domain,
        kind=kind,
        left=l,
        right=r,
        answer=a,
        source="authored",
        group=slug,
        recipe=index,
        **meta,
    )
