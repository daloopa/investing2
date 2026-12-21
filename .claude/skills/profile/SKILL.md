---
name: profile
description: "Pitch-book company profile pages: one print-ready landscape slide per company with business description, financials and key facts. Use when asked for a company profile slide or profiles for a list of companies. Don't use for a multi-slide pitch deck (ib-deck), a one-page analyst snapshot (tearsheet), or a research report (research-note)."
argument-hint: TICKER1 [TICKER2 ...]
---

Build pitch-book company profiles for the company or companies specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, source rules, firm attribution), `../design-system.md` (number formats, palette, final checks), `../metrics-definitions.md` (metric definitions, pull windows, filing sections, currency), `../valuation-conventions.md` (share count, enterprise value, multiples) and `../kpi-taxonomy.md` (operating KPIs).** This skill cites them and does not restate them. The page layout below replaces the standard report template.

A profile is the one-slide company summary bankers drop into pitch books, buyer lists and comps appendices. The output is a single HTML file with **one landscape page per company**, every page on the identical fixed layout so a stack of them reads as a set.

This is not `/tearsheet`. A tearsheet is a single-company analytical document with a view. A profile is factual, dense and uniform: no thesis, no scenarios, no paragraphs of commentary. Consistency across pages matters more than depth on any one company.

## 1. Company Setup

Run the standard company setup for every ticker (`../data-access.md` Section 1.2), with **one `discover_companies` call per ticker** and a check of the returned name. Capture each company's `company_id`, `latest_calendar_quarter`, fiscal year-end and reporting currency. Use the firm name only if the user gave one.

If a ticker is not found, tell the user, skip it and continue. Run Steps 2-4 for all companies in parallel.

## 2. Financial Data

Choose **one grain for the whole file** so pages match:
- **Default:** display 8 quarters plus an LTM column; pull 12 quarters, so YoY growth exists for all 8 (`../metrics-definitions.md` Section 1).
- **Alternative:** 3 fiscal years plus LTM, if the user asks for annual or any company reports only semi-annually.

With several companies, anchor on the earliest `latest_calendar_quarter` and use calendar period labels so columns line up across pages; with one company, use its fiscal labels.

Pull for each company: revenue, gross profit, operating income, D&A, net income, diluted EPS, operating cash flow, capex (check the year-to-date convention first: `../metrics-definitions.md` Section 2), the balance sheet items the EV bridge and net debt need, segment revenue and geographic revenue (latest 4 quarters), and **4 operating KPIs** chosen with `../kpi-taxonomy.md` (latest value and YoY change).

Compute, all "(calc.)" and all per `../metrics-definitions.md`: YoY revenue growth, gross and EBITDA margins, levered FCF, LTM totals, net debt and net debt ÷ LTM EBITDA.

**One EBITDA basis on every page:** operating income + D&A, as `../metrics-definitions.md` defines it. Do not substitute a company's reported adjusted EBITDA on some pages: it would make the pages incomparable.

Apply the sector rules (`../metrics-definitions.md` Section 8, `../valuation-conventions.md` Section 1). For a bank or insurer, the EBITDA, EV-multiple and leverage rows read "n/m (financial)", and the rows stay in place.

## 3. Market Data

One batched `get_stock_prices` range call for all companies covering the last 12 months (`../data-access.md` Section 1.7). From it take each latest close, the 52-week high and low on a closing basis, and weekly closes for the price chart.

Market cap, enterprise value, EV ÷ LTM sales, EV ÷ LTM EBITDA and P/E follow `../valuation-conventions.md` exactly, including "NM" for a multiple that is not meaningful.

## 4. Description and Recent Developments

- **Description (at most 55 words):** what the company sells, to whom, and how it makes money, from Item 1 of the latest 10-K read with `get_document_content` (`../metrics-definitions.md` Section 7). Factual: no "leading" unless the filing substantiates it.
- **Corporate facts:** headquarters, founding year, employees, CEO and CFO, from the same filing.
- **Recent developments (4 bullets, each at most 18 words and dated):** latest results, a guidance change, M&A, a management change, a major product or contract. Take them from the latest two quarters of 8-Ks and earnings releases listed by `discover_company_documents`. Use the web only under `../data-access.md` Sections 2.5 and 8.6, attributed "(Source, Mon YYYY)".
- **Ownership** (top holders, insider percentage) only from a proxy statement or a permitted source.

## 5. Normalize Across Companies

Every page has the same rows in the same order. That is what makes the set usable.

- **Fixed rows.** A fact that cannot be sourced reads "not disclosed" in its row. Do not delete the row and do not guess.
- **Units.** Pick one unit for the file so the largest figure on any page has at most five digits: $mm if the largest LTM revenue is below $100bn, otherwise $bn with one decimal. State it in the table heading.
- **Currency.** A company that reports in another currency is shown in its reporting currency with the currency code in the table heading and the statistics box (`../metrics-definitions.md` Section 9). Convert nothing silently.
- **KPI tiles.** Four on every page. If a company has only three, the fourth tile reads "not disclosed".
- **Length.** Hold descriptions and bullets to their word limits so nothing overflows.

## 6. Page Layout

Each company is one `<section class="page">` at 1280 × 720px. Use this stylesheet as written. It was rendered and checked: a 10-column table (label, 8 quarters, LTM) fits its zone at the smallest text size.

**Text sizes: four, and no others.** 24px company name, 15px KPI values, 12px box headings and the header sentence, 11px everything else (body, tables, chart text, captions, footer). 11px is the floor. If content does not fit, shorten the content; do not add a smaller size and do not write inline font sizes.

```html
<style>
@page { size: 13.333in 7.5in; margin: 0; }
* { box-sizing: border-box; }
:root { --navy: #1B2A4A; --steel-blue: #4A6FA5; --gold: #C5A55A; --light-gray: #F8F9FA; --mid-gray: #E9ECEF; --dark-gray: #6C757D; --near-black: #343A40;
        --fs-title: 24px; --fs-kpi: 15px; --fs-head: 12px; --fs-text: 11px; }
body { margin: 0; font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif; font-size: var(--fs-text); line-height: 1.4; color: var(--near-black); background: var(--mid-gray); }
.page { width: 1280px; height: 720px; padding: 22px 32px 34px; margin: 16px auto; background: #fff; position: relative; overflow: hidden;
        page-break-after: always; break-after: page;
        display: grid; grid-template-columns: 290px 1fr 290px; grid-template-rows: 62px 1fr 1fr; gap: 12px 18px; }
.hdr { grid-column: 1 / -1; border-bottom: 3px solid var(--navy); display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; padding-bottom: 6px; }
.hdr h1 { margin: 0; font-size: var(--fs-title); color: var(--navy); white-space: nowrap; }
.hdr .bottom-line { flex: 1; padding: 4px 10px; border-left: 4px solid var(--gold); background: var(--light-gray); font-size: var(--fs-head); font-weight: 600; color: var(--navy); }
.hdr .facts { white-space: nowrap; color: var(--dark-gray); }
.box { overflow: hidden; min-width: 0; }
.box h2 { margin: 0 0 6px; font-size: var(--fs-head); text-transform: uppercase; letter-spacing: 0.5px; color: #fff; background: var(--navy); padding: 4px 8px; }
.box p, .box ul { margin: 0 0 6px; }
.box ul { padding-left: 16px; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; table-layout: fixed; }
td, th { padding: 3px 4px; border-bottom: 1px solid var(--mid-gray); text-align: right; white-space: nowrap; overflow: hidden; }
th { font-weight: 600; color: var(--navy); }
td:first-child, th:first-child { text-align: left; }
table.fin td:first-child, table.fin th:first-child { width: 132px; }
table.stats td:first-child { width: 55%; }
tr.sub td { font-style: italic; color: var(--dark-gray); }
.kpi { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 8px; }
.kpi div { background: var(--light-gray); border-left: 3px solid var(--gold); padding: 5px 8px; }
.kpi b { display: block; font-size: var(--fs-kpi); color: var(--navy); }
.foot { position: absolute; left: 32px; right: 32px; bottom: 10px; color: var(--dark-gray); font-style: italic; display: flex; justify-content: space-between; }
a { color: inherit; text-decoration: none; border-bottom: 1px dotted var(--steel-blue); }
figure.chart { margin: 0 0 6px; }
figure.chart svg { display: block; width: 100%; height: auto; }
figure.chart figcaption { color: var(--dark-gray); font-style: italic; }
.next-steps { width: 1280px; margin: 16px auto; font-size: var(--fs-head); }
@media print { body { background: #fff; } .page { margin: 0; } .next-steps { display: none; } }
</style>
```

**Zones, identical on every page.** The middle column is 600px wide, the side columns 290px.

| Zone | Position | Content |
|---|---|---|
| Header (`.hdr`) | Row 1, full width | `<h1>` company name and ticker; `.bottom-line` sentence; `.facts`: exchange, headquarters, fiscal year-end |
| Business Description | Row 2, left | The description, then one line each for founded / employees and CEO / CFO |
| Financial Summary | Row 2, middle | `<table class="fin">`: Revenue, *YoY % (calc.)*, *Gross margin (calc.)*, EBITDA (calc.), *EBITDA margin (calc.)*, Net income, Diluted EPS, FCF (calc.), across 8 quarters and LTM. Ratio rows take `class="sub"` |
| Key Statistics | Row 2, right | `<table class="stats">`: share price and date, 52-week range (close), market cap, enterprise value, LTM revenue, LTM EBITDA, EV / LTM sales, EV / LTM EBITDA, P/E (LTM), net debt / EBITDA, ownership |
| Revenue Mix (LTM) | Row 3, left | Segment donut with its legend, above geographic bars |
| Key Metrics & Recent Developments | Row 3, middle | `.kpi` with four tiles (value in `<b>`, then the KPI name and YoY change), then the four dated bullets |
| Share Price, Last 12 Months | Row 3, right | Price line chart |
| Footer (`.foot`) | Bottom | Left: "Data sourced from Daloopa", preceded by "Prepared by {FIRM_NAME} \| " only if the user gave a firm name. Right: "As of {price date}; LTM through {period} \| {n} of {N}" |

**Header sentence.** A profile presents material and argues no view, so it uses the presentation variant of the bottom line (`../design-system.md`, Bottom Line Block): one sentence of at most 22 words saying what the company is and its single most important figure, cited. No call, no bullets.

## 7. Charts

Inline SVG only, no libraries and no images, each in `<figure class="chart">` with a `<title>`. Palette colors only, all text at `font-size="11"`, and every plotted value shown on the page or taken from the cited pull. Same chart type and dimensions on every page.

- **Segment donut** (`viewBox="0 0 290 110"`): one `<circle cx="55" cy="55" r="40" fill="none" stroke-width="18">` per segment. With circumference `C = 2π × 40 = 251.33` and `share` as a fraction of LTM revenue:
  - `stroke-dasharray = "{share × C} {C − share × C}"`
  - `stroke-dashoffset = −(sum of the shares drawn before it) × C`
  - `transform="rotate(-90 55 55)"` on every circle, so the first segment starts at 12 o'clock and they run clockwise.

  Order segments largest first. Colors in sequence: `#1B2A4A`, `#4A6FA5`, `#C5A55A`, `#6C757D`, `#ADB5BD`; group anything under 5% as "Other" and use at most five segments. The legend sits to the right from x = 120: a 10px swatch and "{Segment} {XX}%" per row, 19px apart. A single-segment company gets one full navy ring labelled "Single reportable segment".
- **Geographic bars** (`viewBox="0 0 290 96"`): up to five rows 18px apart: region name at x = 0, a steel-blue bar starting at x = 92 with width `share% × 1.5`, and the percentage after the bar.
- **Share price** (`viewBox="0 0 290 140"`): a `<polyline>` of weekly closes in navy, x from 34 to 280, y from 118 (period low) to 18 (period high); three mid-gray gridlines at y = 18, 68 and 118 with the high and low prices labelled at the left; start and end month below; a `<figcaption>` reading "Daloopa stock prices, weekly closes (adjusted)".

Static HTML and SVG need no JavaScript. Do not add any.

## 8. Checks

Before saving, verify for every page:
- **Nothing overflows its zone.** Render the file and look at it if a browser is available; otherwise check that the description, bullets and tile labels are within their limits and that no table figure exceeds five digits plus separators. Fix overflow by shortening text, never by shrinking type or changing the grid.
- Segment shares sum to 100% (±0.5%), and segment revenue reconciles to total revenue within 2% or the difference is footnoted as eliminations or corporate.
- EV, the multiples and leverage recompute from the cited inputs on the shared definitions; LTM equals the sum of the four quarters.
- Every reported number in the financial table and the statistics box is a citation link; computed rows say "(calc.)"; every development has a date and a source.
- Row order, units and period columns are identical on all pages, and unsourced facts read "not disclosed".
- The applicable Final Checks in `../design-system.md` pass, and the firm-attribution rule in `../data-access.md` Section 4.5 is followed.

## 9. Save Report

Save one self-contained HTML file: `reports/{TICKER}_profile.html` for one company, or `reports/profiles_{TICKER1}_{TICKER2}_....html` for several (tickers in the order given). Generate it with a script (`../data-access.md` Section 8.1).

Structure: the stylesheet from Step 6 in `<head>`; one `<section class="page">` per company containing the header and the six `<div class="box">` zones in the order of the table above, then the `.foot`; and after the last page a `<div class="next-steps">` (screen only) naming two or three follow-on skills, such as `/tearsheet` for an analytical view of one name, `/comps` or `/comp-sheet` to compare the set, or `/ib-deck` for a full pitch.

**PDF (project repo only).** If `infra/deck_renderer.py` exists, convert with `python infra/deck_renderer.py --input reports/{file}.html --output reports/{file}.pdf`. Otherwise the HTML prints to PDF from any browser (landscape, no margins, background graphics on).

Tell the user where the HTML report was saved, and the PDF if rendered.

Summarize: how many pages were generated and for which companies; the grain, unit and currencies used; any tickers skipped; and which fields read "not disclosed" (ownership, management, a KPI).
