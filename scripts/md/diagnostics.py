"""Two authored, paired evaluation panels. Disjoint from the training rows."""

import random


def cases():
    rand = random.Random(340102)
    pairs = []

    def add(group, a, b):
        assert a[1] != b[1] and (a[0], a[2]) != (b[0], b[2])
        for variant, (left, target, right) in enumerate([a, b]):
            pairs.append(
                {
                    "id": f"{group}-{len(pairs) // 2:03d}-{variant}",
                    "group": group,
                    "answer": target,
                    "left": left,
                    "right": right,
                }
            )

    for i in range(12):
        # Identical context before the question. Different suffixes demand a copy or computation.
        pct = rand.choice([15, 20, 25, 30, 35, 40, 45, 55, 60, 65, 70, 75, 80, 85])
        n = rand.choice([60, 120, 160, 180, 220, 240, 260, 320, 400])
        a = n * pct // 100
        item = [
            "ballots",
            "vouchers",
            "invitations",
            "permits",
            "reservations",
            "tokens",
            "coupons",
            "passes",
            "badges",
            "tickets",
            "applications",
            "credits",
        ][i]
        head = f"# Reconciliation {i + 1}\n\nOf the {n} {item} issued, {a} were returned.\n\nReturned: "
        add(
            "units", (head, str(a), f" {item}."), (head, str(pct), "% of those issued.")
        )
        # Correct answer should follow values, not table order.
        x, y = rand.sample(
            [
                "Leila",
                "Jon",
                "Erik",
                "Rina",
                "Joan",
                "Milton",
                "Xavi",
                "Min",
                "Tori",
                "Luca",
                "Cal",
                "Gabe",
                "Ruth",
                "Mia",
            ],
            2,
        )
        role = [
            "sound",
            "lights",
            "registration",
            "video",
            "cleanup",
            "badges",
            "posters",
            "parking",
            "accessibility",
            "seating",
            "signs",
            "transport",
        ][i]

        def who(x, y, role=role):
            return (
                f"## Festival crew\n\n| Task | Lead |\n| --- | --- |\n| {role.title()} | {x} |\n| Stage | {y} |\n\nFor questions about {role}, ask ",
                "" + x,
                ".",
            )

        add("owner", who(x, y), who(y, x))
        # Corrections with plausible stale values, balanced order.
        u, v = rand.sample(range(11, 86), 2)

        def rev(u, v, i=i):
            revs = [f"Superseded estimate: {u}", f"Approved estimate: {v}"]
            if i % 2:
                revs.reverse()
            return (
                f"### Capacity / Room {chr(65 + i)}\n\n"
                + "\n".join(revs)
                + "\n\nUse the approved figure of ",
                str(v),
                " seats for planning.",
            )

        add("correction", rev(u, v), rev(v, u))
        # Relative paths requested in two different sections.
        name = [
            "feeds",
            "panels",
            "streams",
            "shapes",
            "badges",
            "sorting",
            "payment",
            "tablet",
            "zones",
            "checklists",
            "mapping",
            "replies",
        ][i]

        def link(k, name=name):
            return (
                f"# {name.title()}\n\n- [Old guide](v1/{name}.md)\n- [New guide](v2/{name}.md)\n\nRead the [{k} guide](",
                f"v{1 if k == 'old' else 2}/{name}.md",
                ") before continuing.",
            )

        add("links", link("old"), link("new"))
        a, b = rand.sample(range(13, 49), 2)

        def balance(a, b, i=i):
            return (
                f"# South depot · {i + 1}\n\nOpening stock was {a + b} crates. We sent {a} to the coast.\n\nThat leaves ",
                str(b),
                " crates in the depot.",
            )

        add("subtract", balance(a, b), balance(b, a))

        # Ordinal list structure demands a novel number rather than a repeat.
        def sequence(k, name=name):
            return (
                f"# {name.title()} checklist\n\n{k}. Check the draft.\n{k + 1}. Attach the diagram.\n",
                str(k + 2),
                ". Ask for approval.",
            )

        add("sequence", sequence(i + 1), sequence(i + 20))
    return pairs


def panel():
    rng = random.Random(121265)
    for i, stem in enumerate(
        [
            "copper",
            "paper",
            "indigo",
            "silver",
            "iron",
            "lilac",
            "ash",
            "stone",
            "nickel",
            "zinc",
            "wood",
            "silk",
        ]
    ):
        serial = 100 + i
        old, new = rng.sample(range(251, 400), 2)
        dir1, dir2 = rng.sample(
            [
                "vault",
                "staging",
                "drafts",
                "rendered",
                "exports",
                "guides",
                "dist",
                "compiled",
                "assets",
                "public",
            ],
            2,
        )
        name1, name2 = rng.sample(
            [
                "Anika",
                "Felix",
                "Perry",
                "Alix",
                "Ron",
                "Joy",
                "Alvin",
                "Nia",
                "Mei",
                "Kev",
                "Drew",
                "Maya",
                "Benji",
                "Eve",
                "Devin",
                "Lauren",
                "Kit",
                "Bert",
            ],
            2,
        )

        def pair(group, domain, lines, serial=serial):
            assert lines[0][1] != lines[1][1]
            pairname = group + str(serial)
            for j, (left, answer, right) in enumerate(lines):
                yield {
                    "group": group,
                    "domain": domain,
                    "pair": pairname,
                    "id": pairname + "-" + str(j),
                    "left": left,
                    "answer": answer,
                    "right": right,
                }

        # Choose a directory based only on the text after the cursor.
        opening = f"### {stem.title()} packaging\n\nEditable diagrams live in `{dir1}`. The build writes ready-to-print PDFs to `{dir2}`.\n\nIn the project root, type `cd "
        yield from pair(
            "destinations",
            "docs",
            [
                (opening, dir1, "` to modify a diagram."),
                (opening, dir2, "` to collect the finished PDFs."),
            ],
        )
        # Infer a new path, guarded against copying the old page number.
        stem2 = stem + "-field"
        opening = (
            f"## {stem.title()} area\n\n[Page {serial}](./{stem2}/p{serial}.html)\n\n"
        )
        yield from pair(
            "filenames",
            "docs",
            [
                (opening + f"[Page {v}](./", f"{stem2}/p{v}.html", ")")
                for v in [old, new]
            ],
        )
        # Change the decision in the minutes. Last mention and correct person are balanced.
        opening = f"#### {stem.title()} panel\n\n- Facilitator — {name1}\n- Rapporteur — {name2}\n\n"
        yield from pair(
            "minutes",
            "notes",
            [
                (
                    opening
                    + f"The {'facilitator' if j == 0 else 'rapporteur'} will circulate the handout.\n\n- [ ] Send the master copy to ",
                    v,
                    " for distribution.",
                )
                for j, v in enumerate([name1, name2])
            ],
        )
        # Time arithmetic around a deliberately misleading time and a fixed appointment.
        start = rng.choice(range(11, 18)) * 60 + rng.choice([0, 10, 15, 20, 30, 45])
        diff = rng.choice([10, 20, 25, 30, 35, 40, 45, 50])

        def fmt(t):
            return f"{t // 60:02d}:{t % 60:02d}"

        opening = f"### {stem.title()} rehearsal\n\nThe old reservation for {fmt(start + 90)} was cancelled. The performance is at {fmt(start)}.\n\n"
        yield from pair(
            "offsets",
            "notes",
            [
                (
                    opening
                    + f"Meet backstage {diff} minutes {word} the performance.\n\n- [ ] Gather at ",
                    fmt(v),
                    " sharp.",
                )
                for word, v in [("before", start - diff), ("after", start + diff)]
            ],
        )
        # Keep words and table fixed, swap the units.
        n = rng.choice([50, 150, 250, 350, 450, 650])
        pct = rng.choice([12, 16, 24, 32, 36, 40, 56, 64, 72, 76, 84, 88, 92])
        k = n * pct // 100
        opening = f"# {stem.title()} inspection\n\n| Delivered | Damaged |\n| ---: | ---: |\n| {n} | {k} |\n\nDamage affected "
        yield from pair(
            "quantities",
            "reports",
            [(opening, str(k), " pieces."), (opening, str(pct), "% of deliveries.")],
        )
        # Interpret a correction expressed in words. Neither prior count is correct.
        adjustment = rng.randint(11, 39)
        baseline = rng.randint(700, 900)
        opening = f"### {stem.title()} inventory\n\nThe quarterly ledger lists {baseline} spools. "
        yield from pair(
            "corrections",
            "reports",
            [
                (
                    opening
                    + f"The ledger {verb} the true number by {adjustment}.\n\n**Corrected inventory** — ",
                    str(ans),
                    " spools.",
                )
                for verb, ans in [
                    ("overstates", baseline - adjustment),
                    ("understates", baseline + adjustment),
                ]
            ],
        )
