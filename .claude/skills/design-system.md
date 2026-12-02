# Design System

Shared formatting and styling reference for all skills. HTML reports are written directly from the template in `report-template.html` (in this same directory) using the rules below. Excel models, pitch decks and optional Word documents follow the same conventions in their own formats.

## Number Formatting

| Type | Format | Example |
|------|--------|---------|
| Currency (large) | `$X.Xbn` or `$X,XXXmm` | `$95.4bn`, `$2,345mm` |
| Currency (small) | `$X.XX` or `$X,XXX` | `$6.08`, `$1,234` |
| Percentages | One decimal + `%` suffix | `42.3%` |
| Multiples | One decimal + `x` suffix | `8.5x EV/EBITDA` |
| Growth rates | Signed + `%` suffix + context | `+12.3% YoY` |
| Basis points | Signed + `bps` | `+150bps` |
| Share counts | `X.XXbn` or `X,XXXmm` shares | `15.33bn shares` |

Right-align all numbers in tables. Never display raw unformatted numbers. Changes in a ratio or margin are stated in basis points, not percent.

## Analytical Density

A data point is worth more with its context and its implication:

1. **The data point itself**, cited (see `data-access.md` Section 4)
2. **Context**: vs. prior period, vs. peers, vs. guidance, vs. consensus where sourced
3. **Implication**: what it suggests (margin expansion, deceleration, thesis risk)

Example:
> Revenue: [$95.4bn](https://daloopa.com/src/123) (+6.1% YoY) — acceleration from +4.8% last quarter driven by the iPhone 16 cycle

Combine related metrics in one table (revenue, revenue growth and gross margin together) instead of one table per metric.

## Table Conventions

- **Columns** = time periods (left to right, chronological). **Rows** = metrics, grouped by category (P&L, margins, per-share, balance sheet).
- YoY growth rates go in italic sub-rows. If the prior-year period is outside the window, pull more history; do not print a placeholder.
- A source line follows every table: `<p class="source">Source: Daloopa (company filings)</p>`.
- **Tables that are not time series** (bridges, bills of materials, sensitivity grids, scorecards, peer comparisons, sources and uses) use whatever rows and columns suit them. The columns-are-periods and YoY sub-row rules apply only to tables of metrics over time.
- **Two kinds of table.** The default `<table>` is numeric: every column after the first is right-aligned and does not wrap. A table whose cells hold sentences (risks, debates, reasoning) takes `class="text"`, which left-aligns and wraps. Do not put prose in a default table or numbers in a text table.
- **Wide tables.** A table with 9 or more columns takes `class="wide"`, which tightens cell spacing. If it still does not fit the page, split it into two tables (for example inputs and outputs). `<div class="table-wrap">` (horizontal scroll) is the last resort, because a scrolled table is cut off in print. Never shrink a table's text.
- **Skeletons in skill files are descriptions, not markup to copy.** Write real HTML tables (`<thead>`, `<tbody>`, `<tr>`, `<td>`). Never put markdown pipe rows inside a `<table>` element.

## Commentary Blocks

A commentary block (`<blockquote>`) is 1-3 sentences that say what a table or chart shows and why it matters to the report's call. Write one **only where the table or chart changes or supports the conclusion**. A table that is there for reference needs no commentary. Do not attach a fixed checklist of observations to every table: say the one thing a reader should take from it, including the risk to the trend when that is the point.

Short formats (`/tearsheet`, `/earnings-flash`, `/profile`) use at most one commentary block per section.

## Analyst's Perspective

All analysis is written from the perspective of a **long/short equity investor** conducting fundamental research.

**Be critical, not promotional.** Management narratives are marketing until the data proves them. When results look good, ask whether they are sustainable, one-time, or already priced in. When trends look bad, ask whether the cause is cyclical or structural and whether management acknowledges it.

**Challenge the numbers.** Look for quality-of-earnings issues: revenue pulled forward, unsustainable margin drivers, channel stuffing signals, accounting changes. A beat is not bullish if it is low-quality.

**Be honest about valuation.** Do not anchor to the current price and work backwards. If a DCF implies 50% upside, say so, and say what has to go right. If a stock trades at 40x earnings with decelerating growth, say that it is expensive.

**Flag red flags explicitly**: deteriorating cash conversion, a growing GAAP to non-GAAP gap, rising DSOs, guidance cuts presented as conservatism, buybacks at highs.

**Assign conviction.** Where the data points in a clear direction, say so in precise language ("decelerating", "deteriorating", "unsustainable").

**Separate signal from noise.** A 10bps margin move is noise; a 300bps decline is signal. Lead with what changes the thesis.

## Report Structure

Every HTML report has, in this order:

1. **Title** (`<h1>`): company name, ticker, report type.
2. **Meta line** (`<p class="meta">`): date, price and its date. "Prepared by {FIRM_NAME}" appears here only if the user gave a firm name (`data-access.md` Section 4.5).
3. **Bottom-line block** (see Bottom Line Block).
4. **Executive summary** of 3-5 one-sentence takeaways, in longer reports only. Short formats skip it: the bottom-line block is the summary.
5. **Body sections** in the order the skill defines, with tables, charts and commentary.
6. **Next steps** (`<div class="next-steps">`): 2-3 follow-on skills chosen from the findings (`data-access.md` Section 7).
7. **Footer** (`<div class="footer">`): "Prepared by {FIRM_NAME} | Data sourced from Daloopa" when a firm name was given, otherwise "Data sourced from Daloopa".

Run the Final Checks before saving.

## Bottom Line Block

**Every report opens with the verdict.** Directly under the `<h1>` and meta line, before any table, place a bottom-line block:

```html
<div class="bottom-line">
  <div class="call">{One sentence: the conclusion a PM would act on. Not a description of the company.}</div>
  <ul>
    <li>{Supporting number 1, cited}</li>
    <li>{Supporting number 2, cited}</li>
    <li>{Supporting number 3, cited}</li>
  </ul>
  <div class="flip"><strong>What would change this view:</strong> {the one or two observable datapoints that would reverse the call}</div>
</div>
```

Rules:
- The call takes a position ("expectations look demanding: the price needs 24% growth for five years against 15% trailing"). "Mixed quarter with puts and takes" is not a call.
- The three bullets are the numbers the call rests on, each cited. No number appears here that is not in the body.
- Skills that present material rather than argue a view (`/profile`, `/comp-sheet`, model builds) replace the call with a one-sentence statement of what the document contains and its single most important figure.

## Charts in HTML Reports

**Every HTML report includes at least one chart, and usually two or three.** A chart earns its place when it shows a trend, a comparison or a range faster than the table does. Do not chart a single number.

Charts in HTML reports are **inline SVG**: no external libraries, no image files, no JavaScript. This works in every environment.

**Which chart for which job:**

| Purpose | Chart | Typical use |
|---|---|---|
| Trend over quarters | Bars for the level, line for the rate | Revenue + YoY growth; margin over time; a KPI over time |
| Composition | Stacked bars, or a horizontal 100% bar | Segment or geographic mix; cost structure |
| Bridge between two values | Waterfall | Revenue walk, EPS bridge, margin bridge, EV to equity |
| Valuation ranges | Horizontal range bars (football field) with a current-price line | Method comparison; scenario prices |
| Cross-company comparison | Horizontal bars, sorted | Peer multiples, growth, margins |
| Two-variable sensitivity | Heatmap table (shaded `<td>` cells, not SVG) | WACC × growth; price × volume |
| Scenarios | Three grouped bars or a range bar | Bull / base / bear |

**Construction rules:**
- Wrap each chart in `<figure class="chart">` with a `<figcaption>` source line, and add a `<title>` inside the `<svg>` describing the chart in one sentence.
- Use `viewBox="0 0 720 300"` (720 × 200 for range bars) with `width="100%"`. The template caps the rendered width at 720px, so the chart displays at native size and its text matches the page. A hero graphic drawn on a 960-unit viewBox (for example the `/bom` exploded view) uses `<figure class="chart wide">`, which caps at 960px.
- **Two text sizes only** inside an SVG: 12 for axis labels, data labels and legends; 14 bold for the title, in navy above the plot.
- Colors come only from the palette: navy for the primary series, steel blue for the secondary, gold for a highlight or line overlay, green and crimson only for positive and negative values.
- Horizontal grid lines only, in Mid Gray (`#E9ECEF`), with no box border. Labels in Dark Gray (`#6C757D`).
- Bars start at zero. If a line uses a second axis, label that axis and say so in the title.
- Label the data directly: a value on or above each bar; on a line, at least the first, last, high and low points.
- At most 3 series and 12 periods per chart. Split the chart if more is needed.
- **Every plotted value is a number shown in a table in the same report.** If a chart needs more periods than the main table shows, widen the table or add a compact "chart data" table under the chart. Never draw an illustrative or approximate shape.

**Compute the geometry with a script.** Bar heights, line points and label positions are calculated from the data by the same script that builds the tables, not written by hand. The script checks, and fails if violated:
- every coordinate and every label's bounding box lies inside the viewBox (estimate a label's width as 0.6 × font size × character count, and its height as the font size);
- no two label boxes are closer than 2px to each other. When they would be, offset the label vertically, or label every other point while keeping the first, last, high and low;
- the value axis maximum is about 115-125% of the largest value, so labels have headroom.

### Chart Styling

PNG charts for Word and deck outputs come from `infra/chart_generator.py` (project repo only; types `time-series`, `waterfall`, `football-field`, `pie`, `scenario-bar`, `dcf-sensitivity`). They follow the same palette, grid and label rules, and carry a "Source:" line. Pie charts exist only in this PNG path; in HTML reports, show composition with stacked or 100% bars.

**Fixed-canvas formats** state their own sizes in their own skill files, because their density differs from a reading page: `/profile` and `/ib-deck` (slide pages at a fixed pixel size), the `/supply-chain` dashboard, and the `/bom` exploded view. Within each, the same principle holds: a small fixed set of text sizes and no ad-hoc inline sizes. Any ordinary report sections those skills produce (bottom line, tables, commentary) use the standard scale.

## Final Checks

Before saving any report, verify:

1. **The bottom-line block is present** and takes a position.
2. **Citations follow `data-access.md` Section 4**: every reported Daloopa figure is linked; every computed value is marked "(calc.)" and its inputs appear, cited, in the report; every web-sourced fact names its publication and date.
3. **The arithmetic ties.** Segments sum to the total, or the difference is shown as "other / eliminations". Trailing-four-quarter figures equal the sum of the quarters. Growth rates and margins recompute from the table values. Bridges and waterfalls foot. Assert these in the script that builds the report.
4. **Periods are labelled and consistent**: fiscal labels for single-company work, calendar labels for cross-company work, never mixed in one table.
5. **Estimates and assumptions are labelled** as such, including any default (risk-free rate, beta, premium).
6. **Nothing is a placeholder**: no `{TICKER}`, `XX`, `$XXX`, or "N/A" where the data exists. Where data is unavailable, say what is missing and why, or drop the row or column.
7. **Charts match the tables**, and the chart script's bounds and label-gap checks passed.
8. **The report ends with "Next steps"**, then the footer.

If a check fails, fix the report. Do not ship it with a note about the problem.

## Color Palette

Consistent across charts, PDF, deck, and model:

| Role | Color | Hex |
|------|-------|-----|
| Primary | Navy | `#1B2A4A` |
| Secondary | Steel Blue | `#4A6FA5` |
| Accent | Gold | `#C5A55A` |
| Positive | Forest Green | `#27AE60` |
| Negative | Crimson | `#C0392B` |
| Light Gray | — | `#F8F9FA` |
| Mid Gray | — | `#E9ECEF` |
| Dark Gray | — | `#6C757D` |
| Near Black | — | `#343A40` |

Chart color sequence: Navy, Steel Blue, Gold, then grays.

## Output Formats

| Skill Type | Primary Output | Secondary | Notes |
|------------|---------------|-----------|-------|
| Building block analysis | .html | — | Self-contained styled HTML; opens in any browser |
| Research notes | .html | .docx on request | Word only if the user asks |
| Financial models | .xlsx | — | |
| Pitch decks | .pdf | .html (source) | HTML is the working format; PDF is the deliverable |
| Comp sheet models | .xlsx | — | |
| Knowledge base | .md | — | The one markdown deliverable: written for an agent to read back |

Apart from the knowledge base, never deliver raw markdown as a final output.

## Typography

- Primary font: system sans-serif stack (Segoe UI, -apple-system, Arial).
- Slide content (deck): 11-14px with generous line-height.

**HTML reports use one type scale, defined as CSS variables in the template, and nothing else:**

| Role | Variable | Screen size |
|---|---|---|
| Report title (`h1`) | `--fs-h1` | 26px |
| Section heading (`h2`) | `--fs-h2` | 20px |
| Sub-heading (`h3`) | `--fs-h3` | 16px |
| Bottom-line call | `--fs-call` | 17px |
| Body text, lists, commentary blocks | `--fs-body` | 14px |
| Table cells | `--fs-table` | 13px |
| Table headers, source lines, captions, footnotes, footer | `--fs-small` | 12px |

- **Never write a `font-size` in an inline `style` attribute or add new font-size rules.** Use the template's elements and classes: `.meta` for the line under the title, `.source` for the source line under a table, `.footnote` for notes, `figcaption` under charts. Text that needs to be smaller than `--fs-small` does not belong in the report.
- **The page has a fixed reading width** (1040px, centered). Do not override `max-width` on `body`.
- Print uses the same scale at a smaller root size, set by the template's `@media print` rule, on whatever paper size the reader's printer uses.

## HTML Report Template

The template is the file `report-template.html` in this directory. It holds the complete CSS (type scale, table variants, chart, bottom-line, next-steps and footer rules) and a body skeleton showing the order of the parts.

To write a report:
1. **Read `report-template.html`** and copy its entire `<style>` block into the report verbatim. Do not retype the CSS from memory and do not edit it. The report must be self-contained, so the CSS is inlined, not linked.
2. Fill the `<body>` following Report Structure above, using `<h1>`-`<h3>` for headings, `<table>` for data, `<blockquote>` for commentary, `<figure class="chart">` for charts and `<a>` for citation links.
3. Generate the file with a script when the report has more than a few tables (`data-access.md` Section 8.1), so numbers, citations and chart geometry come from the pulled data.

Do not generate React or JSX components, or a JavaScript application that calls the data tools: call the tools yourself and write the final HTML with the real data in it.
