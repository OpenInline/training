"""Identify close reuse in the fixed Markdown training set."""

import re


def words(s):
    return re.findall(r"\w+", s.casefold())


def contains(needle, hay):
    return bool(needle) and " " + " ".join(needle) + " " in " " + " ".join(hay) + " "


def measures(left_text, right_text, a):
    core = a.strip().removesuffix(".").strip("`")
    pattern = r"(?<!\w)" + re.escape(core) + r"(?!\w)"
    left = bool(re.search(pattern, left_text))
    right = bool(re.search(pattern, right_text))
    codes = re.findall(r"(?<!`)`([^`\n]+)`(?!`)", left_text)
    before = words(left_text)
    after = words(right_text)
    value = words(a)

    # Detect whitespace, punctuation or case variants and almost-verbatim phrases.
    def near(seq):
        if len(value) < 4:
            return False
        n = max(4, (len(value) * 3 + 3) // 4)
        return any(contains(value[i : i + n], seq) for i in range(len(value) - n + 1))

    copy = any(contains(value, text) or near(text) for text in (before, after))
    return {
        "earlier": left,
        "later_only": right and not left,
        "last_code": bool(codes and codes[-1] == core),
        "copy": copy,
    }
