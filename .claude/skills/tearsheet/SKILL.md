---
name: tearsheet
description: "Quick one-page company overview with key financials, KPIs, recent trends and valuation snapshot from Daloopa data. Use when asked for a tearsheet, snapshot or quick overview of one company. Don't use for a full report (research-note), a slide-format profile (profile), a quarter deep dive (earnings-review), or a single data lookup."
argument-hint: TICKER
---

Generate a concise company tearsheet for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` and `../report-template.html` (report format), `../metrics-definitions.md` (EBITDA, FCF, pull windows, year-to-date cash flows), `../valuation-conventions.md` (share count, EV, multiples, sector gate) and `../kpi-taxonomy.md` (operating KPIs).** Those files define the metrics; this skill does not restate formulas.

A tearsheet is the snapshot an analyst pulls up before a meeting. **It is short by design: one screen of conclusions, one financial table, one multiples table, one KPI table, one chart.** Target two printed pages and do not exceed them. Anything that needs more room belongs in the skill named under Next steps.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

**Sector gate** (`../valuation-conventions.md` Section 1): for banks, insurers and other balance-sheet financials, replace EBITDA, FCF and EV-based multiples with the measures the gate names (P/E, P/TBV, ROE, and the capital or underwriting KPIs from `../kpi-taxonomy.md`). For REITs use FFO-based measures. Say in the report which basis is used.

## 2. Data Pull
**Display window: 8 quarters. Pull window: 15 quarters**, which supports YoY growth on all 8 displayed quarters and LTM multiples at 12 quarter-ends (`../metrics-definitions.md` Section 1). Process the pull with a script (`../data-access.md` Section 8.1).

- **Financials**: revenue, gross profit, operating income, D&A, net income, diluted EPS, operating cash flow, capex
- **Valuation inputs**: the share-count, debt, cash and securities items the EV bridge needs (`../valuation-conventions.md` Sections 2-3)
- **Operating KPIs**: discover without a period filter first, using `../kpi-taxonomy.md` and `knowledge/{TICKER}/kpis.md` if it exists. Choose the **three** business-driver KPIs that best explain the stock. Financial line items, share count and buybacks are not KPIs. A metric the company only mentions on calls and Daloopa does not carry as a series is shown as cited commentary, not as a table row. If the company discloses fewer than three, show what exists and state the disclosure gap in one line.
- **Segment revenue** for the latest quarter and the same quarter a year earlier

Run the year-to-date check on cash-flow items and the split check on per-share figures before computing anything (`../metrics-definitions.md` Section 2; `../valuation-conventions.md` Section 5). EBITDA and FCF follow `../metrics-definitions.md` Section 4.

## 3. Prices and Multiples
One `get_stock_prices` range covering the last three years (`../data-access.md` Section 1.7). From it, with a script: the latest close, the 52-week high and low on a closing basis, the year-to-date change, and the close at each of the 12 fiscal quarter-ends.

Compute EV/Sales, EV/EBITDA, P/E and FCF yield exactly as defined in `../valuation-conventions.md` Sections 2-4, now and at each of the 12 quarter-ends. For each multiple report: current, median, low and high of the 12, the current reading against the median, and `n`. Apply the NM rules; a multiple that is NM today is shown as "NM" with the reason.

One sentence of interpretation: is the stock cheaper or dearer than its own three-year record, and did growth and margins move the same way? This is a snapshot, not a valuation.

## 4. Latest Call
Read the most recent earnings call transcript in full (`../data-access.md` Section 8.3; non-internal version). Take from it: a two-sentence business description if `knowledge/{TICKER}/business.md` does not supply one, the three most important recent developments, and the outstanding guidance. Use searches only for a specific gap.

**Expert calls (optional)**: per `../data-access.md` Sections 1.8 and 8.4. At most one bullet, the most notable recent insider view, labelled as opinion and cited.

**News (optional)**: add up to three dated items only from the company's own 8-Ks, press releases or investor-relations newsroom (`../data-access.md` Section 8.6). Do not run generic news searches. If nothing citable is found, omit the section.

## 5. Tensions and Monitors
- **Three key tensions**: the bull/bear debates that matter most, one line each in the form "{bullish factor} vs {bearish factor}", each tied to a number in the report. At least one comes from the multiples.
- **Three monitors**: the metrics to check next quarter, each as "metric: current value; above X confirms {what}; below Y signals {what}".

If `knowledge/{TICKER}/thesis.md` exists with `status: active`, relate the tensions to its pillars.

## 6. Save Report
Save to `reports/{TICKER}_tearsheet.html`, written from `../report-template.html` per `../design-system.md`.

**One chart** (inline SVG): 8 quarterly revenue bars with the YoY growth line on a labelled second axis. Every plotted value is in the financials table.

**Sections, in order:**
1. **Title and meta line**: company, ticker, date; latest close and its date; 52-week range; year-to-date change.
2. **Bottom-line block**: one sentence on the state of the business and whether the valuation is warranted; three cited numbers (typically growth, a margin or the lead KPI, and one multiple against its own median); what would change the view. This is the only summary: no executive summary, no introduction.
3. **Business description**: two sentences.
4. **Key Tensions**: the three lines from Step 5.
5. **Financials and Margins (8 quarters)**: one table. Rows: revenue and YoY; gross margin; operating income and operating margin; EBITDA (calc.); net income; diluted EPS and YoY; levered FCF (calc.). Use `class="wide"`. The chart follows it. If the business is strongly seasonal, say so in the source line.
6. **Valuation vs. Own History**: one table. Rows: the four multiples. Columns: current, 3-year median, low, high, current vs. median, n. Under it, one line giving diluted market cap, EV and the share-count basis, a footnote that prices are adjusted, and the sentence of interpretation.
7. **Operating KPIs (8 quarters)**: one table with the three KPIs, and the latest-quarter segment mix with YoY growth as a final group of rows.
8. **Recent Developments**: three bullets from the call, with citations; the optional expert-call bullet; the optional news items.
9. **What to Watch**: the three monitors.
10. **Next steps** (`../data-access.md` Section 7): for example `/reverse-dcf` if the multiples are stretched, `/inflection` if a KPI is turning, `/bull-bear` to work through the tensions. Then the footer.

At most one commentary block, under the financials table, and only if it supports the call. Citations, firm attribution and the reuse rule follow `../data-access.md` Sections 4, 4.5 and 7.

**Run the Final Checks in `../design-system.md` before saving.**

Tell the user where the report was saved, and give a two-sentence read: the biggest risk, and whether the valuation looks warranted against the growth trajectory and the stock's own history.
