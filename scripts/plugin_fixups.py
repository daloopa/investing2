#!/usr/bin/env python3
"""Final pass over a plugin repo after sync_plugin.sh has written its skills.

Usage: plugin_fixups.py PROJECT_DIR PLUGIN_DIR

1. Descriptions. Each skill's frontmatter description is copied from this repo's
   skill, so the "Use when ... Don't use for ..." boundaries survive the Phase 2
   rewrite. The sync stops if a description lacks either clause or runs past
   1,024 characters.
2. Text that is right here but wrong in a plugin. The plugins ship no `update`
   skill and no `infra/` scripts, so those passages are reworded. Each entry is
   (old, new); an entry that matches nothing is an error, so an upstream
   rewording shows up here instead of shipping the old text.

`skills/setup/` is maintained in each plugin repo and is left alone.
"""
import re
import sys
from pathlib import Path

DESCRIPTION_LIMIT = 1024

FIXES = [
    ("The context is saved as JSON so `/update` can detect and diff a new quarter",
     "The context is saved as JSON so a later `/research-note` run can detect and diff a new quarter"),
    ("| For `/update` |", "| For a later refresh |"),
    ("| Existing coverage that a new quarter has made stale | `/update` |",
     "| Existing coverage that a new quarter has made stale | `/knowledge-base {TICKER} refresh`, "
     "or re-run `/research-note` |"),
    ("The renderer runs Chrome with its sandbox disabled, so the page must load nothing from the network.",
     "The deck must open and print correctly offline, so the page loads nothing from the network."),
    ("3. Render: `python infra/deck_renderer.py --input reports/{TICKER}_deck.html "
     "--output reports/{TICKER}_deck.pdf`. Confirm the PDF exists and its page count equals the slide count. "
     "If rendering fails or times out, report the error; the HTML remains usable in a browser.",
     "3. Deliver: the HTML file is the standalone output, and the user can print it to PDF from a browser. "
     "Only if `infra/deck_renderer.py` exists (project repo only), also render "
     "`python infra/deck_renderer.py --input reports/{TICKER}_deck.html --output reports/{TICKER}_deck.pdf` "
     "and confirm the PDF's page count equals the slide count. If the script is absent or rendering fails, "
     "say so and deliver the HTML."),
]

DESC = re.compile(r"(?m)^description:[ \t]*(.*)$")


def main() -> None:
    project, plugin = Path(sys.argv[1]), Path(sys.argv[2])
    skills = plugin / "skills"

    for skill_md in sorted(skills.glob("*/SKILL.md")):
        name = skill_md.parent.name
        if name == "setup":
            continue
        source = project / ".claude" / "skills" / name / "SKILL.md"
        if not source.is_file():
            sys.exit(f"plugin_fixups: {name}: no source skill in this repo")
        found = DESC.search(source.read_text())
        if not found:
            sys.exit(f"plugin_fixups: {name}: source skill has no description")
        line = found.group(0)
        if "Use when" not in line or "Don't use for" not in line or len(found.group(1)) > DESCRIPTION_LIMIT + 2:
            sys.exit(f"plugin_fixups: {name}: description needs 'Use when' and \"Don't use for\" "
                     f"within {DESCRIPTION_LIMIT} characters")
        text, n = DESC.subn(lambda _: line, skill_md.read_text(), count=1)
        if n != 1:
            sys.exit(f"plugin_fixups: {name}: plugin skill has no description line")
        skill_md.write_text(text)

    used = set()
    for path in sorted(skills.rglob("*.md")):
        text = path.read_text()
        fixed = text
        for old, new in FIXES:
            if old in fixed:
                fixed = fixed.replace(old, new)
                used.add(old)
        if fixed != text:
            path.write_text(fixed)
    stale = [old for old, _ in FIXES if old not in used]
    if stale:
        sys.exit("plugin_fixups: no match in %s for:\n  %s" % (plugin.name, "\n  ".join(stale)))
    print(f"  ✓ {plugin.name}: descriptions and plugin wording")


if __name__ == "__main__":
    main()
