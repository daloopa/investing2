---
name: industry
description: "Cross-company industry comparison across several tickers: growth, margins, KPIs and relative positioning. Use when asked to compare companies in a sector or to rank peers operationally. Don't use for a peer-multiple valuation of one target (comps), an Excel comp workbook (comp-sheet), an idea screen for longs and shorts (screen), or how one company's results affect others (read-across)."
argument-hint: TICKER1 TICKER2 ...
---

Perform an industry comparison across the companies specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, peers, reuse), `../design-system.md` (formatting, charts, final checks), `../metrics-definitions.md` (metric definitions, pull windows, sector applicability, currency), `../valuation-conventions.md` (share count, enterprise value, multiples) and `../kpi-taxonomy.md` (operating KPIs).** This skill cites them and does not restate them.

The user gives tickers separated by spaces. The report puts those companies side by side on growth, margins, cash generation, operating KPIs and trailing valuation, and says who is ahead, who is behind, and whether the multiples reflect it. It is a comparison of the names given: the full multiples and implied-value work is owned by `/comps`, the spreadsheet version by `/comp-sheet`, and a ranked scan of a wider universe by `/screen`.

## 1. Setup

- **Tickers.** Compare up to 8 companies. If the user gives more, keep the 8 largest by revenue after the lookup, list the ones dropped, and suggest `/screen` for the full set. With one ticker, tell the user this skill needs at least two and point to `/comps`.
- **Standard company setup** (`../data-access.md` Section 1.2) for every ticker, one lookup per ticker, in parallel. Capture `company_id`, `industry_id`, `latest_calendar_quarter` and the fiscal year-end of each.
- **Anchor.** Use the earliest `latest_calendar_quarter` across the group as the common anchor, so every company has data in every column. Say which companies have a later quarter available that is not shown.
- **Comparability check.** Apply `../metrics-definitions.md` Section 8 and `../valuation-conventions.md` Section 1. If the group mixes balance-sheet financials with operating companies, do not force one metric set on both: compare each sub-group on its own metrics and say so. Note companies that do not share an `industry_id`, and companies that report in another currency (ratios and growth rates only, per `../metrics-definitions.md` Section 9).
- **Knowledge base.** Read `knowledge/{TICKER}/index.md` for any company that has one, and `knowledge/industry-{slug}/` if a matching folder exists.

## 2. Financial Data

Display window: the latest 4 calendar quarters, plus LTM. Pull window: 8 quarters back from the anchor, which supplies year-over-year growth for each of the 4 displayed quarters, the LTM figures, and LTM growth against the prior LTM (`../metrics-definitions.md` Section 1).

First call `discover_comparable_companies_metrics` for the group to see which metrics every company shares, and pull those with `get_comparable_companies_fundamentals`. Fill what the common set lacks with `discover_company_series` per company (`../data-access.md` Section 8.5). For each company:

- Revenue, gross profit, operating income, net income, diluted EPS
- D&A, operating cash flow, capex (check the year-to-date convention on the first cash-flow pull: `../metrics-definitions.md` Section 2)
- R&D expense and stock-based compensation
- Latest balance sheet: the debt, cash and share-count items the EV bridge needs (`../valuation-conventions.md` Sections 2 and 3)
- Segment revenue

Compute, all "(calc.)" and all per the definitions in `../metrics-definitions.md`: margins, EBITDA, levered FCF, YoY growth per quarter, LTM totals, LTM growth, R&D and SBC as a percentage of revenue, capex as a percentage of revenue.

**Prices.** One batched `get_stock_prices` range call for all companies covering the last 13 months (`../data-access.md` Section 1.7). Take each company's latest close and its close one year earlier (the last close on or before that date). One-year performance is the ratio of the two adjusted closes.

## 3. Operating KPIs

Pick the business-model row in `../kpi-taxonomy.md` and search every company with the same keywords, without a period filter first, so the comparison is like-for-like wherever disclosure allows. Use `knowledge/.../kpis.md` series maps where they exist. Sort the result into KPIs every company reports (comparable), KPIs some report, and KPIs unique to one company. Only the first group goes in the side-by-side table; the others are listed with a note on who discloses what.

## 4. Compare

- **Align on calendar quarters.** Every table uses calendar period labels. Never mix fiscal labels across companies.
- **Rank** the companies on each headline metric: LTM revenue growth, latest-quarter growth and whether it is accelerating, gross and operating margin and their change over a year, FCF margin, and each comparable KPI.
- **Flag distortions**: one-time items, acquisitions that inflate growth, and definitional differences (a company whose gross margin excludes costs that peers include).
- **Trailing valuation.** For each company compute market cap, EV, EV/Sales, EV/EBITDA, P/E and FCF yield on an LTM basis, exactly as `../valuation-conventions.md` defines them (same share basis and EV bridge for every company; multiples that are not meaningful shown as "NM"). Add one-year price performance.
- **Valuation relative to fundamentals.** Set each company's multiple beside its growth and margin rank. State the finding in those terms: "trades at the group's lowest EV/EBITDA while ranking second on growth and first on margin", or "the highest multiple in the group on the slowest growth". Do not call a stock mispriced on this evidence alone: trailing multiples of a hand-picked group do not establish value. Say what would have to be true for the gap to be justified, and point to `/comps` or `/reverse-dcf` for the test.

## 5. Why the Numbers Differ

Qualitative support is short and targeted. For each company read the most recent earnings call transcript (list it with `discover_company_documents` and read it with `get_document_content`, preferring the non-internal version: `../data-access.md` Section 8.3) and take from it: how management describes its competitive position, the one or two strategic priorities, and any direct reference to another company in the group. If a transcript is unavailable, read Item 1 (Competition) of the latest 10-K instead. Use phrase searches only to chase a specific point, within the search budget.

**Expert calls (optional).** For each company, call `get_expert_call_transcripts(company_id)` (`../data-access.md` Sections 1.8 and 8.4). Use views on share shifts, pricing and switching, especially calls that mention another company in the group, as labelled and cited opinion.

## 6. Save Report

Save to `reports/{TICKER1}_{TICKER2}_..._industry_comp.html` (tickers in the order given), written from `../report-template.html`. Generate it with a script (`../data-access.md` Section 8.1).

**Sections, in order:**

1. **Title and meta line.** "{Group label}: {TICKER1} vs {TICKER2} ... — Industry Comparison"; date, price date, "calendar quarters through {anchor}".
2. **Bottom-line block.** The competitive verdict in one sentence: who is gaining, who is losing, and how valuation lines up with that. Three cited supports: the growth spread between leader and laggard, the margin spread, and the valuation gap set against them. Then what would reorder the ranking.
3. **Group and comparability.** One table, companies as rows: name, fiscal year-end, latest quarter available, reporting currency, business-model note. One or two sentences on what limits the comparison.
4. **Scorecard: latest quarter and LTM side by side.** Companies as columns, metrics as rows, in two blocks: the latest common quarter (revenue, YoY growth, gross margin, operating margin, EPS) and LTM (revenue, growth vs. prior LTM, operating margin, EBITDA margin, FCF margin, R&D %, SBC %, capex %). With more than 7 companies, give the table `class="wide"`.
5. **Trend tables, one per metric.** Each has companies as rows and the 4 quarters as columns: revenue growth YoY, gross margin, operating margin. Three small tables read better than one table with a company-by-quarter grid.
6. **Chart 1: growth.** Sorted horizontal bars of LTM revenue growth, one per company, leader in navy, the rest steel blue, declines in crimson, with a line at the group median.
7. **Chart 2: margins.** Sorted horizontal bars of LTM operating margin with a median line; paired gross and operating bars if the gap between them is the story.
8. **Operating KPIs.** The comparable-KPI table (companies as columns, latest value and YoY change), then the list of KPIs that are not comparable and who reports them.
9. **Segments.** For each company, its segments' LTM revenue and YoY growth, only where segment growth explains a ranking.
10. **Valuation relative to fundamentals.** Companies as rows: market cap, EV, EV/Sales, EV/EBITDA, P/E, FCF yield, one-year price performance, growth rank, margin rank. The source line gives the price date and notes that prices are adjusted.
11. **Rankings summary.** Companies as rows, one column per dimension (growth, profitability, cash generation, valuation), each cell a rank.
12. **Why the numbers differ.** Three to five findings from the transcripts and expert calls, each tied to a number above and cited.
13. **Next steps**, then the footer.

Add a commentary block only where a table or chart supports the verdict.

**Run the Final Checks in `../design-system.md` before saving.** For this skill also confirm: every table uses calendar labels; every company is compared on the same quarters; LTM figures equal the sum of their four quarters; each rank matches the values in its table; every company uses the same share basis, EV bridge and EBITDA definition; and no currency amounts are compared across reporting currencies.

Tell the user where the HTML report was saved.

Give a clear competitive verdict: who is winning, who is losing, which company has the strongest position and which looks most vulnerable, and how each multiple sits against its growth and margins. Rank them honestly, and state what limits the comparison: differences in business mix, fiscal calendars, currencies or KPI definitions.
