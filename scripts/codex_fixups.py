#!/usr/bin/env python3
"""Wording fixes for Codex-variant skills that a blanket $ARGUMENTS substitution gets wrong.

Usage: codex_fixups.py SKILL_NAME PATH_TO_CODEX_SKILL_MD

Each entry is (text the sed pass produces, replacement). A missing target is an
error, so an upstream rewording shows up here instead of shipping a broken sentence.
"""
import sys
from pathlib import Path

ASK_ONE = "If no ticker or company is provided, ask for one before proceeding."
ARGS = "`the ticker(s) named in the user's request`"

FIXUPS = {
    "bom": [(
        f"Parse {ARGS}: the first token is the ticker; what follows is the product, and optionally",
        "From the user's request, take the ticker, the product, and optionally",
    )],
    "screen": [
        (f"Split {ARGS} into:", "Split the user's request into:"),
        (ASK_ONE, "If the request names no tickers and no seed company, ask for a ticker list "
                  "or one representative company before proceeding."),
    ],
    "knowledge-base": [
        (ASK_ONE, "If no topic (a company, industry or theme) is provided, ask for one before proceeding."),
        ("when the user passes `refresh`", "when the user asks to refresh it"),
    ],
    "thesis-tracker": [(
        "The first argument is the ticker. Any remaining text is the user's thesis in their own words.",
        "The company is the ticker named in the request. Any thesis text the user gives is their "
        "thesis in their own words.",
    )],
    "merger-model": [
        (ASK_ONE, "If either the acquirer or the target is missing, ask for it before proceeding."),
        ("The first ticker is the **Acquirer** and the second is the **Target**.",
         "The **Acquirer** is the company the user names as the buyer (by default, the first named); "
         "the **Target** is the other."),
    ],
    "industry": [(
        ASK_ONE, "If fewer than two tickers are provided, ask for the companies to compare before proceeding.",
    )],
}


def main() -> None:
    skill, path = sys.argv[1], Path(sys.argv[2])
    text = path.read_text()
    for old, new in FIXUPS.get(skill, []):
        if text.count(old) != 1:
            sys.exit(f"codex_fixups: {skill}: expected exactly one match for: {old!r} "
                     f"(found {text.count(old)})")
        text = text.replace(old, new)
    if "`the ticker(s) named in the user's request`" in text:
        sys.exit(f"codex_fixups: {skill}: a backticked $ARGUMENTS substitution is left; add a fixup")
    path.write_text(text)


if __name__ == "__main__":
    main()
