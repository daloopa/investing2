#!/usr/bin/env python3
"""Create the Word template for research notes using python-docx.

Usage:
    python scripts/create_template.py

Output:
    templates/research_note.docx

The generated .docx contains Jinja2 template tags that docxtpl processes at
render time (see infra/docx_renderer.py). Three kinds of slot are used:

    {{p key }}   a paragraph of its own, replaced by a Subdoc: narrative text
                 (real paragraphs, lists, bold, hyperlinks) or a table
    {{r key }}   a run of its own inside a line of text, replaced by RichText
    {{ key }}    plain text (XML-escaped) or a chart image

The key lists are imported from the renderer, and this script fails if the
template uses a slot the renderer does not know how to fill. After changing the
layout here or the key lists there, re-run this script and commit the .docx.
"""

import os
import re
import sys

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "infra"))
from docx_renderer import (  # noqa: E402
    ALL_TABLE_KEYS, BLOCK_KEYS, FLAG_KEYS, INLINE_KEYS, PLAIN_KEYS,
)


# ---------------------------------------------------------------------------
# Style constants
# ---------------------------------------------------------------------------

NAVY = RGBColor(0x1B, 0x2A, 0x4A)
DARK_GRAY = RGBColor(0x4A, 0x4A, 0x4A)
MEDIUM_GRAY = RGBColor(0x6B, 0x6B, 0x6B)

FONT_NAME = "Calibri"
TITLE_SIZE = Pt(28)
HEADING1_SIZE = Pt(16)
HEADING2_SIZE = Pt(13)
NORMAL_SIZE = Pt(11)

OUTPUT_PATH = os.path.join(REPO_ROOT, "templates", "research_note.docx")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _configure_styles(doc):
    """Set up document styles for Title, Heading 1, Heading 2, and Normal."""
    styles = doc.styles

    normal = styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = NORMAL_SIZE
    normal.font.color.rgb = DARK_GRAY
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    h1 = styles["Heading 1"]
    h1.font.name = FONT_NAME
    h1.font.size = HEADING1_SIZE
    h1.font.bold = True
    h1.font.color.rgb = NAVY
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(8)

    h2 = styles["Heading 2"]
    h2.font.name = FONT_NAME
    h2.font.size = HEADING2_SIZE
    h2.font.bold = True
    h2.font.color.rgb = DARK_GRAY
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(6)

    title = styles["Title"]
    title.font.name = FONT_NAME
    title.font.size = TITLE_SIZE
    title.font.color.rgb = NAVY
    title.font.bold = False
    title.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(4)

    subtitle = styles["Subtitle"]
    subtitle.font.name = FONT_NAME
    subtitle.font.size = Pt(16)
    subtitle.font.color.rgb = DARK_GRAY
    subtitle.font.bold = False
    subtitle.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(12)

    # List styles used by the renderer's narrative Subdocs
    for name in ("List Bullet", "List Bullet 2"):
        style = styles[name]
        style.font.name = FONT_NAME
        style.font.size = NORMAL_SIZE
        style.font.color.rgb = DARK_GRAY
        style.paragraph_format.space_after = Pt(3)


def _set_page_margins(doc):
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)


def _add_page_footer(doc):
    """Firm attribution in the page footer of every page."""
    footer = doc.sections[0].footer
    para = footer.paragraphs[0]
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run("Prepared by {{ firm_name }} | Data sourced from Daloopa")
    run.font.size = Pt(8)
    run.font.italic = True
    run.font.color.rgb = MEDIUM_GRAY


def _block(doc, key):
    """A {{p key }} slot: the whole paragraph is replaced by a Subdoc."""
    return doc.add_paragraph("{{p %s }}" % key)


def _if(doc, condition):
    return doc.add_paragraph("{%%p if %s %%}" % condition)


def _endif(doc):
    return doc.add_paragraph("{%p endif %}")


def _inline_line(doc, parts, color=None, alignment=None, bold_labels=False):
    """A paragraph mixing fixed text with {{r key }} slots.

    `parts` is a list of strings; a string that is a key in INLINE_KEYS becomes
    a {{r key }} tag in a run of its own (docxtpl requires that), anything else
    is literal text.
    """
    para = doc.add_paragraph()
    if alignment is not None:
        para.alignment = alignment
    for part in parts:
        if part in INLINE_KEYS:
            para.add_run("{{r %s }}" % part)
        else:
            run = para.add_run(part)
            if color is not None:
                run.font.color.rgb = color
            if bold_labels:
                run.font.bold = True
    return para


# ---------------------------------------------------------------------------
# Template sections
# ---------------------------------------------------------------------------

def _add_cover_page(doc):
    for _ in range(6):
        doc.add_paragraph("")
    doc.add_paragraph("{{ company_name }} ({{ ticker }})", style="Title")
    doc.add_paragraph("Research Note — {{ date }}", style="Subtitle")
    para = doc.add_paragraph("Prepared by {{ firm_name }}")
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in para.runs:
        run.font.color.rgb = MEDIUM_GRAY
    _inline_line(doc, ["Price: ", "price", " | Market Cap: ", "market_cap"],
                 color=MEDIUM_GRAY, alignment=WD_ALIGN_PARAGRAPH.CENTER)


def _add_executive_summary(doc):
    """The conclusion comes first: the call, then the metrics, then the debates."""
    doc.add_page_break()
    doc.add_heading("Executive Summary", level=1)
    _block(doc, "executive_summary")
    _block(doc, "key_metrics_table")
    doc.add_heading("Five Key Tensions", level=2)
    _block(doc, "five_key_tensions")


def _add_investment_thesis(doc):
    doc.add_heading("Investment Thesis", level=1)
    _block(doc, "investment_thesis")
    doc.add_heading("Variant Perception", level=2)
    _block(doc, "variant_perception")


def _add_company_overview(doc):
    doc.add_heading("Company Overview", level=1)
    _block(doc, "company_description")


def _add_news(doc):
    doc.add_heading("Key News & Events", level=1)
    _block(doc, "news_timeline")


def _add_financial_analysis(doc):
    doc.add_heading("Financial Analysis", level=1)
    doc.add_paragraph("{{ revenue_chart }}")
    _block(doc, "financials_table")
    doc.add_paragraph("{{ margin_chart }}")
    doc.add_heading("Cost Structure & Margin Drivers", level=2)
    _block(doc, "cost_margin_analysis")
    _block(doc, "opex_breakdown_table")
    doc.add_heading("Revenue by Segment", level=2)
    doc.add_paragraph("{{ segment_chart }}")
    _block(doc, "segments_table")
    doc.add_heading("Revenue by Geography", level=2)
    _block(doc, "geo_table")
    doc.add_heading("Capital Return & Share Count", level=2)
    _block(doc, "shares_outstanding_table")


def _add_industry(doc):
    doc.add_heading("Industry Deep Dive", level=1)
    _block(doc, "industry_deep_dive")


def _add_guidance_track_record(doc):
    _if(doc, "has_guidance")
    doc.add_heading("Guidance Track Record", level=1)
    _block(doc, "guidance_track_record")
    _block(doc, "guidance_table")
    _endif(doc)


def _add_beliefs(doc):
    doc.add_heading("What You Need to Believe", level=1)
    doc.add_heading("To Go Long", level=2)
    _block(doc, "bull_beliefs")
    _inline_line(doc, ["Price Target: ", "bull_target"], bold_labels=True)
    doc.add_heading("To Go Short", level=2)
    _block(doc, "bear_beliefs")
    _inline_line(doc, ["Price Target: ", "bear_target"], bold_labels=True)
    doc.add_heading("Risk/Reward Assessment", level=2)
    _block(doc, "risk_reward_assessment")


def _add_catalysts(doc):
    doc.add_heading("Forward Catalysts", level=1)
    _block(doc, "forward_catalysts")
    _block(doc, "policy_backdrop")


def _add_capital_allocation(doc):
    doc.add_heading("Capital Allocation", level=1)
    _block(doc, "capital_allocation_commentary")


def _add_valuation(doc):
    doc.add_heading("Valuation", level=1)

    _if(doc, "has_dcf")
    doc.add_heading("DCF Analysis", level=2)
    _block(doc, "dcf_summary")
    doc.add_paragraph("{{ dcf_sensitivity_chart }}")
    _endif(doc)

    _if(doc, "has_comps")
    doc.add_heading("Comparable Companies", level=2)
    _block(doc, "comps_commentary")
    _block(doc, "comps_table")
    _endif(doc)


def _add_risks(doc):
    doc.add_heading("Key Risks", level=1)
    _block(doc, "risks_summary")
    _block(doc, "risks_table")


def _add_monitoring(doc):
    doc.add_heading("Monitoring Framework", level=1)
    doc.add_heading("Quantitative Monitors", level=2)
    _block(doc, "monitoring_quantitative")
    doc.add_heading("Qualitative Monitors", level=2)
    _block(doc, "monitoring_qualitative")


def _add_next_steps(doc):
    _if(doc, "next_steps")
    doc.add_heading("Next Steps", level=1)
    _block(doc, "next_steps")
    _endif(doc)


def _add_appendix(doc):
    doc.add_heading("Appendix", level=1)
    _block(doc, "appendix_content")
    footer_para = doc.add_paragraph()
    footer_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_para.add_run("Prepared by {{ firm_name }} | Data sourced from Daloopa")
    run.font.size = Pt(9)
    run.font.color.rgb = MEDIUM_GRAY
    run.font.italic = True


# ---------------------------------------------------------------------------
# Consistency check against the renderer
# ---------------------------------------------------------------------------

def _check_against_renderer(doc):
    """Fail if the template and the renderer disagree about any slot."""
    texts = [p.text for p in doc.paragraphs]
    for section in doc.sections:
        texts += [p.text for p in section.footer.paragraphs]
        texts += [p.text for p in section.header.paragraphs]
    body = "\n".join(texts)

    block_slots = set(re.findall(r"\{\{p\s+(\w+)\s*\}\}", body))
    inline_slots = set(re.findall(r"\{\{r\s+(\w+)\s*\}\}", body))
    plain_slots = set(re.findall(r"\{\{\s+(\w+)\s*\}\}", body))
    flags = set(re.findall(r"\{%p\s+if\s+(\w+)\s*%\}", body))

    problems = []
    unknown = block_slots - set(BLOCK_KEYS) - set(ALL_TABLE_KEYS)
    if unknown:
        problems.append(f"{{{{p}}}} slots the renderer does not build: {sorted(unknown)}")
    unknown = inline_slots - set(INLINE_KEYS)
    if unknown:
        problems.append(f"{{{{r}}}} slots the renderer does not build: {sorted(unknown)}")
    unknown = {s for s in plain_slots if not s.endswith("_chart")} - set(PLAIN_KEYS)
    if unknown:
        problems.append(f"plain slots not in PLAIN_KEYS: {sorted(unknown)}")
    unknown = flags - set(FLAG_KEYS) - set(BLOCK_KEYS)
    if unknown:
        problems.append(f"conditions on unknown flags: {sorted(unknown)}")
    unused = (set(BLOCK_KEYS) | set(ALL_TABLE_KEYS)) - block_slots
    if unused:
        problems.append(f"renderer keys with no slot in the template: {sorted(unused)}")
    unused = set(INLINE_KEYS) - inline_slots
    if unused:
        problems.append(f"inline keys with no slot in the template: {sorted(unused)}")
    if problems:
        raise SystemExit("Template/renderer mismatch:\n  " + "\n  ".join(problems))

    return {
        "block": sorted(block_slots - set(ALL_TABLE_KEYS)),
        "tables": sorted(block_slots & set(ALL_TABLE_KEYS)),
        "inline": sorted(inline_slots),
        "plain": sorted(s for s in plain_slots if not s.endswith("_chart")),
        "charts": sorted(s for s in plain_slots if s.endswith("_chart")),
        "flags": sorted(flags & set(FLAG_KEYS)),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    doc = Document()
    _configure_styles(doc)
    _set_page_margins(doc)
    _add_page_footer(doc)

    _add_cover_page(doc)
    _add_executive_summary(doc)
    _add_investment_thesis(doc)
    _add_company_overview(doc)
    _add_news(doc)
    _add_financial_analysis(doc)
    _add_industry(doc)
    _add_guidance_track_record(doc)
    _add_beliefs(doc)
    _add_catalysts(doc)
    _add_capital_allocation(doc)
    _add_valuation(doc)
    _add_risks(doc)
    _add_monitoring(doc)
    _add_next_steps(doc)
    _add_appendix(doc)

    slots = _check_against_renderer(doc)

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    doc.save(OUTPUT_PATH)
    print(os.path.relpath(OUTPUT_PATH, os.getcwd()))
    if "--list-keys" in sys.argv:
        for kind, keys in slots.items():
            print(f"{kind}: {', '.join(keys)}")


if __name__ == "__main__":
    main()
