"""Tasks that turn constraints into structured edits or conclusions."""


def decide(rng, domain, val, topic, things, item, name, peer):
    pick = rng.choice
    if domain == "docs":
        # Infer a new branch of the path from adjacent examples.
        names = rng.sample(
            pick(
                [
                    ["spring", "summer", "autumn", "winter"],
                    ["north", "south", "east", "west", "central", "main", "annex"],
                ]
            ),
            3,
        )
        slug = topic.lower().replace(" ", "-")
        ext = pick([".md", ".mdx", ".txt"])
        folders = pick(["pages", "docs", "guides", "reference", "manual"])
        pattern = pick(
            [f"{folders}/{slug}/{{}}{ext}", f"./{{}}/{slug}{ext}", f"{slug}-{{}}{ext}"]
        )
        if val:
            pattern = f"../{folders}/{{}}/{slug}{ext}"
        first, second, third = names
        lead = (
            f"## {topic} by location"
            if all(x not in ["spring", "summer", "autumn", "winter"] for x in names)
            else f"## {topic} collections"
        )

        def link(k):
            return f"- [{k.title()}]({pattern.format(k)})"

        left = "\n".join([lead, "", link(first), link(second), f"- [{third.title()}]("])
        return left, pattern.format(third), ")"
    if domain == "notes":
        # Turn a request and schedule constraint into a concrete action.
        day = pick(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        task, finish = pick(
            [
                (
                    f"{peer} cannot join the call on {day}. Only {name} has access to the recording.",
                    f"ask {name} to send {peer} a recording of the call",
                ),
                (
                    f"The printed {item} is out of date. {peer} has the latest version.",
                    f"get a fresh copy of the {item} from {peer}",
                ),
                (
                    f"{name} needs feedback before the {day} meeting. The team still has the old {item}.",
                    f"circulate the revised {item} before {day}",
                ),
                (
                    f"{peer} can only attend in the morning. The review is currently booked for {day} afternoon.",
                    f"move the review to {day} morning so {peer} can attend",
                ),
                (
                    f"Only {name} can edit the {item}. {peer} needs to make corrections.",
                    f"ask {name} to give {peer} edit access",
                ),
                (
                    f"The list of {things} is hard to read on a phone. Several columns run off the screen.",
                    f"try a narrower layout for the list of {things}",
                ),
                (
                    f"{name} and {peer} counted the same {things} independently. Their totals disagree.",
                    f"compare the two counts with {name} and {peer}",
                ),
                (
                    f"The link to the {item} works for {name} but returns an error for guests.",
                    f"check whether guests have permission to view the {item}",
                ),
                (
                    f"{peer} needs the {item} on the train. There is no network coverage on that route.",
                    f"save an offline copy of the {item} for {peer}",
                ),
                (
                    f"We keep losing track of which {things} have been checked. {name} suggested using a checklist.",
                    f"make a checklist for the remaining {things}",
                ),
                (
                    f"Edits to the {item} are due on {day}. {peer} will be on leave starting that morning.",
                    f"get {peer}’s comments before {day}",
                ),
                (
                    f"We have two different versions of the {item}. {peer} made changes in both.",
                    f"merge {peer}’s changes into a single version of the {item}",
                ),
            ]
            if not val
            else [
                (
                    f"{name} missed the planning session. {peer} kept the minutes.",
                    f"ask {peer} to share the meeting notes with {name}",
                ),
                (
                    f"Only {peer} can open the {item}. {name} needs a copy by {day}.",
                    f"have {peer} send the {item} to {name} before {day}",
                ),
                (
                    f"The {item} has no date. {name} is unsure whether it is current.",
                    f"confirm when the {item} was last updated",
                ),
                (
                    f"The list of {things} runs onto a second page. {peer} printed just the first page.",
                    f"print the missing page for {peer}",
                ),
            ]
        )
        lead = pick(
            [
                f"# {topic} · {day}",
                f"## {topic} meeting",
                f"# {topic}\n\n### Open questions",
                f"## {item.capitalize()}",
            ]
        )
        prompt = pick(
            [
                "- [ ] Remember to ",
                "My next step is to ",
                "Before I forget, I should ",
                "- We agreed to ",
                "I need to ",
            ]
        )
        if val:
            prompt = pick(["- [ ] Find time to ", "It would help to "])
        context = lead + "\n\n" + task + "\n\n" + prompt
        cut = rng.randrange(0, len(finish.split()) - 3)
        rest = " ".join(finish.split()[cut:])
        end = (
            len(rest.split())
            if rng.random() < 0.55
            else rng.randint(3, len(rest.split()))
        )
        a = " ".join(rest.split()[:end])
        right = rest[len(a) :] + "."
        if right == "." and rng.random() < 0.65:
            a += "."
            right = ""
        return context + finish[: -len(rest)], a, right
    goal = rng.randint(120, 750)
    actual = goal + rng.choice([-1, 1]) * rng.randint(3, 95)
    diff = abs(actual - goal)
    over = actual > goal
    lead = pick(
        [
            f"# {topic} · {item.capitalize()}",
            f"## {topic} progress",
            f"## {topic} summary",
        ]
    )
    context = pick(
        [
            f"The target was {goal} {things}. The final count was {actual}.",
            f"| Measure | Count |\n| --- | ---: |\n| Target | {goal} |\n| Actual | {actual} |",
            f"We recorded {actual} {things} against a target of {goal}.",
        ]
    )
    if val:
        context = f"At the end of the month we had {actual} {things}. We had planned for {goal}."
    line = pick(
        [
            f"We finished {diff} {things} above target",
            f"The count exceeded the goal by {diff}",
            f"We beat the target by {diff} {things}",
            f"The surplus was {diff} {things}",
        ]
        if over
        else [
            f"We fell short by {diff} {things}",
            f"Meeting the target would have required another {diff} {things}",
            f"We were {diff} {things} below target",
            f"The shortfall was {diff} {things}",
        ]
    )
    if val:
        line = f"The final count came in {diff} {things} {'above' if over else 'below'} plan"
    before = pick([1, 2, 3])
    before = min(line.split().index(str(diff)), before)
    l = " ".join(line.split()[:before]) + " "
    a = line[len(l) :]
    r = "."
    if rng.random() < 0.4:
        a += "."
        r = ""
    return lead + "\n\n" + context + "\n\n" + l, a, r


def finding(rng, things, item, month, name, val):
    """Limit conclusions to what was measured. Keep measurement qualifiers visible."""
    return rng.choice(
        [
            (
                f"We sampled {things} from the first week of {month}. The remaining weeks were outside the collection window.",
                f"The results may not reflect typical conditions throughout {month}.",
            ),
            (
                f"Only {things} that had already been flagged went through a second check.",
                f"We cannot estimate the overall error rate for all {things} from this sample.",
            ),
            (
                f"{name} reviewed the {item} twice. No other reviewer saw it.",
                f"The exercise tells us little about agreement between different reviewers of the {item}.",
            ),
            (
                f"The earlier run counted individual {things}. This time we counted groups instead.",
                f"A direct comparison would require counting the {things} the same way in both periods.",
            ),
            (
                f"The {item} was unavailable for part of {month}. We left those dates blank.",
                f"Readers should treat the gaps in {month} as missing data rather than zero activity.",
            ),
            (
                f"The sample excluded {things} without dates. Older entries were more likely to lack a date.",
                f"The sample may give too much weight to recent {things}.",
            ),
            (
                f"The first review used the original {item}. For the second, {name} corrected several entries beforehand.",
                f"Any difference between reviews could reflect the changes to the {item}.",
            ),
            (
                f"The team added a second reviewer and updated the {item} in the same week.",
                f"It is difficult to separate the effect of staffing from changes to the {item}.",
            ),
            (
                f"We checked the {things} in alphabetical order and stopped halfway through the list.",
                f"The next review should include {things} from the end of the alphabet.",
            ),
            (
                f"The second batch included twice as many {things} as the first. Both batches had the same number of errors.",
                f"The error rate for the second batch of {things} was half the original rate.",
            ),
            (
                f"The team checked more {things} in {month}, but it also worked longer hours.",
                f"To assess productivity in {month}, we need the number checked per hour.",
            ),
            (
                f"The entries in the {item} have dates but no timestamps.",
                f"We can compare daily totals in the {item} but cannot identify the busiest hour.",
            ),
        ]
        if not val
        else [
            (
                f"The team checked only the {things} submitted on a weekday.",
                f"We have no evidence about {things} submitted over the weekend.",
            ),
            (
                f"Two teams used different definitions of a complete entry in the {item}.",
                f"Before combining the figures, both teams need a common rule for the {item}.",
            ),
            (
                f"The {month} total combines new entries and revisions to earlier entries.",
                f"The figure for {month} overstates the volume of new work if revisions are included.",
            ),
            (
                f"{name} removed all entries with missing identifiers before reviewing the {item}.",
                f"The analysis excludes part of the original population recorded in the {item}.",
            ),
        ]
    )
