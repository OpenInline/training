"""Cross-section lookups. Move the evidence below the cursor in some FIM rows."""


def lookup(rng, domain, validation, row, people, dates):
    topic, things, issue, action, item = row
    owner, reviewer, writer = people
    date, due = dates
    slug = topic.lower().replace(" ", "-")
    pick = rng.choice
    n = rng.randint(120, 850)
    sample = rng.randint(8, 44)
    sections = [
        f"### Background\n\n{issue}. The team agreed to {action}.",
        (
            f"### Scope\n\nWe started with {n} {things}. For the first round, "
            f"{writer} picked {sample} at random and set the rest aside."
        ),
        (
            f"### Checks\n\n1. Open the {item}.\n2. Compare the first and last entries.\n"
            f"3. Write down any differences before changing the order."
        ),
        (
            f"> {writer} kept a copy of the original {item}. Anyone repeating the check "
            f"can use that copy to see what changed."
        ),
        (
            f"### Exceptions\n\nIf two people disagree about one of the {things}, "
            f"leave a comment next to it. We will go through those comments together."
        ),
        (
            f"### Method\n\nWe ran the check twice, first in the usual order and then "
            f"in reverse. Both passes used the same {item}."
        ),
    ]
    if validation:
        sections = [
            f"## History\n\n{issue}. One suggestion was to {action}.",
            (
                f"### Sources\n\n{writer} compared the {item} with a printed copy. Both versions "
                f"list the same {things}, but the printed one shows only the first page."
            ),
            (
                f"### Procedure\n\n- Select a few {things} from each group.\n- Look up their names "
                f"in the {item}.\n- Note any missing details."
            ),
            f"> {writer} asked us to leave the {item} alone until everyone has seen the changes.",
            (
                f"### Questions\n\nCan we use the same process for the next group of {things}? "
                f"We may need to update the instructions first."
            ),
        ]
    if domain == "docs":
        cmd = pick(["preview", "compare", "validate", "list", "inspect"])
        flag = pick(["--draft", "--compact", "--summary", "--local", "--verbose"])
        path = f"{slug}/{pick(['preview', 'source', 'diff', 'sample'])}-{sample}.md"
        options = [
            (
                f"Save the result as `{path}`. The original stays in `input.md`.",
                "For a copy of the output, open",
                f"`{path}`",
            ),
            (
                f"The command `{slug} {cmd} {flag}` prints the {item}. Run it from the project root.",
                f"To display the {item} again, run",
                f"`{slug} {cmd} {flag}`",
            ),
            (
                f"The default limit is {n} {things}. You can change it with `--limit`.",
                "Without an explicit limit, the command accepts up to",
                f"{n} {things}",
            ),
        ]
        if validation:
            options = [
                (
                    f"Each run saves a new page. The most recent one is `{path}`.",
                    "The latest run can be found in",
                    f"`{path}`",
                )
            ]
    elif domain == "notes":
        options = [
            (
                f"{owner} is responsible for the {item}. {reviewer} will invite the team.",
                f"If you have questions about the {item}, ask",
                owner,
            ),
            (
                f"We moved the next working session from {date} to {due}. {owner} will book the room.",
                "We are getting back together on",
                due,
            ),
            (
                f"{reviewer} will send the minutes on {date}. {owner} will bring the {item} on {due}.",
                "The minutes are due from",
                f"{reviewer} on {date}",
            ),
        ]
        if validation:
            options = [
                (
                    f"{reviewer} is away until {due}. {owner} has agreed to stand in.",
                    f"Until {reviewer} returns, please contact",
                    owner,
                )
            ]
    else:
        bad = rng.randint(1, sample - 1)
        options = [
            (
                f"| Status | Count |\n| --- | ---: |\n| Accepted | {n - bad} |\n| Pending | {bad} |",
                "Of the full set, the number still awaiting a decision is",
                str(bad),
            ),
            (
                f"Data collection ended on {date}. The results were released on {due}.",
                "The publication date was",
                due,
            ),
            (
                f"The initial review covered {sample} {things}. A later review covered all {n}.",
                "The final review included",
                f"{n} {things}",
            ),
        ]
        if validation:
            options = [
                (
                    f"The first pass cleared {n - bad} of the {n} {things}. The other {bad} are on hold.",
                    "The number cleared at the outset was",
                    str(n - bad),
                )
            ]

    evidence, question, answer = pick(options)
    lead = pick(
        [f"# {topic}", f"## {topic} / {item.capitalize()}", f"# {topic} review"]
    )
    middle = rng.sample(sections, rng.randint(2, 4))
    if rng.random() < 0.35:
        left = f"{lead}\n\n{question} "
        right = ".\n\n" + "\n\n".join(middle + [evidence])
    else:
        heading = pick(["## Summary", "### Reminder", "## Key points", ""])
        left = (
            "\n\n".join(
                [lead, evidence, *middle] + ([heading] if heading else []) + [question]
            )
            + " "
        )
        if rng.random() < 0.55:
            answer += "."
            right = ""
        else:
            right = "."
    return left, answer, right
