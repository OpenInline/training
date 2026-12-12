"""Reconstruct the authored strata by deterministic recipe number."""

import random

from common import sha

from .authored import MONTHS, NAMES, cap, scenario_bank
from .writing import OBS

BANK = {row[0].lower().replace(" ", "-"): row for row in scenario_bank("train")}


def replacement(meta, index):
    rng = random.Random(f"md003-{meta['row']}-{index}")
    pick = rng.choice
    topic, things, issue, action, item = BANK[meta["group"]]
    test, result = OBS[topic]
    name, peer = rng.sample(NAMES, 2)
    suffix = meta["position"] == "fim"
    prefix = pick(
        [
            f"# {topic}",
            f"## {topic} / {item}",
            f"# {topic} review",
            f"## {item.capitalize()}",
        ]
    )
    tail = pick(
        [
            f"\n\n{peer} will check the result tomorrow.",
            f"\n\nSee the {item} for details.",
            f"\n\nKeep the original {things} for comparison.",
        ]
    )
    slug = meta["group"]
    n = rng.randint(50, 760)
    k = pick(range(4))
    if meta["domain"] == "reports":
        p = rng.randint(6, 94)
        total = rng.choice([100, 200, 300, 400, 500, 600, 700, 800, 900, 1000])
        count = total * p // 100
        if k < 2:
            total = pick([200, 400, 600, 800])
            p = p + 0.5 if rng.random() < 0.75 else p
            count = int(total * p / 100)
            evidence = pick(
                [
                    f"The team inspected {total} {things} and approved {count}.",
                    f"| Reviewed | Approved |\n| ---: | ---: |\n| {total} | {count} |",
                    f"Out of {total} {things}, {count} passed inspection.",
                ]
            )
            if k == 0:
                start = pick(
                    [
                        "The approval rate was ",
                        "Share approved: ",
                        "The percentage that passed was ",
                        "**Approval rate** — ",
                    ]
                )
                target = str(p)
            else:
                start = pick(
                    [
                        "The proportion that did not pass was ",
                        "Share without approval: ",
                        "The remaining share was ",
                    ]
                )
                target = str(100 - p)
            if target in [str(total), str(count)]:
                return
            left = f"{prefix}\n\n{evidence}\n\n{start}"
            right = pick(["%.", "% of the sample."]) if suffix else ""
            answer = target if suffix else target + "%."
            tag = "rate"
        elif k == 2:
            b = rng.randint(4, 46)
            inc = pick([True, False])
            evidence = f"An earlier summary counted {n} {things}. " + (
                f"We then found {b} additional {things} that had been missed."
                if inc
                else f"The review identified {b} duplicate entries in that total."
            )
            left = f"{prefix}\n\n{evidence}\n\nThe corrected total is "
            answer = str(n + b if inc else n - b)
            right = f" {things}." if suffix else ""
            if not suffix:
                answer += f" {things}."
            tag = "correction"
        else:
            evidence = f"The review covered {n} {things}, all recorded during the first week of the month."
            left = f"{prefix}\n\n{evidence}\n\n## Scope\n\n"
            line = pick(
                [
                    f"Later {things} may follow a different pattern.",
                    f"The results may overstate how typical those {things} were.",
                    f"Drawing conclusions about all {things} would require a longer observation period.",
                    f"We need a second sample of {things} from later in the month.",
                    f"The remaining {things} are outside the scope of this report.",
                ]
            )
            answer = line
            right = tail if suffix else ""
            tag = "scope"
    elif meta["domain"] == "notes":
        if k < 2:
            intro = pick(
                [
                    f"{issue}. {peer} suggested we {action}.",
                    f"{issue}.\n\nDecision — {action.capitalize()}.",
                ]
            )
            form = pick(
                [
                    f"- [ ] {name} to ",
                    "Before the next meeting, ",
                    "Next time we should ",
                    f"- Follow up with {peer} and ",
                ]
            )
            left = f"{prefix}\n\n{intro}\n\n{form}"
            answer = pick(
                [
                    test,
                    f"{test} with a fresh sample",
                    f"{test} and compare notes",
                    f"{test} a second time",
                    f"{test} together",
                ]
            )
            right = pick([" before Friday.", " tomorrow.", "."]) if suffix else ""
            if not suffix:
                answer += "."
            tag = "next_action"
        elif k == 2:
            day = pick(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
            t = pick([8, 9, 10, 11, 13, 14, 15, 16])
            minutes = pick([10, 15, 20, 25, 30, 35, 40, 45, 50])
            left = f"{prefix}\n\n{day}'s session starts at {t:02d}:00. {name} needs {minutes} minutes to set up.\n\n- [ ] Have the room ready for setup by "
            answer = f"{t - 1:02d}:{60 - minutes:02d}"
            right = f" on {day}." if suffix else ""
            if not suffix:
                answer += f" on {day}."
            tag = "schedule"
        else:
            left = (
                f"{prefix}\n\n{issue}.\n\n- [x] Confirm the problem\n- [ ] Check that "
            )
            answer = result.replace(" should ", " will ")
            right = tail if suffix else ""
            tag = "unchecked"
    else:
        seq = rng.randint(2, 47)
        file = pick(
            [
                "guide",
                "chapter",
                "part",
                "page",
                "example",
                "section",
                "module",
                "lesson",
            ]
        )
        ver = rng.randint(2, 16)
        if k == 0:
            left = f"{prefix}\n\nThe current release is v{ver}. The previous release used `v{ver - 1}/{slug}.json`. The naming scheme is unchanged.\n\nFor this release, load "
            answer = f"`v{ver}/{slug}.json`"
            right = " from the same directory." if suffix else ""
            if not suffix:
                answer += "."
            tag = "version"
        elif k == 1:
            left = f"{prefix}\n\n### {file.title()} index\n\n- [{file.title()} {seq}]({slug}/{file}-{seq}.md)\n- [{file.title()} {seq + 1}]({slug}/{file}-{seq + 1}.md)\n- [{file.title()} {seq + 2}]("
            answer = f"{slug}/{file}-{seq + 2}.md"
            right = ")" if suffix else ""
            if not suffix:
                answer += ")"
            tag = "path"
        elif k == 2:
            key = item.replace(" ", "_")
            style = pick(["include", "enable", "show", "validate"])
            left = f"{prefix}\n\nFor command-line options, replace underscores in the setting name with hyphens and prepend two dashes. For example, `debug_mode` becomes `--debug-mode`.\n\nThe flag for `{style}_{key}` is "
            answer = f"`--{style}-{key.replace('_', '-')}`"
            right = "." if suffix else ""
            if not suffix:
                answer += "."
            tag = "flag"
        else:
            left = f"{prefix}\n\n{issue}. To check that the fix works, {test}.\n\nExpected result — "
            answer = result + "."
            right = tail if suffix else ""
            tag = "outcome"
    return {
        "left": left,
        "right": right,
        "answer": answer,
        "recipe": index,
        "task": tag,
    }


def extend(i, domain):
    rng = random.Random("night-4/" + domain + "/" + str(i))
    pick = rng.choice
    topic, things, issue, action, item = pick(scenario_bank("train"))
    test, _outcome = OBS[topic]
    slug = topic.lower().replace(" ", "-")
    owner, author, alt = rng.sample(NAMES, 3)
    a, b, _c = rng.sample(range(101, 900), 3)
    month, period = rng.sample(MONTHS, 2)
    head = pick(
        [
            f"# {topic}",
            f"## {cap(item)}",
            f"# {topic}: {month}",
            f"# {month}\n\n## {topic}",
        ]
    )
    issue_md = pick(
        [f"{issue}.", f"**Problem** — {issue}.", f"> {issue}.\n\nWe plan to {action}."]
    )
    target = ""
    negative = ""
    cue = ""
    suffix = ""
    family = ""
    eof = rng.random() < 0.30
    if domain == "docs":
        name = pick(
            [
                "guide",
                "guidebook",
                "index",
                "helper",
                "sample",
                "map",
                "config",
                "preview",
                "catalog",
                "details",
                "entry",
                "checks",
                "part",
                "section",
                "draft",
            ]
        )
        mode = pick(
            [
                "--export",
                "--print",
                "--show",
                "--new",
                "--preview",
                "--read",
                "--check",
                "--diff",
            ]
        )
        ext = pick(["md", "txt", "toml", "yaml", "json"])
        family = pick(
            ["change", "switch", "link", "explain", "explain", "syntax", "syntax"]
        )
        if family == "change":
            old = f"{slug}-{a}.{ext}"
            new = f"{slug}-{b}.{ext}"
            notes = [
                f"The working copy is `{new}`.",
                f"The archived version is `{old}`.",
            ]
            rng.shuffle(notes)
            context = " ".join(notes) + f"\n\n{issue_md}"
            cue = pick(
                [
                    "To edit the current version, open ",
                    "Start from the active file, ",
                    "Make your changes in ",
                ]
            )
            target, negative = f"`{new}`", f"`{old}`"
            suffix = pick([".", f" before you {test}.", " and save a copy."])
        elif family == "switch":
            context = f"The program accepts `{mode}` followed by a {name} number. To inspect {name} {a}, use `{slug} {mode} {a}`."
            cue = f"For {name} {b}, run "
            target = f"`{slug} {mode} {b}`"
            negative = f"`{slug} {mode} {a}`"
            suffix = " from the same directory."
        elif family == "link":
            context = f"Keep {name} files under `{slug}/`. For instance, {name} {a} lives at `{slug}/{a}.md`."
            cue = f"- [{name.title()} {b}]("
            target = f"{slug}/{b}.md"
            negative = f"{slug}/{a}.md"
            suffix = ")"
            if eof:
                target += ")"
                negative += ")"
        elif family == "syntax":
            # Delimiter and suffix ownership. Visible context determines what remains to generate.
            mode2 = pick(["list", "option", "flag", "name"])
            if mode2 == "list":
                context = f"## {name.title()}\n\n{a}. Open the {item}.\n{a + 1}. Select the {name}."
                cue = ""
                target = str(a + 2)
                negative = str(a + 1)
                suffix = f". Save your changes to the {item}."
                eof = False
            elif mode2 == "option":
                context = f"The default is `{name} = {a}`. Increase it by {b} to accommodate the larger batch."
                cue = f"In the settings file, enter `{name} = "
                target = str(a + b)
                negative = str(a)
                suffix = "`."
                if eof:
                    target += "`."
                    negative += "`."
            elif mode2 == "flag":
                context = f"Use `--{name}` to enable the {name}. To disable any feature, prefix its name with `no-` after the dashes."
                cue = f"To turn the {name} off, pass "
                target = f"`--no-{name}`"
                negative = f"`--{name}`"
                suffix = "."
            else:
                context = f"Keep file names in lower case. Replace spaces with hyphens. Use the `.{ext}` extension for every entry."
                cue = f"For “{topic}”, save the file as "
                target = f"`{slug}.{ext}`"
                negative = f"`{topic}.{ext}`"
                suffix = "."
        else:
            context = issue_md + f"\n\nThe workaround is to {action}."
            cue = pick(
                [
                    "To verify that the workaround helps, ",
                    "To check the result, ",
                    "As a final check, ",
                    "You can confirm the change if you ",
                ]
            )
            target = test
            negative = action
            suffix = f" and compare the {item} with the original."
    elif domain == "notes":
        family = pick(
            [
                "assign",
                "reschedule",
                "actions",
                "actions",
                "reschedule",
                "checklist",
                "checklist",
                "combine",
                "minutes",
                "minutes",
                "agenda",
                "agenda",
                "defer",
                "defer",
            ]
        )
        if family == "assign":
            context = pick(
                [
                    f"{owner} agreed to {test}. {author} will collect the results.",
                    f"{author} volunteered to check the {item} after {owner} completes the trial.",
                ]
            )
            cue = (
                "Who is responsible for the "
                + ("trial" if "trial" in context else "initial check")
                + "? "
            )
            target = owner
            negative = author
            suffix = f".\n\nQuestions go to {alt}."
        elif family == "reschedule":
            h1, h2 = rng.sample(range(8, 18), 2)
            t1 = f"{h1:02d}:{pick([0, 15, 30, 45]):02d}"
            t2 = f"{h2:02d}:{pick([0, 15, 30, 45]):02d}"
            day = pick(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
            role = pick(
                [
                    "call",
                    "review",
                    "demo",
                    "workshop",
                    "walkthrough",
                    "check-in",
                    "planning session",
                    "sync",
                ]
            )
            context = pick(
                [
                    f"The {role} on {day} was rescheduled from {t1} to {t2}.",
                    f"We confirmed {t2} for the {role}. Ignore the earlier booking for {t1}.",
                    f"| Event | Original time | New time |\n| --- | --- | --- |\n| {role.title()} | {t1} | {t2} |",
                ]
            )
            cue = pick(
                [
                    f"- [ ] Tell {owner} the {role} now starts at ",
                    "**Updated start** — ",
                    f"Join the {role} at ",
                ]
            )
            target = t2
            negative = t1
            suffix = pick(
                [".", f" and bring the {item}.", f".\n\n{author} will take minutes."]
            )
        elif family == "checklist":
            context = f"{owner} finished the first review. {author} is responsible for testing the proposed fix. {issue}.\n\n- [x] {owner} — review the {item}"
            cut = test.rfind(" ")
            cue = "- ["
            target = f" ] {author} — {test[:cut]}"
            negative = f" ] {owner} — review the {item}"
            suffix = test[cut:]
            if eof:
                target += suffix
        elif family == "minutes":
            h1 = rng.randint(8, 16)
            m1 = pick([0, 5, 15, 20, 30, 45, 50])
            delta = pick([10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 75, 90])
            t = h1 * 60 + m1 + delta
            start = f"{h1:02d}:{m1:02d}"
            context = pick(
                [
                    f"Our {item} review starts at {start}. We have {delta} minutes.",
                    f"**Start** — {start}  \n**Duration** — {delta} minutes",
                    f"{owner} booked a {delta}-minute slot starting at {start}.",
                ]
            )
            cue = pick(
                ["Expected end time — ", "Wrap up by ", "- [ ] Leave the room by "]
            )
            target = f"{t // 60:02d}:{t % 60:02d}"
            negative = start
            suffix = "."
        elif family == "agenda":
            seq = pick(["first", "second", "third", "fourth"])
            other = pick(
                [
                    "findings",
                    "feedback",
                    "changes",
                    "corrections",
                    "questions",
                    "suggestions",
                ]
            )
            context = f"{author} will take the {seq} pass through the {item}. {owner} will review the {other} afterward."
            cue = pick([f"- [ ] Send the {item} to ", "- [ ] Ask "])
            target = (
                f"{author} for the {seq}"
                if cue.endswith("to ")
                else f"{author} to do the {seq}"
            )
            negative = target.replace(author, owner)
            suffix = f" pass.\n- [ ] Send the {other} to {owner}."
            if eof:
                target += " pass."
                negative += " pass."
        elif family == "defer":
            context = pick(
                [
                    f"{issue}. We postponed the next release. {owner} will test the fix this week.",
                    f"{owner} can verify the change now. Publication must wait. The proposed solution is to {action}.",
                ]
            )
            cue = pick(["Still on the schedule this week — ", "- [ ] This week, "])
            target = test + " with " + owner
            negative = "publish the changes"
            suffix = "."
        elif family == "combine":
            context = (
                f"{author} reviewed the first {a} {things}. {owner} took the next {b}."
            )
            cue = "We have now gone through "
            target = str(a + b)
            negative = str(b)
            suffix = f" {things} in all."
            if eof:
                target += suffix
                negative += suffix
        else:
            context = f"{issue}. {owner} proposed a fix.\n\n- [x] Reproduce the problem\n- [ ] {cap(action)}"
            cue = pick(
                [f"- [ ] Ask {author} to ", "- [ ] Next, ", "- [ ] Once that is done, "]
            )
            target = test
            negative = action
            suffix = f" with the revised {item}."
    else:
        family = pick(
            [
                "rates",
                "rates",
                "rates",
                "totals",
                "totals",
                "interpret",
                "scope",
                "changes",
                "exclude",
                "compare",
            ]
        )
        if family == "rates":
            p = pick(
                [
                    5,
                    10,
                    15,
                    20,
                    25,
                    30,
                    35,
                    40,
                    45,
                    50,
                    55,
                    60,
                    65,
                    70,
                    75,
                    80,
                    85,
                    90,
                    95,
                ]
            )
            total = pick(
                [
                    40,
                    60,
                    80,
                    120,
                    140,
                    160,
                    180,
                    200,
                    220,
                    240,
                    260,
                    280,
                    300,
                    320,
                    360,
                    400,
                    500,
                    600,
                    800,
                    1000,
                ]
            )
            passed = total * p // 100
            assert passed != p
            context = pick(
                [
                    f"We inspected {total} {things}. Of these, {passed} met the criteria.",
                    f"| Checked | Passed |\n| ---: | ---: |\n| {total} | {passed} |",
                    f"{passed} out of {total} {things} passed inspection.",
                    f"The review covered {total} {things}, including {passed} that met the standard.",
                ]
            )
            cue = pick(
                [
                    "The pass rate was ",
                    "The share meeting the standard was ",
                    "**Success rate** — ",
                    "Proportion meeting the criteria: ",
                ]
            )
            target = str(p)
            negative = str(passed)
            suffix = pick(["%.", f"% of all {things} checked.", "% in this sample."])
            if eof:
                target += "%."
                negative += "%."
        elif family == "exclude":
            period2 = pick(
                [
                    "after the deadline",
                    "before registration",
                    "outside the study window",
                    "after the cutoff",
                    "during the outage",
                    "after closing",
                    "before the test began",
                ]
            )
            context = f"We removed all {things} recorded {period2}. All other {things} remained in the sample."
            cue = "The analysis excludes only "
            target = f"{things} logged {period2}"
            negative = f"all {things}"
            suffix = "."
        elif family == "compare":
            context = f"| Month | Count |\n| --- | ---: |\n| {month} | {a} |\n| {period} | {b} |"
            higher = rng.choice([True, False])
            cue = "The " + ("higher" if higher else "lower") + " count was recorded in "
            target = f"{month} with a total of {a}"
            negative = f"{period} with a total of {b}"
            suffix = "."
            if (a > b) != higher:
                target, negative = negative, target
        elif family == "totals":
            b = rng.randint(3, 80)
            context = pick(
                [
                    f"Of the {a} {things}, {b} were outside the scope of our study.",
                    f"The initial count of {a} {things} included {b} that needed to be excluded.",
                ]
            )
            cue = "After exclusions, we analyzed "
            target = str(a - b)
            negative = str(a)
            suffix = f" {things}."
            if eof:
                target += suffix
                negative += suffix
        elif family == "changes":
            context = (
                f"In {month}, we processed {a} {things}. In {period}, we processed {b}."
            )
            cue = f"The absolute difference between {month} and {period} was "
            target = str(abs(a - b))
            negative = str(b)
            suffix = f" {things}."
            if eof:
                target += suffix
                negative += suffix
        elif family == "scope":
            context = f"We examined the {things} listed in the {item} for {month}. Older material was unavailable.\n\n## Limitations"
            cue = pick(
                [
                    "Our findings apply only to ",
                    "This analysis is limited to ",
                    "We can draw conclusions only about ",
                ]
            )
            target = f"the {things} recorded in {month}"
            negative = f"the {item}"
            suffix = ", even if earlier records become available."
        else:
            context = f"{issue}. The review team recommended that we {action}.\n\n### Verification"
            cue = "The next test should "
            target = test
            negative = issue
            suffix = " under the revised procedure."
    left = (
        head
        + "\n\n"
        + context
        + "\n"
        + ("" if family in ["checklist", "actions"] or cue == "" else "\n")
        + cue
    )
    if eof:
        suffix = ""
        if family not in ("link", "checklist", "actions") and not target.endswith("."):
            target += "."
            negative += "."
    if target == negative or not target.strip() or "\n" in target:
        return
    return {
        "left": left,
        "answer": target,
        "right": suffix,
        "domain": domain,
        "task": family,
        "negative": negative,
        "origin": "authored",
        "scenario": slug,
        "recipe": i,
    }


def proposals(domain, task, i, eof):
    key = "paired-v1-" + domain + task + str(i) + str(eof)
    rng = random.Random(key)
    pick = rng.choice
    topic, things, issue, action, item = pick(scenario_bank("train"))
    test, outcome = OBS[topic]
    slug = topic.lower().replace(" ", "-")
    owner, author, _alt = rng.sample(NAMES, 3)
    month = pick(MONTHS)
    a, b, _c = rng.sample(range(21, 216), 3)
    title = pick(
        [
            f"# {topic}",
            f"## {month} — {topic}",
            f"### {cap(item)}",
            f"# {month}\n\n## {topic}",
        ]
    )
    before = title + "\n\n"

    def assemble(sides):
        rng.shuffle(sides)
        for j, (l, t, r) in enumerate(sides):
            assert bool(r) != eof
            yield {
                "domain": domain,
                "task": task,
                "recipe": i,
                "origin": "authored pair",
                "scenario": slug,
                "pair": sha(key.encode()),
                "left": before + l,
                "answer": t,
                "right": r,
                "negative": sides[1 - j][1],
            }

    if task == "path":
        before += (
            pick(
                [
                    f"Use `{slug}/v{a}/en.md` for the English manual. Localized copies use the same directory and a two-letter language code.",
                    f"Under `{slug}/v{a}/`, each language has its own file, such as `en.md` for English.",
                ]
            )
            + "\n\n"
        )
        langs = rng.sample(
            [
                ("Dutch", "nl"),
                ("French", "fr"),
                ("Japanese", "ja"),
                ("Portuguese", "pt"),
                ("German", "de"),
                ("Finnish", "fi"),
                ("Italian", "it"),
                ("Korean", "ko"),
            ],
            2,
        )
        yield from assemble(
            [
                (
                    f"- [{name} ({code})](",
                    f"{slug}/v{a}/{code}.md" + (")" if eof else ""),
                    "" if eof else ")",
                )
                for name, code in langs
            ]
        )
    if task == "list":
        n = pick(
            [
                1,
                2,
                3,
                4,
                5,
                6,
                7,
                8,
                9,
                10,
                11,
                12,
                13,
                14,
                15,
                16,
                17,
                18,
                19,
                20,
                29,
                30,
                49,
                50,
                99,
                100,
                101,
                109,
                120,
                201,
                300,
                500,
            ]
        )
        intro, second = rng.sample(
            [
                "Read the instructions",
                "Confirm the settings",
                "Save a copy",
                "Print a summary",
                "Record the version",
                "Select a sample",
                "Start a new trial",
                "Check the date",
                "Review the changes",
                "Open the workspace",
            ],
            2,
        )
        yield from assemble(
            [
                (f"{v}. {intro}.\n{v + 1}. {second}.\n", str(v + 2), f". {cap(test)}.")
                for v in (n, a)
            ]
        )
    if task == "offset":
        before += f"The example below uses page {a}. Each page covers {b} entries. Page numbers begin at 1.\n\n"
        noun = pick(["page", "chapter", "part"])
        before = before.replace("page", noun).replace("Page", noun.title())
        yield from assemble(
            [
                (
                    f"For the {word} {noun}, use `--{noun}=",
                    str(a + j) + ("`." if eof else ""),
                    "" if eof else "`.",
                )
                for j, word in [(-1, "previous"), (1, "next")]
            ]
        )
    if task == "option":
        name = pick(
            [
                "local",
                "plain",
                "short",
                "text",
                "verbose",
                "json",
                "raw",
                "color",
                "headers",
                "quiet",
                "debug",
                "details",
                "force",
                "status",
                "html",
            ]
        )
        before += f"Use `--{name}` to switch the feature on and `--no-{name}` to switch it off.\n\nThe following commands use the tool `{slug}` to check the {item}.\n\n"
        yield from assemble(
            [
                (
                    f"To {word} the feature for run {a}, enter `{slug} ",
                    f"--{x}{name}",
                    f" {a}`.",
                )
                for x, word in [("", "enable"), ("no-", "disable")]
            ]
        )
    if task == "events":
        minutes = pick([5, 10, 15, 20, 25, 30, 35, 40, 45])
        start = 60 * rng.randint(9, 17) + rng.randint(0, 11) * 5
        fmt = lambda t: f"{t // 60:02d}:{t % 60:02d}"
        before += f"{owner} has a call with {author} at {fmt(start)}. {author} needs {minutes} minutes to prepare. {owner} will follow up {minutes} minutes after the call begins.\n\n"
        yield from assemble(
            [
                (
                    f"- [ ] Remind {who} {when} the call at ",
                    fmt(start + j) + ("." if eof else ""),
                    "" if eof else " local time.",
                )
                for who, j, when in [
                    (author, -minutes, "before"),
                    (owner, minutes, "after"),
                ]
            ]
        )
    if task == "booking":
        t1, t2 = rng.sample(range(32, 75), 2)
        fmt = lambda x: f"{x // 4:02d}:{(x % 4) * 15:02d}"
        when = pick(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        before += f"| Day | Cancelled slot | Confirmed slot |\n| --- | --- | --- |\n| {when} | {fmt(t1)} | {fmt(t2)} |\n\n"
        yield from assemble(
            [
                (
                    f"- [ ] {verb} the {when} reservation for ",
                    fmt(t),
                    f" in {owner}’s calendar.",
                )
                for verb, t in [("Remove", t1), ("Keep", t2)]
            ]
        )
    if task == "task":
        before += f"{issue}. The plan is to {action}. {owner} will check the result.\n\n- [x] Review the {item}\n"
        yield from assemble(
            [
                (f"- [ ] {cue} ", f"{x}" + ("." if eof else ""), "" if eof else ".")
                for cue, x in [
                    (f"Ask {owner} to", test),
                    ("After the fix, the expected outcome is that", outcome),
                ]
            ]
        )
    if task == "due":
        value = rng.randint(2, 11)
        before += f"{owner} recorded {a} {things}. The tally is still provisional.\n\n"
        yield from assemble(
            [
                (
                    f"After {word} {value} {things}, we have ",
                    str(a + j) + (f" {things}." if eof else ""),
                    "" if eof else " in the register.",
                )
                for word, j in [("removing", -value), ("adding", value)]
            ]
        )
    if task in ("pct", "units"):
        rate = rng.randint(2, 48)
        n = pick([200, 300, 400, 500, 600, 700, 800, 900, 1000, 1200])
        v = n * rate // 100
        before += (
            pick(
                [
                    f"| Total | Accepted |\n| ---: | ---: |\n| {n} | {v} |",
                    f"The team marked {v} of the {n} {things} as accepted.",
                    f"We reviewed {n} {things} in {month} and accepted {v}.",
                ]
            )
            + "\n\n"
        )
        if task == "pct":
            yield from assemble(
                [
                    (
                        f"**{word}** — ",
                        str(k) + ("%" if eof else ""),
                        "" if eof else "% of the total.",
                    )
                    for word, k in [("Accepted", rate), ("Not accepted", 100 - rate)]
                ]
            )
        else:
            cue = pick(
                [
                    "The team accepted ",
                    "In total, we accepted ",
                    "The accepted group included ",
                ]
            )
            yield from assemble(
                [(cue, str(v), f" {things}."), (cue, str(rate), "% of the sample.")]
            )
    if task == "balance":
        before += (
            f"We reviewed {a} {things} in the morning and {b} in the afternoon.\n\n"
        )
        yield from assemble(
            [
                (
                    f"**{word}** — ",
                    str(k) + (f" {things}" if eof else ""),
                    "" if eof else f" {things}.",
                )
                for word, k in [("Total", a + b), ("Absolute difference", abs(a - b))]
            ]
        )
    if task == "limit":
        areas = rng.sample(
            [
                "west",
                "east",
                "north",
                "south",
                "central",
                "coastal",
                "mountain",
                "inland",
                "southern",
                "northern",
            ],
            2,
        )
        before += f"We have records from two districts. Only one district provided data on {things} for {month}.\n\n"
        yield from assemble(
            [
                (
                    f"The {s} district supplied the figures. {author} verified that they cover all {things} in that district.\n\nThe results apply only to ",
                    f"the {s} district in {month}" + ("." if eof else ""),
                    "" if eof else ".",
                )
                for s in areas
            ]
        )
