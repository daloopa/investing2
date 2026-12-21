---
name: ib-deck
description: "Generate an investment banking pitch deck for a company as a self-contained HTML deck, with PDF where a renderer is available. Use when asked for a pitch deck, pitch book or banker presentation of several slides. Don't use for one profile slide per company (profile), a one-page overview (tearsheet), or a written research report (research-note)."
argument-hint: TICKER [--category ib-advisory|activist-ls]
---

Build an institutional-grade pitch deck for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse, firm attribution), `../design-system.md` (palette, number formats, analytical voice, final checks), `../valuation-conventions.md` (every valuation definition and the sidecar format), `../metrics-definitions.md` (definitions, pull windows) and `../kpi-taxonomy.md`, then this skill's `references/slide-templates.md`, `references/financial-components.md` and `references/ib-advisory-patterns.md`.** The shared files define the analysis; the reference files define the slides.

The deliverable is a self-contained HTML deck (`reports/{TICKER}_deck.html`) rendered to PDF (`reports/{TICKER}_deck.pdf`) by `infra/deck_renderer.py` (project repo only; needs Chrome or Chromium). Without the renderer, the HTML is the deliverable.

A deck assembles analyses that other skills own. It presents an analytical view. It is not a fairness opinion, and it is not legal or investment advice: if the user asks for either, say this skill produces analysis materials only.

## Phase 1 — Requirements

Settle these from the request, asking only for what cannot be inferred:

- **Category.** *IB advisory* (strategic alternatives, M&A discussion materials, board presentation) or *activist / long-short* (campaign deck, investment memo). Default: IB advisory. Both use the design-system palette.
- **Purpose and thesis**: what the deck argues, and for whom.
- **Firm name.** Shown on the cover and in footers only if the user gave one (`../data-access.md` Section 4.5). Never invent a firm or bank name.
- **Markings and disclaimer.** None by default. Add "Confidential", "Draft" or similar only if the user asks, in their wording. Add a disclaimer slide only if the user asks and supplies the text. Do not draft legal language.
- **Slides**: the default 14 below, or the user's list.

## Phase 2 — Gather

Run the standard company setup (`../data-access.md` Section 1.2) and the sector gate (`../valuation-conventions.md` Section 1). The gate decides which valuation slides the deck can have; say which methods were dropped.

**Read sidecars first** (`../data-access.md` Section 7, `../valuation-conventions.md` Section 12). List `reports/{TICKER}_*.json` and identify each sidecar by its `skill` field: football-field, dcf, comps, precedent-transactions, sotp, lbo, bull-bear, buyer-universe, capital-allocation and, for the activist category, activism. A reusable sidecar supplies its slide: take its figures and footnote the slide's source. Before placing two methods on one slide, confirm their price date, share count and bridge agree; restate or leave out one that does not. `/comps` owns the peer set: reuse it.

**Pull what the sidecars do not cover:**
- Financial summary: five fiscal years as annual periods plus the last eight quarters. Run the year-to-date cash-flow check on the first cash-flow pull (`../metrics-definitions.md` Section 2).
- Segment and geographic revenue; operating KPIs chosen with `../kpi-taxonomy.md`.
- Prices: one batched call for the target and peers (latest close), and one range for the 52-week range and total-return comparison (`../valuation-conventions.md` Section 5).
- Qualitative: read the latest earnings call transcript and the business and risk sections of the latest annual filing; then at most 8 phrase-level searches (`../data-access.md` Section 8.3).
- Expert calls, optional (`../data-access.md` Sections 1.8 and 8.4): views are labelled as opinion, footnoted with their call link, and never used as figures.

## Phase 3 — Analysis

For anything a sidecar did not supply, compute the compact version per `../valuation-conventions.md` and say on the slide that it is a compact version, naming the skill that produces the full one:
- **DCF**: unlevered FCF, WACC, mid-year discounting, both terminal-value methods, bridge to equity, sensitivity grid.
- **Trading comps**: the peer set, LTM multiples with NM rules, median and interquartile range, implied values.
- **Scenarios**: bear, base and bull, each a 12-month value per share with its key assumptions and a probability; the probability-weighted value; which scenario the current price implies.
- **Category-specific**: precedent transactions and an LBO value for M&A work (both control-basis); performance, margin and capital-return gaps for activist work.

**Decide the conclusion before building slides**: one sentence a board member or PM would act on, the three cited numbers it rests on, what would change it, and the recommendation that follows. Each content slide's title then states that slide's takeaway, not its topic.

Present an honest analytical view. If the valuation is stretched, growth is slowing or the risks are material, the deck says so with the same prominence as the positives.

## Phase 4 — Build

Write one HTML file using the base CSS and slide templates in `references/slide-templates.md` and the components in `references/financial-components.md`.

**Default deck (14 slides).** Adapt to the purpose; the numbers match the templates.

| # | Slide | Content |
|---|---|---|
| 1 | Cover | Company, deck title, date; firm name and marking only if given |
| 2 | Contents | Numbered sections |
| 3 | Executive Summary | The conclusion as the headline, its three supports, what would change it, key findings |
| 4 | Divider | Situation Overview |
| 5 | Company Overview | KPI callouts, description, segment table and mix bar |
| 6 | Financial Summary | Dense table: five years and last four quarters, margins, growth |
| 7 | Divider | Valuation |
| 8 | Peer Benchmarking | Comps table with median and interquartile rows |
| 9 | Valuation Summary | Football field and method table; control-basis methods labelled |
| 10 | DCF Detail | Projections, bridge, sensitivity, assumptions |
| 11 | Scenario Analysis | Scenario range and assumptions table |
| 12 | Divider | Conclusion |
| 13 | Conclusion and Recommendation | The recommendation, why, risks to the view, what to watch |
| 14+ | Appendix | Supporting tables and the source list, on as many slides as needed |

**Rules:**
- **Type.** Only the six sizes in `references/slide-templates.md` (32, 24, 18, 14, 12, 11px). Nothing smaller than 11px, and no ad-hoc sizes.
- **Density with a budget.** A content slide carries two or three data elements. A table has at most 18 rows and 10 data columns. What does not fit goes to an appendix slide; text is never shrunk and a table is never left to run off the slide.
- **Self-contained.** No external images, fonts, stylesheets or scripts. Charts are the CSS and inline-SVG components, with geometry computed by script from the values in the table on the same slide. A PNG is allowed only as an embedded base64 `data:` URI. The renderer runs Chrome with its sandbox disabled, so the page must load nothing from the network.
- **Citations** per `../data-access.md` Section 4: reported figures are links; computed values are marked "(calc.)"; each slide ends with a source line; web facts name publication and date.
- **Labels.** Calendar-period labels on peer slides, fiscal labels on target-only slides. Every assumption and default is labelled as one.
- **Footer** on every content slide, as specified in the templates.
- Each slide is `<div class="slide">`, 1280 × 720px, with `@page` set to the same size.

## Phase 5 — Overflow Check and Render

A slide clips anything beyond 720px without warning, so check before rendering.

1. Save the HTML to `reports/{TICKER}_deck.html`.
2. **Overflow check.** Add this as the last element of the body:

```html
<script>
document.querySelectorAll('.slide').forEach(function (s, i) {
  if (s.scrollHeight > s.clientHeight + 1 || s.scrollWidth > s.clientWidth + 1) {
    s.setAttribute('data-overflow', String(i + 1));
  }
});
</script>
```

   If Chrome or Chromium is available, run it headless with `--dump-dom` on the file and search the output for `data-overflow`: each match is a slide whose content is clipped. Move rows or a component to an appendix slide and repeat until there are none. If no browser is available, apply the budget in Phase 4 strictly and tell the user the overflow check was not run.
3. Render: `python infra/deck_renderer.py --input reports/{TICKER}_deck.html --output reports/{TICKER}_deck.pdf`. Confirm the PDF exists and its page count equals the slide count. If rendering fails or times out, report the error; the HTML remains usable in a browser.

## Phase 6 — Final Checks

Apply the Final Checks in `../design-system.md`, and for a deck in particular:
- The executive summary headline and the recommendation slide take a position, and agree with each other.
- The same figure is the same number on every slide: price and its date, market cap, EV, LTM revenue and EBITDA, each method's range.
- Arithmetic ties: segments sum to the total, the bridge foots, football-field bars equal the method table, scenario values equal their builds, the sensitivity base cell equals the DCF value.
- All valuation bars share one price date, share count and bridge; control-basis methods are labelled and not averaged with the others.
- No placeholders or example values from the reference files; no invented firm name, marking or disclaimer text; no slide flagged for overflow.

## Output

Tell the user:
- Where the PDF and the HTML were saved (or that only the HTML was produced, and why)
- The conclusion in one sentence, then two or three sentences of support and the valuation range
- How many slides, which reused an existing report, which analyses are compact versions, and which methods the sector gate dropped
- Whether the overflow check ran
- **Next steps** (`../data-access.md` Section 7): the skills that would replace compact slides with full analyses (`/football-field`, `/precedent-transactions`, `/lbo`, `/buyer-universe`), or `/profile` for peer or buyer pages
