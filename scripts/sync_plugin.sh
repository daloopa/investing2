#!/bin/bash
# Sync shared skill files from the project repo to the plugin repos.
# Targets BOTH plugin repos:
#   ../daloopa-plugin-claude — Claude Code plugin (direct copy / transform)
#   ../daloopa-plugin-codex  — Codex plugin (derived from the Claude version:
#                              no argument-hint frontmatter, no $ARGUMENTS placeholder;
#                              per-skill agents/openai.yaml files are left untouched)
# Phase 1: Copy building block skills + shared reference files
# Phase 2: Transform 5 deliverable skills via claude -p (adapt infra → plugin-compatible)
# Run from the project root: bash scripts/sync_plugin.sh

set -e

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
CLAUDE_PLUGIN_DIR="$PROJECT_DIR/../daloopa-plugin-claude"
CODEX_PLUGIN_DIR="$PROJECT_DIR/../daloopa-plugin-codex"
TRANSFORM_PROMPT="$PROJECT_DIR/scripts/transform_skill_prompt.md"

for dir in "$CLAUDE_PLUGIN_DIR" "$CODEX_PLUGIN_DIR"; do
    if [ ! -d "$dir" ]; then
        echo "Error: Plugin repo not found at $dir"
        echo "Clone the plugin repo first, then re-run this script."
        exit 1
    fi
done

# Derive the Codex-plugin variant of a BUILDING BLOCK skill from the Claude-plugin
# version. Codex skills have no argument-hint frontmatter and no $ARGUMENTS
# placeholder. Safe for Phase 1 skills only — they are tool-agnostic (HTML output).
# Phase 2 deliverable skills must NOT go through this (see adapt_codex_deliverable):
# they contain Claude-specific output mechanisms (React artifacts / SheetJS) that
# Codex cannot render and that were deliberately rewritten for Codex in that repo.
derive_codex_variant() {
    local src="$1"
    local dst="$2"
    mkdir -p "$(dirname "$dst")"
    sed -e '/^argument-hint:/d' \
        -e "s/specified by the user: \$ARGUMENTS/named in the user's request. If no ticker or company is provided, ask for one before proceeding./" \
        -e "s/\$ARGUMENTS/the ticker(s) named in the user's request/" \
        "$src" > "$dst"
    # Skills whose argument is not a single ticker need hand-written wording.
    python3 "$PROJECT_DIR/scripts/codex_fixups.py" "$(basename "$(dirname "$dst")")" "$dst"
}

# Adapt a Phase 2 DELIVERABLE skill for Codex via claude -p. Input is the freshly
# transformed Claude-plugin SKILL.md; output replaces Claude-specific mechanisms
# (React artifacts, SheetJS in-browser downloads) with Codex-compatible ones
# (Python/openpyxl or bundled tooling, saving to reports/). On any failure the
# existing Codex file is left untouched so known-good adaptations survive.
adapt_codex_deliverable() {
    local skill_name="$1"
    local src="$CLAUDE_PLUGIN_DIR/skills/$skill_name/SKILL.md"
    local dst="$CODEX_PLUGIN_DIR/skills/$skill_name/SKILL.md"

    local codex_prompt="Adapt the following Claude Code plugin SKILL.md for the Codex plugin. Apply ONLY these changes and reproduce every other sentence, table, formula and check character for character:
1. Remove the 'argument-hint:' line from the YAML frontmatter. Also remove any mention of a React artifact or SheetJS from the frontmatter description.
2. Replace \$ARGUMENTS phrasing: 'for the company specified by the user: \$ARGUMENTS' becomes 'for the company named in the user's request. If no ticker or company is provided, ask for one before proceeding.' (adapt grammar to the sentence). Where the text parses arguments by position ('first word of the arguments', 'free text after the ticker'), say the same thing about the user's request instead. Rewrite typed examples and next-step suggestions such as '/skill-name HGV' as plain-language requests ('Replicate my model for HGV').
3. Codex/ChatGPT cannot render Claude React artifacts. Replace any React artifact / SheetJS in-browser generation with: write a Python script (openpyxl) that builds the .xlsx and saves it under reports/. If no spreadsheet library can run, say so and give the data and the source list in the response instead (for a skill whose main output is a change list, say the change list is the deliverable).
4. Output file names. A workbook this skill builds from scratch keeps the file name the SKILL.md already gives it (for example {TICKER}_model.xlsx for build-model, {TICKERS}_comp_sheet.xlsx for comp-sheet), saved in reports/. Never invent a different default name. A skill that edits the user's own workbook saves a new copy named after the input file with a dated suffix (reports/{stem}_port_{YYYYMMDD}{ext} or reports/{stem}_audit_{YYYYMMDD}{ext}, keeping the input's own .xlsx or .xlsm extension) and never writes to the input file's path.
5. Where the Claude text says the workbook is 'uploaded or attached', say 'uploaded, attached, or given as a file path'. A file picker is not needed: the script opens the path.
6. Replace any warning that SheetJS drops formatting with this label and sentence, used identically wherever such a warning appears: label the file 'Generated copy: check charts, pivots and images'. openpyxl keeps cell values, formulas, fonts, fills and number formats, but drops charts, images and pivot tables, drops VBA unless the file is opened with keep_vba=True, and saves formulas without calculated values, so the user opens the file in Excel to recalculate. For the same reason, verify formula rows against values computed in the script rather than by reading the saved file back.
7. HTML deliverables are written to reports/ as files, exactly as the text already says. Do not change them to 'presented in the response'.
8. Do not add any sentence the changes above do not require.

## SKILL.md to adapt

$(cat "$src")

---

Return ONLY the adapted SKILL.md, starting with YAML frontmatter. No explanation or code fences."

    local codex_output
    local codex_exit=0
    codex_output=$(echo "$codex_prompt" | claude -p --model sonnet --max-turns 1 --no-session-persistence 2>/dev/null) || codex_exit=$?

    if [ $codex_exit -ne 0 ] || [ "${#codex_output}" -lt 500 ]; then
        echo "  ⚠ $skill_name — codex adaptation failed (exit $codex_exit, ${#codex_output} chars); existing codex file left untouched"
        PHASE2_WARNINGS=$((PHASE2_WARNINGS + 1))
        return 0
    fi
    if echo "$codex_output" | grep -q "React artifact\|SheetJS\|\$ARGUMENTS\|presented directly in the response"; then
        echo "  ⚠ $skill_name — codex adaptation still contains Claude-specific content; existing codex file left untouched"
        PHASE2_WARNINGS=$((PHASE2_WARNINGS + 1))
        return 0
    fi
    mkdir -p "$(dirname "$dst")"
    echo "$codex_output" > "$dst"
    echo "    ↳ codex variant adapted"
    return 0
}

if [ ! -f "$TRANSFORM_PROMPT" ]; then
    echo "Error: Transformation prompt not found at $TRANSFORM_PROMPT"
    exit 1
fi

# Check claude CLI is available
if ! command -v claude &> /dev/null; then
    echo "Error: 'claude' CLI not found. Install Claude Code first."
    exit 1
fi

TRANSFORM_RULES=$(cat "$TRANSFORM_PROMPT")
PHASE2_FAILURES=0
PHASE2_WARNINGS=0

# ─────────────────────────────────────────────────
# Phase 1: Copy building block skills (unchanged)
# ─────────────────────────────────────────────────
echo "Phase 1: Copying shared building block skills..."
echo ""

SHARED_SKILLS="tearsheet earnings-review earnings-prep earnings-flash bull-bear guidance-tracker industry inflection capital-allocation dcf comps precedent-transactions supply-chain unit-economics working-capital activism bom buyer-universe call-diff credit expert-synthesis football-field forensic knowledge-base lbo merger-model profile read-across reverse-dcf screen sotp thesis-tracker research-note ib-deck"

for skill in $SHARED_SKILLS; do
    src="$PROJECT_DIR/.claude/skills/$skill/SKILL.md"
    dst="$CLAUDE_PLUGIN_DIR/skills/$skill/SKILL.md"
    if [ -f "$src" ]; then
        mkdir -p "$(dirname "$dst")"
        cp "$src" "$dst"
        derive_codex_variant "$dst" "$CODEX_PLUGIN_DIR/skills/$skill/SKILL.md"
        # Per-skill reference files (e.g. bom/references, supply-chain/references)
        if [ -d "$PROJECT_DIR/.claude/skills/$skill/references" ]; then
            for plugin_dir in "$CLAUDE_PLUGIN_DIR" "$CODEX_PLUGIN_DIR"; do
                mkdir -p "$plugin_dir/skills/$skill/references"
                cp "$PROJECT_DIR/.claude/skills/$skill/references/"* "$plugin_dir/skills/$skill/references/"
            done
        fi
        echo "  ✓ $skill (claude + codex)"
    else
        echo "  ✗ $skill — source not found"
    fi
done

# Shared design system (identical in both plugin repos)
cp "$PROJECT_DIR/.claude/skills/design-system.md" "$CLAUDE_PLUGIN_DIR/skills/design-system.md"
cp "$PROJECT_DIR/.claude/skills/design-system.md" "$CODEX_PLUGIN_DIR/skills/design-system.md"
echo "  ✓ design-system.md (claude + codex)"
cp "$PROJECT_DIR/.claude/skills/kpi-taxonomy.md" "$CLAUDE_PLUGIN_DIR/skills/kpi-taxonomy.md"
cp "$PROJECT_DIR/.claude/skills/kpi-taxonomy.md" "$CODEX_PLUGIN_DIR/skills/kpi-taxonomy.md"
echo "  ✓ kpi-taxonomy.md (claude + codex)"
cp "$PROJECT_DIR/.claude/skills/report-template.html" "$CLAUDE_PLUGIN_DIR/skills/report-template.html"
cp "$PROJECT_DIR/.claude/skills/report-template.html" "$CODEX_PLUGIN_DIR/skills/report-template.html"
echo "  ✓ report-template.html (claude + codex)"
cp "$PROJECT_DIR/.claude/skills/valuation-conventions.md" "$CLAUDE_PLUGIN_DIR/skills/valuation-conventions.md"
cp "$PROJECT_DIR/.claude/skills/valuation-conventions.md" "$CODEX_PLUGIN_DIR/skills/valuation-conventions.md"
echo "  ✓ valuation-conventions.md (claude + codex)"
cp "$PROJECT_DIR/.claude/skills/metrics-definitions.md" "$CLAUDE_PLUGIN_DIR/skills/metrics-definitions.md"
cp "$PROJECT_DIR/.claude/skills/metrics-definitions.md" "$CODEX_PLUGIN_DIR/skills/metrics-definitions.md"
echo "  ✓ metrics-definitions.md (claude + codex)"
cp "$PROJECT_DIR/.claude/skills/earnings-methods.md" "$CLAUDE_PLUGIN_DIR/skills/earnings-methods.md"
cp "$PROJECT_DIR/.claude/skills/earnings-methods.md" "$CODEX_PLUGIN_DIR/skills/earnings-methods.md"
echo "  ✓ earnings-methods.md (claude + codex)"

# data-access.md: skills cite it by section number, so the plugins carry the full
# file. Only the "MCP is not available" fallback differs: the project repo falls
# back to recipe scripts, the plugins point at their setup skill.
sync_data_access() {
    local dst="$1"
    local fallback="$2"
    FALLBACK="$fallback" python3 - "$PROJECT_DIR/.claude/skills/data-access.md" "$dst" <<'PY'
import os, re, sys
src, dst = sys.argv[1], sys.argv[2]
text = open(src).read()
new, n = re.subn(r"\*\*If MCP is not available\*\*,[^\n]*", os.environ["FALLBACK"], text)
if n != 1:
    sys.exit("data-access.md: expected exactly one 'If MCP is not available' paragraph, found %d" % n)
open(dst, "w").write(new)
PY
}
sync_data_access "$CLAUDE_PLUGIN_DIR/skills/data-access.md" \
    "**If MCP is not available**, tell the user to verify their Daloopa MCP connection by running \`/daloopa:setup\`."
sync_data_access "$CODEX_PLUGIN_DIR/skills/data-access.md" \
    "**If MCP is not available**, tell the user to run the setup skill or verify that the Daloopa MCP server is enabled."
# Codex and ChatGPT have no typed /name form, so next-step suggestions are phrased as requests.
python3 - "$CODEX_PLUGIN_DIR/skills/data-access.md" <<'PY'
import sys
p = sys.argv[1]
t = open(p).read()
anchor = "## Section 7: Skill Map — Reuse and Next Steps\n"
note = ("\nSkills are referred to as `/name` in these files. When suggesting a next step to the user, "
        "phrase it as a request they can type (for example \"Run a reverse DCF on AAPL\").\n")
if t.count(anchor) != 1:
    sys.exit("data-access.md: Section 7 heading not found")
open(p, "w").write(t.replace(anchor, anchor + note))
PY
echo "  ✓ data-access.md (claude + codex, plugin fallback wording)"

echo ""

# ─────────────────────────────────────────────────
# Phase 2: Transform deliverable skills via claude -p
# ─────────────────────────────────────────────────
echo "Phase 2: Transforming deliverable skills for plugin..."
echo ""

# Infra patterns that should NOT appear in transformed output
INFRA_PATTERNS="python infra/|excel_builder|comp_builder|docx_renderer|deck_renderer|pdf_renderer|report_differ|projection_engine|chart_generator|workbook_tools"

transform_skill() {
    local skill_name="$1"
    local extra_instructions="$2"
    local extra_context="$3"

    local src="$PROJECT_DIR/.claude/skills/$skill_name/SKILL.md"
    local dst="$CLAUDE_PLUGIN_DIR/skills/$skill_name/SKILL.md"

    if [ ! -f "$src" ]; then
        echo "  ✗ $skill_name — source not found, skipping"
        PHASE2_FAILURES=$((PHASE2_FAILURES + 1))
        return 1
    fi

    local skill_content
    skill_content=$(cat "$src")

    # Assemble the full prompt
    local prompt="$TRANSFORM_RULES

## Skill-Specific Instructions

$extra_instructions

${extra_context:+## Reference Context

$extra_context

}## Source SKILL.md to Transform

$skill_content

---

Return ONLY the transformed SKILL.md, starting with YAML frontmatter. No explanation or code fences."

    echo "  ⏳ $skill_name — transforming via claude..."

    local output
    local exit_code=0
    output=$(echo "$prompt" | claude -p --model sonnet --max-turns 1 --no-session-persistence 2>/dev/null) || exit_code=$?

    if [ $exit_code -ne 0 ]; then
        echo "  ✗ $skill_name — claude command failed (exit code $exit_code)"
        PHASE2_FAILURES=$((PHASE2_FAILURES + 1))
        return 1
    fi

    # Validate: minimum length
    local output_len=${#output}
    if [ "$output_len" -lt 500 ]; then
        echo "  ✗ $skill_name — output too short ($output_len chars), skipping"
        PHASE2_FAILURES=$((PHASE2_FAILURES + 1))
        return 1
    fi

    # Validate: check for leftover infra references
    local infra_matches
    infra_matches=$(echo "$output" | grep -cE "$INFRA_PATTERNS" || true)
    if [ "$infra_matches" -gt 0 ]; then
        echo "  ⚠ $skill_name — WARNING: output still contains $infra_matches infra reference(s)"
        PHASE2_WARNINGS=$((PHASE2_WARNINGS + 1))
    fi

    # Validate: check data-access.md reference exists (should not be ../data-access.md)
    if ! echo "$output" | grep -q "data-access.md"; then
        echo "  ⚠ $skill_name — WARNING: no data-access.md reference found"
        PHASE2_WARNINGS=$((PHASE2_WARNINGS + 1))
    fi

    # Validate: check for raw markdown output instructions (design system forbids this)
    local markdown_matches
    markdown_matches=$(echo "$output" | grep -ciE "present.*(as|in) (structured |formatted )?markdown|output.*markdown|deliver.*markdown" || true)
    if [ "$markdown_matches" -gt 0 ]; then
        echo "  ⚠ $skill_name — WARNING: output instructs markdown delivery ($markdown_matches match(es)); design system requires HTML"
        PHASE2_WARNINGS=$((PHASE2_WARNINGS + 1))
    fi

    # Write output (claude plugin), then adapt for codex via a second claude pass
    # (NOT the sed derivation — deliverable skills contain Claude-specific output
    # mechanisms that need semantic rewriting for Codex)
    mkdir -p "$(dirname "$dst")"
    echo "$output" > "$dst"
    echo "  ✓ $skill_name ($output_len chars, claude)"
    adapt_codex_deliverable "$skill_name"
    return 0
}

# research-note and ib-deck are copied in Phase 1: since the December overhaul both
# write HTML natively and mark every infra step "project repo only", so they need
# no rewrite. Rewriting them invented methods and merged conflicting stylesheets.

# --- build-model ---
transform_skill "build-model" \
    "This skill originally outputs an .xlsx Excel model via excel_builder.py.
In the plugin version:
- Replace the Excel rendering step (Phase 7) with a React artifact that uses SheetJS (xlsx library) to build and download the .xlsx file directly in the user's browser. The context shape in the source becomes the shape of the data object the artifact embeds; keep its keys, units and rules.
- Preserve the exact same tab structure.
- Phase 4: drop the optional projection_engine.py sentence but KEEP the pointer to the table in /research-note Phase G for the revenue guidance check, the decay formula and the lines that must be recomputed (net income, EPS, FCF). Do not write a projection method of your own.
- Sentences describing what the builder fills in for rows you do not supply have no equivalent: every row shown must be supplied. Say that and nothing more.
- Run the Phase 6 checks in a script on the assembled data BEFORE building the artifact, as the source does.
- SheetJS writes no cell fills: do not describe yellow or coloured cells; call them the assumption cells.
- Phase 4 pointer wording: 'Follow the table in /research-note Phase G, applying its rows to your own projected lines'.
- The closing pointer to /fix-debug-audit stays, without the note about file-name auto-detection (the plugin version reads the workbook the user attaches)." || true

# --- comp-sheet ---
transform_skill "comp-sheet" \
    "This skill originally outputs a multi-company comp sheet .xlsx via comp_builder.py.
In the plugin version:
- Replace the comp_builder.py rendering step with a React artifact that uses SheetJS (xlsx library) to build and download the .xlsx file directly in the user's browser. The context shape in the source becomes the data object the artifact embeds.
- Preserve the exact same 8-tab structure.
- Keep the checks where the source runs them: in a script on the data, before anything is delivered. Do not move them into the artifact and do not describe artifact UI behavior (disabled buttons, previews, row counts).
- Sentences that describe a limitation of comp_builder.py itself (a column it leaves empty) do not apply to the artifact: remove them rather than keeping the limitation.
- Keep saving the data object with each company's sources to reports/.tmp/{TICKERS}_comp_context.json: it is the citation record." || true

# --- initiate ---
# Include research-note and build-model SKILL.md as context so initiate can reference the adapted sub-workflows
INITIATE_CONTEXT=""
for sub_skill in research-note build-model; do
    sub_dst="$CLAUDE_PLUGIN_DIR/skills/$sub_skill/SKILL.md"
    if [ -f "$sub_dst" ]; then
        INITIATE_CONTEXT="${INITIATE_CONTEXT}### Transformed $sub_skill/SKILL.md
$(cat "$sub_dst")

"
    fi
done

transform_skill "initiate" \
    "This skill originally orchestrates both research-note (.docx) and build-model (.xlsx) from a single data pass.
In the plugin version:
- The research note is unchanged: /research-note already writes HTML and is distributed as it is.
- The Excel model output becomes a React artifact with SheetJS (matching the transformed build-model skill). Change only the sentences that name the workbook file, the model context JSON or infra/excel_builder.py.
- Keep "with one script" and "assert in the script": the single script over one saved pull is what stops the note and the model drifting apart.
- Keep every pointer to /research-note and /build-model phases exactly as written, including Phase G. Do not mention a projected balance-sheet path: build-model has only one.
- The plugin versions of research-note and build-model are provided below as reference." \
    "$INITIATE_CONTEXT" || true

# --- port-replicate-model / fix-debug-audit (workbook-edit skills) ---
# Copy the shared modeling reference and model-checks to both plugins, then transform
# each skill with them as context
for plugin_dir in "$CLAUDE_PLUGIN_DIR" "$CODEX_PLUGIN_DIR"; do
    cp "$PROJECT_DIR/.claude/skills/modeling-conventions.md" "$plugin_dir/skills/modeling-conventions.md"
    mkdir -p "$plugin_dir/skills/fix-debug-audit/references"
    cp "$PROJECT_DIR/.claude/skills/fix-debug-audit/references/"*.md "$plugin_dir/skills/fix-debug-audit/references/"
done
echo "  ✓ modeling-conventions.md + fix-debug-audit/references/ copied (claude + codex)"

WORKBOOK_EDIT_INSTRUCTIONS="This skill edits a workbook the user already built, using infra/workbook_tools.py (tabs/read/refs/apply/recalc).
In the plugin version:
- Replace workbook detection ('newest .xlsx in reports/') with: the workbook the user uploaded or attached; ask for it if none.
- Replace 'tabs', 'read' and 'refs' with reading the uploaded workbook in code: per cell, formula vs typed value, formula text, last calculated value, number format, font, fill, hyperlink (a daloopa.com/src/{id} link carries the fundamental ID).
- Replace 'apply' with the primary output: a change list table (Cell | Current | New | Link | Reason; Link carries the daloopa.com/src/{id} citation for any cell that takes a Daloopa value; the cell gets or keeps a hyperlink only where the skill's own rule says so) the user applies in Excel, which keeps their formatting. Then offer an optional React artifact with SheetJS that has a file picker for the user's workbook (an artifact cannot read a chat upload), applies the change list and downloads the .xlsx, labelled prominently 'Values/formulas only — formatting lost' (SheetJS drops cell styles, and charts, pivots and external links may not survive, when it rewrites a file; attach any such warning to this artifact, not to the change list). Never present the SheetJS file as the main output.
- Replace 'recalc' by keeping the step that recomputes every affected check from the workbook's values and states its expected value; the user confirms it in Excel.
- Keep every analytical step, the Daloopa MCP calls, the announce line, and the approval pauses intact. Keep format rules that apply to a person in Excel as much as to a script (never copy a neighbour's whole format). Do not add a sentence about MCP being unavailable. Report-only mode lists suggested changes in prose with no change list table; say so consistently.
- Keep the references to modeling-conventions.md and fix-debug-audit/references/model-checks.md — they are copied alongside the skill.
- Remove file-save steps (reports/ directory)."

MODELING_CONTEXT="### modeling-conventions.md
$(cat "$PROJECT_DIR/.claude/skills/modeling-conventions.md")
"

transform_skill "port-replicate-model" "$WORKBOOK_EDIT_INSTRUCTIONS" "$MODELING_CONTEXT" || true
transform_skill "fix-debug-audit" "$WORKBOOK_EDIT_INSTRUCTIONS" "$MODELING_CONTEXT" || true

# --- update (SKIPPED) ---
echo ""
echo "  ⊘ update — SKIPPED (requires prior filesystem state from /initiate;"
echo "    not feasible in a stateless plugin context)"

echo ""

# Descriptions and plugin-only wording, applied last so the Phase 2 rewrite cannot undo them.
python3 "$PROJECT_DIR/scripts/plugin_fixups.py" "$PROJECT_DIR" "$CLAUDE_PLUGIN_DIR"
python3 "$PROJECT_DIR/scripts/plugin_fixups.py" "$PROJECT_DIR" "$CODEX_PLUGIN_DIR"

echo ""

# ─────────────────────────────────────────────────
# Phase 3: Summary
# ─────────────────────────────────────────────────
echo "═══════════════════════════════════════════════"
echo "Sync complete."
echo ""
echo "Phase 1: 34 skills + shared reference files copied"
echo "Phase 2: 5 deliverable skills transformed ($PHASE2_FAILURES failures, $PHASE2_WARNINGS warnings)"
echo ""

if [ $PHASE2_FAILURES -gt 0 ]; then
    echo "⚠ Some transformations failed. Re-run or check claude CLI availability."
fi

if [ $PHASE2_WARNINGS -gt 0 ]; then
    echo "⚠ Some transformed files have warnings. Review for leftover infra references."
fi

echo ""
echo "Files NOT synced (maintained separately in EACH plugin repo):"
echo "  - skills/setup/SKILL.md (plugin-specific)"
echo "  - skills/*/agents/openai.yaml (codex-specific, never overwritten)"
echo "  - .claude-plugin/plugin.json"
echo "  - .mcp.json"
echo "  - README.md"
