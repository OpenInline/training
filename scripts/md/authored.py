"""Fictional documents, never sampled from user workspaces or benchmark answers."""

import csv
import random
from functools import lru_cache
from pathlib import Path

from .grounded import lookup

HERE = Path(__file__).parent
NAMES = [
    "Ada",
    "Ben",
    "Cora",
    "Dev",
    "Ella",
    "Farah",
    "Gil",
    "Hana",
    "Ian",
    "Jo",
    "Kai",
    "Leah",
    "Max",
    "Noor",
    "Owen",
    "Priya",
    "Quinn",
    "Rae",
    "Sam",
    "Theo",
    "Uma",
    "Val",
    "Wes",
    "Xia",
    "Yasmin",
    "Zane",
    "Alma",
    "Bao",
    "Cleo",
    "Dani",
    "Ezra",
    "Finn",
    "Gray",
    "Hope",
    "Ira",
    "Jules",
    "Kira",
    "Lin",
    "Mae",
    "Nico",
    "Oli",
    "Paz",
    "Remy",
    "Sage",
    "Tess",
    "Vic",
    "Wren",
    "Zoe",
]
MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def scenarios(split):
    mode = "train"
    with (HERE / "scenarios.tsv").open(encoding="utf-8") as f:
        for row in csv.reader(f, delimiter="\t"):
            if row[0] == "topic":
                continue
            if row[0] == "## validation":
                mode = "validation"
                continue
            if split == mode:
                assert len(row) == 5
                yield row


@lru_cache(maxsize=2)
def scenario_bank(split):
    return tuple(scenarios(split))


def cap(s):
    return s[0].upper() + s[1:]


def prose(rng, s, val):
    # Mask a phrase inside an authored sentence. Never span a line or sentence.
    words = s.split()
    if len(words) < 4:
        raise ValueError(s)
    i = rng.randint(1, len(words) - 3)
    end = rng.randint(i + 2, min(len(words), i + 10))
    if val:
        end = len(words)
    a = " ".join(words[:i]) + " "
    b = " ".join(words[i:end])
    c = " " + " ".join(words[end:]) if end < len(words) else ""
    return a + "§" + b + "§" + c


def make(split, domain, index):
    rng = random.Random(f"md001-v1/{split}/{domain}/{index}")
    pick = rng.choice
    bank = scenario_bank(split)
    topic, things, issue, action, item = bank[index % len(bank)]
    slug = topic.lower().replace(" ", "-")
    noun = topic.lower()
    key = item.replace(" ", "_")
    label = cap(item)
    flag = "--" + key.replace("_", "-")
    owner, reviewer, writer = rng.sample(NAMES, 3)
    month = pick(MONTHS)
    day = rng.randint(1, 23)
    date = f"{month} {day}"
    due = f"{month} {day + rng.randint(1, 5)}"
    file = f"{slug}-{month[:3].lower()}.md"
    version = f"{rng.randint(1, 7)}.{rng.randint(0, 18)}.{rng.randint(0, 9)}"
    cmd = pick(["check", "inspect", "view", "show", "preview", "compare", "validate"])
    path = f"docs/{slug}/{key}.md"
    n = rng.randint(45, 940)
    bad = rng.randint(2, min(93, n // 3))
    ok = n - bad
    a = rng.randint(10, 320)
    b = rng.randint(8, 260)
    sample = rng.randint(12, min(n, 86))
    heading = pick(
        ["Notes", "Decision", "Follow-up", "Summary", "Changes", "Next steps"]
    )
    aside = pick(
        [
            f"The original {item} is still available for comparison.",
            f"{reviewer} kept a copy of the {item} before the change.",
            f"Only the {things} in the current batch are in scope.",
            f"The {month} sample contains {n} {things}.",
            f"Start with a single batch of {sample} {things}.",
            f"We kept the first {sample} {things} for a second review.",
            f"The {item} is easier to read with the oldest entries first.",
            f"The first pass covered {a} {things} and the second covered {b}.",
            f"{owner} and {reviewer} reviewed the {item} independently.",
            f"Our copy of the {item} dates from {date}.",
        ]
    )
    follow = pick(
        [
            f"{reviewer} will repeat the check with a smaller batch of {things}.",
            f"Keep the previous {item} until {due}.",
            f"See [{label}](./{file}) for the full list.",
            f"Compare the result with the {item} from {date}.",
            f"The next review is on {due}.",
            f"Ask {owner} for the original {item} before making changes.",
            f"Leave the remaining {things} in their current order.",
            f"Record any exceptions in the {item}.",
            f"Please send comments to {reviewer} by {due}.",
        ]
    )
    note = pick(
        [
            f"## What changed\n\n{issue}. We agreed to {action}.",
            f"> {issue}.\n\nThe proposed fix is to {action}.",
            f"**Problem.** {issue}.\n\n**Decision.** {cap(action)}.",
            f"### {label}\n\n{issue}. {owner} suggested we {action}.",
            f"{issue}. To avoid a repeat, we should {action}.",
            f"### Review on {date}\n\n- Observation — {issue}.\n- Proposal — {cap(action)}.",
        ]
    )
    lead = pick(
        {
            "docs": [
                f"# {topic} guide",
                f"# Working with {things}",
                f"## {label}",
                f"# {topic}\n\nVersion `{version}`",
                f"# Troubleshooting {noun}",
                f"# Using the {item}",
            ],
            "notes": [
                f"# {topic} · {date}\n\nPresent — {owner}, {reviewer} and {writer}.",
                f"## {date} / {topic}",
                f"# {topic} working session\n\nNotes by {writer}",
                f"### {topic} follow-up\n\n{owner} brought the {item}.",
                f"# {topic}\n\n{date} · {writer}'s notebook",
                f"# {date}\n\n## {topic}",
            ],
            "reports": [
                f"# {topic} review\n\n{month} · Prepared by {writer}",
                f"# {month} report\n\n## {topic}",
                f"# Findings on {noun}",
                f"## {label} audit\n\nPeriod ending {date}",
                f"# {topic} · Results",
                f"## {topic} field report\n\nReviewed by {reviewer}",
            ],
        }[domain]
    )
    # The numeric and lookup prompts explicitly supply the evidence for the target.
    if domain == "docs":
        context = pick(
            [
                f"Run `{slug} {cmd}` to inspect the {item}. Add `{flag}` to include the details.",
                f"The setting `{key}` controls whether the {item} appears in the output.",
                f"The page for the {item} lives at `{path}`.",
                f"Since version `{version}`, you can {action}.",
            ]
        )
        facts = [
            (
                f"To display the {item}, pass `{flag}`.",
                f"Use the `§{flag}§` option for this view.",
            ),
            (
                f"Minimum version for the {item} is `{version}`.",
                "The oldest supported release is `§" + version + "§`.",
            ),
            (
                f"Each file holds {n} {things}. The first file already contains {ok}.",
                f"That leaves room for §{bad}§ more {things}.",
            ),
            (
                f"Save the {item} in `{file}`.",
                f"The reader looks for `§{file}§` in the current folder.",
            ),
            (
                f"With `{key}=true` the {item} appears on startup.",
                f"To show it automatically, set `§{key}=true§`.",
            ),
            (
                f"The command for this step is `{slug} {cmd}`.",
                f"Run `§{slug} {cmd}§` from the project directory.",
            ),
        ]
        structure = [
            (
                f"The option for the {item} is `{flag}`.",
                f"```sh\n{slug} {cmd} §{flag}§\n```",
            ),
            (f"Set `{key}` to true.", f'```json\n{{"§{key}§": true}}\n```'),
            (
                f"## {label}\n\n{aside}",
                f"Return to [{label}](#§{item.replace(' ', '-')}§).",
            ),
            (f"Save this page as `{file}`.", f"- [{topic}](./§{file}§)"),
            (
                f"To include the {item}, use `{flag}`.",
                f"| Option | Purpose |\n| --- | --- |\n| `§{flag}§` | Show the {item} |",
            ),
            (
                f"Run `{slug} {cmd}` to see the current values.",
                f"1. Open a terminal.\n2. Run §`{slug} {cmd}`§.\n3. Check the output.",
            ),
            (
                f"Configuration file: `{file}`.",
                f"> **Tip:** Keep a backup of §`{file}`§.",
            ),
        ]
        sentences = [
            f"Before editing the {item}, save a copy of the original file.",
            f"If the {item} is missing, check that you opened the correct folder.",
            f"Use the {item} to compare two batches of {things}.",
            f"To undo the change, restore the previous {item}.",
            f"Open the {item} in a separate window so you can compare the two versions.",
            f"The preview shows which {things} would change without writing to disk.",
            f"Filter the {things} by date to narrow the search.",
            f"The easiest way to check the result is to inspect the {item}.",
            f"To avoid this problem, {action}.",
            f"After you {action}, check the {item} again.",
            f"Keep the {item} open while you work through the examples.",
            f"Repeat the check for the remaining {things} before closing the window.",
        ]
    elif domain == "notes":
        context = pick(
            [
                f"{owner} has the {item}. {reviewer} will check the {things} by {due}.",
                f"On {date} we looked at the {item} together. {issue}.",
                f"{owner} will {action}. {writer} will take notes.",
                f"{reviewer} is collecting feedback on {noun} until {due}.",
            ]
        )
        facts = [
            (
                f"{owner} will check the {item}. {reviewer} will send the invitations.",
                f"Owner of the {item} review: §{owner}§",
            ),
            (
                f"Moved the {noun} review from {date} to {due}.",
                f"The new date for the review is §{due}§.",
            ),
            (
                f"{owner} checked {a} {things}. {reviewer} checked a separate batch of {b}.",
                f"Together they checked §{a + b}§ {things}.",
            ),
            (
                f"We started with {n} {things} and finished {ok}.",
                f"Still to check: §{bad}§",
            ),
            (f"Decision from {date} — {cap(action)}.", f"We agreed to §{action}§."),
            (
                f"Follow-up assigned to {owner} for {due}.",
                f"Please check back with §{owner} on {due}§.",
            ),
            (f"Only the {item} needs another pass.", f"Review again: §{item}§"),
        ]
        structure = [
            (f"{owner} volunteered to {action}.", f"- [ ] {owner} to §{action}§"),
            (f"{reviewer} signed off on the {item}.", f"- [x] Review the §{item}§"),
            (f"Minutes are saved in `{file}`.", f"See the [minutes](./§{file}§)."),
            (
                f"## {label}\n\n{aside}",
                f"Jump to the [{item}](#§{item.replace(' ', '-')}§).",
            ),
            (
                f"{owner} is due to review the {item} on {due}.",
                f"| Owner | Task | Due |\n| --- | --- | --- |\n| {owner} | Review the {item} | §{due}§ |",
            ),
            (
                f"{writer} wrote down the following observation.\n\n{issue}.",
                f"> §{issue}.§",
            ),
            (
                f"The next agenda item is the {item}.",
                f"1. Welcome\n2. §{label}§\n3. Open questions",
            ),
        ]
        sentences = [
            f"I need to ask {owner} for a copy of the {item}.",
            f"{reviewer} wants to see what happens if we {action}.",
            f"We spent most of the morning looking at the {item}.",
            f"Before the next meeting, I want to {action}.",
            f"One question remains about the {things} from the previous week.",
            f"We could save time if we {action}.",
            f"Remember to send the updated {item} to {reviewer}.",
            f"{owner} and I will go through the {things} one at a time.",
            f"The one thing we settled was how to {action}.",
            f"I left a comment for {reviewer} next to the first entry.",
            f"We still have to decide who will maintain the {item}.",
            f"Can we {action} before the next review?",
            f"I would like to compare the {item} with the version we used last time.",
            f"Let's {action} and check the result together.",
            f"The note about {noun} belongs in the next set of minutes.",
        ]
    else:
        context = pick(
            [
                f"The review covered {n} {things}. {issue}.",
                f"Our team used the {item} to check the {things} recorded in {month}.",
                f"We sampled {sample} {things} on {date}. {owner} reviewed the exceptions.",
                f"Each reviewer received the same version of the {item}.",
            ]
        )
        facts = [
            (
                f"Of the {n} {things} checked, {bad} required a correction.",
                f"The other §{ok}§ were correct on the first pass.",
            ),
            (
                f"Two non-overlapping samples contained {a} and {b} {things}.",
                f"The combined sample contained §{a + b}§ {things}.",
            ),
            (
                f"Of {n} {things}, {ok} met the criteria.",
                f"The remaining §{bad}§ needed review.",
            ),
            (
                f"The initial count was {n}. The corrected count is {ok}.",
                f"The correction reduced the total by §{bad}§.",
            ),
            (
                f"Last month we recorded {a} {things}. This month we recorded {a + b}.",
                f"The increase was §{b}§ {things}.",
            ),
            (
                f"{bad} of the 100 {things} failed the check.",
                f"The pass rate was §{100 - bad}%§.",
            ),
            (
                f"The audit ended on {date}. The next sample is due on {due}.",
                f"Next sample date: §{due}§",
            ),
            (
                f"Source for all figures: {item}, updated {date}.",
                f"These results come from the §{item}§.",
            ),
        ]
        structure = [
            (
                f"We reviewed {n} {things} and flagged {bad}.",
                f"| Reviewed | Flagged | Remaining |\n| ---: | ---: | ---: |\n| {n} | {bad} | §{ok}§ |",
            ),
            (
                f"We counted {a} {things} in the first group and {b} in the second.",
                f"| Group | Count |\n| --- | ---: |\n| First | {a} |\n| Second | {b} |\n| **Total** | **§{a + b}§** |",
            ),
            (
                f"Source document: `{file}`.",
                f"Figures are from the [{item}](./§{file}§).",
            ),
            (f"The review covers {n} {things}.", f"**Sample size:** §{n} {things}§"),
            (f"See the appendix called “{label}”.", f"## Appendix A. §{label}§"),
            (f"The data for this review are in `{file}`.", f"[^source]: §`{file}`§"),
            (
                f"The review ran from {date} to {due}.",
                f"- **Period:** {date} – §{due}§",
            ),
        ]
        sentences = [
            f"The findings apply only to the {things} included in this review.",
            f"We recommend that the team {action}.",
            f"The {item} provides a record of the changes made during the review.",
            f"The sample was too small to draw conclusions about all {things}.",
            f"The review did not cover {things} from earlier periods.",
            f"We counted each entry in the {item} only once.",
            f"A second reviewer checked the {things} in a different order.",
            f"To reduce the risk of a repeat, the team should {action}.",
            f"The results cover the {month} sample only.",
            f"These figures describe the sample rather than the full set of {things}.",
            f"The main limitation was the age of the {item}.",
            f"The team will repeat the review after updating the {item}.",
            f"We used the {item} to identify cases that needed a second review.",
            f"Changes to the {item} could affect comparisons with earlier periods.",
            f"The review raised a question about how to {action}.",
        ]
    val = split == "validation"
    if val:
        # Reserve these phrasings, people-independent story topics and layouts for selection.
        lead = pick(
            [f"# {topic} | {date}", f"## {label} — {month}", f"# {noun.title()} update"]
        )
        if domain == "docs":
            facts = [
                (
                    f"The guide was renamed from `start.md` to `{file}`.",
                    "Open the current guide at §" + file + "§.",
                ),
                (
                    f"The command changed to `{slug} {cmd}` in release `{version}`.",
                    f"The first release with this syntax was §{version}§.",
                ),
            ]
            structure = [
                (
                    f"The old path is obsolete. Use `{path}`.",
                    f"New location: [guide](§{path}§)",
                ),
                (f"Enable `{key}` for this example.", f"~~~yaml\n§{key}: true§\n~~~"),
            ]
            sentences = [
                f"The preview makes it easier to spot differences in the {item}.",
                f"The next example shows how to {action}.",
                f"Open a fresh window and confirm that the {item} is visible.",
                f"Try the same command with a smaller selection of {things}.",
            ]
        elif domain == "notes":
            facts = [
                (
                    f"{owner} handed the {item} over to {writer} on {date}.",
                    f"The person to ask now is §{writer}§.",
                ),
                (
                    f"Of {n} outstanding {things}, {bad} are now closed.",
                    "We still have §" + str(ok) + "§ open.",
                ),
            ]
            structure = [
                (
                    f"{owner} offered to {action}.",
                    f"### Assigned work\n\n* {owner} — §{action}§",
                ),
                (f"Review scheduled for {due}.", f"- [ ] Bring the {item} on §{due}§."),
            ]
            sentences = [
                f"The first thing I want to do tomorrow is to {action}.",
                f"I took a closer look at the {item} after lunch.",
                f"We ran out of time to go through the remaining {things}.",
                f"Could {owner} take a look at the {item} with me?",
            ]
        else:
            facts = [
                (
                    f"The two sites reported {a + b} {things} in all. The first accounted for {b}.",
                    f"The second site reported §{a}§.",
                ),
                (
                    f"{bad} of {n} {things} were out of scope.",
                    f"The analysis therefore covers §{ok}§ {things}.",
                ),
            ]
            structure = [
                (
                    f"The earlier count was {a}. It rose to {a + b}.",
                    f"| Earlier | Latest | Change |\n| --- | --- | --- |\n| {a} | {a + b} | §+{b}§ |",
                ),
                (f"Data collection closed on {date}.", f"## Results as of §{date}§"),
            ]
            sentences = [
                f"Independent checks confirmed the figures in the {item}.",
                f"The review identified a need to {action}.",
                f"The following section explains the selection of {things}.",
                f"Future reviews should use the same version of the {item}.",
            ]
    kind = pick(["structure", "facts", "prose", "passage", "partial", "lookup"])
    if kind == "lookup":
        left, answer, right = lookup(
            rng,
            domain,
            val,
            bank[index % len(bank)],
            (owner, reviewer, writer),
            (date, due),
        )
        return {
            "domain": domain,
            "kind": kind,
            "left": left,
            "answer": answer,
            "right": right,
            "source": "authored",
            "group": slug,
            "recipe": index,
        }
    if kind in ("structure", "facts"):
        evidence, line = pick(structure if kind == "structure" else facts)
        detail = pick(
            [
                f"## {heading}",
                "",
                f"### {label}" if label not in lead else "",
                f"**{heading}**",
                "",
            ]
        )
        sections = [lead, evidence, detail if detail not in lead else ""]
        if rng.random() < 0.3 and issue not in evidence:
            sections.insert(1, issue + ".")
        tail = pick(
            [
                f"Review with {writer} before publishing.",
                f"See also the {item}.",
                f"Keep the original {things} for comparison.",
                follow,
            ]
        )
    else:
        sentence = pick(sentences)
        if "this problem" in sentence and issue not in context:
            context += " " + issue + "."
        if kind == "partial":
            terms = [
                w for w in sentence.rstrip(".?").split() if len(w) > 4 and w.isalpha()
            ]
            if not terms:
                return
            word = pick(terms)
            start = rng.randint(1, len(word) - 3)
            line = sentence.replace(word, word[:start] + "§" + word[start:] + "§", 1)
        elif kind == "passage":
            # Sentence-sized clause, with only one sentence of output.
            words = sentence.split()
            nstart = rng.randint(0, min(3, len(words) - 3))
            line = (
                " ".join(words[:nstart])
                + (" " if nstart else "")
                + "§"
                + " ".join(words[nstart:])
                + "§"
            )
        else:
            line = prose(rng, sentence, val)
        sections = [lead, context]
        if kind == "passage":
            sections.extend(
                [
                    aside
                    if not any(ch.isdigit() for ch in aside)
                    else f"The first page lists the {things} in order.",
                    pick([f"**{heading}**", f"## {heading}", f"### {label}", ""]),
                ]
            )
        if (
            not val
            and issue not in context
            and action not in context
            and rng.random() < 0.65
        ):
            sections.insert(1, note)
        if action in sentence and action not in context and note not in sections:
            sections.insert(
                1, note if issue not in context else f"Proposal — {cap(action)}."
            )
        tail = follow
        if domain == "notes" and rng.random() < 0.4:
            line = pick(["- ", "> ", "* ", "- [ ] "]) + line
    before, answer, after = line.split("§")
    if (
        not answer.strip()
        or tail == line.replace("§", "")
        or any(s and s in lead for s in sections[1:])
    ):
        return
    prefix = "\n\n".join(s for s in sections if s) + "\n\n" + before
    if (
        after in ("", ".", "?")
        and rng.random() < 0.59
        and (not after or kind != "partial")
    ):
        answer += after
        after = ""
    elif not after.strip() or rng.random() < 0.55:
        after += "\n\n" + tail
    return {
        "domain": domain,
        "kind": kind,
        "left": prefix,
        "right": after,
        "answer": answer,
        "source": "authored",
        "group": slug,
        "recipe": index,
    }
