---
name: earnings-review
description: "Full earnings analysis of the latest reported quarter: results versus prior periods and guidance, segment and KPI trends, margin drivers and outlook changes. Use when asked to review or analyze a company's most recent earnings in depth. Don't use for a quick first read on the day of the print (earnings-flash), preparation before the print (earnings-prep), or a language comparison between calls (call-diff)."
argument-hint: TICKER
---

Perform a comprehensive earnings analysis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md`, `../design-system.md` (with `../report-template.html`), `../earnings-methods.md`, `../metrics-definitions.md`, `../valuation-conventions.md` and `../kpi-taxonomy.md`.**

This is the full analysis of a reported quarter. The report a reader sees is short: the verdict, one results table, the guide and what it implies for the rest of the year, three drivers, three risks. The supporting tables go in an appendix. Three analyses belong to other skills and get only a short summary here (`../earnings-methods.md` Section 9): the full guidance record (`/guidance-tracker`), the language comparison (`/call-diff`) and read-throughs to other companies (`/read-across`). This skill owns the implied-remainder calculation.

## 1. Setup and Ingestion Gate
Run the standard company setup (`../data-access.md` Section 1.2), then the ingestion gate in `../earnings-methods.md` Section 1. Call the quarter under review **Q0**. Use fiscal labels throughout.

From the prior-reports check, note any `/guidance-tracker`, `/call-diff` and `/read-across` reports for Q0, and the previous quarter's review. If `knowledge/{TICKER}/thesis.md` exists with `status: active`, read its pillars.

## 2. Pull the Numbers
**Display:** 8 quarters. **Pull:** 12 quarters ending at Q0 (`../metrics-definitions.md` Section 1), so every displayed quarter has a year-over-year comparison. Check cash flow items for year-to-date reporting before any calculation (Section 2 of that file). Definitions of EBITDA, FCF and the ratios are in its Section 4.

- **P&L**: revenue, gross profit, cost of revenue by type where disclosed, R&D, SG&A, operating income, D&A, net income, diluted EPS, diluted share count
- **Non-GAAP**: the company's non-GAAP operating income and EPS where reported, and the excluded items (stock-based compensation, restructuring, amortization)
- **Cash flow and balance sheet**: operating cash flow, capex, stock-based compensation, receivables, inventory, deferred revenue
- **Breakdowns**: segment revenue and profit, geographic revenue
- **Operating KPIs** (`../kpi-taxonomy.md`; `knowledge/{TICKER}/kpis.md` if present; discover without a period filter). Priority: the KPIs management led with, the ones that lead revenue (backlog, RPO, bookings, net adds, deferred revenue), the ones the company guides on, and any KPI dropped or redefined this quarter
- **Guidance series** for the quarter before Q0 (the guide for Q0), for Q0 (the new guides), and for the earlier quarters of the current fiscal year (the path of the full-year guide)

Keep operating KPIs separate from financial lines. Footnote one-time items that distort a quarter so the year-over-year comparison is not misleading.

## 3. What the Quarter Showed
Compute, with a script:
- Year-over-year growth for revenue, EPS, each segment and each KPI, for all 8 displayed quarters, and whether growth accelerated or decelerated in Q0
- Gross, operating and net margin, and the year-over-year change in bps
- R&D and SG&A as a share of revenue; whether cost of revenue grew faster or slower than revenue

Then explain the result. For revenue: which segments carried or dragged it, and whether growth came from volume, price or mix (use the revenue build for the business model in `../kpi-taxonomy.md`). For each margin that moved: the cause (pricing against cost inflation, mix, scale against investment, a one-time item, currency). Note seasonality where it explains a sequential swing.

## 4. Guidance: the Result, the New Guide and the Implied Remainder
**Q0 against its guide.** Pair and classify each guided metric per `../earnings-methods.md` Section 5. Name the benchmark in every verdict (Section 4). For context on whether this result was typical, take the record and the guidance-implied bar from a `/guidance-tracker` report that qualifies for reuse (`../data-access.md` Section 7) and link to it; without one, pair only the last four quarters for the metrics discussed here, show them as a table with no statistics, and point to `/guidance-tracker {TICKER}`.

**The new guide.** List what management guided for next quarter and for the fiscal year, on its stated basis. Classify any change to a full-year guide as a raise, cut or maintain per Section 5.2.

**Implied remainder.** Where a full-year guide exists, run the calculation in `../earnings-methods.md` Section 6 for each guided metric and show the working: the change in the full-year guide, the quarter's beat, the implied change to the remaining quarters, and the growth the remainder requires against the same quarters a year earlier. State the reading in plain words ("the $1.0bn raise is smaller than the $1.6bn beat: the rest of the year was cut by $0.6bn").

**Consensus**, only where a source provides it (`../data-access.md` Section 3), named and dated. Otherwise "consensus not available".

## 5. Read the Call
Read the Q0 results release and the call transcript in full (`../earnings-methods.md` Section 7). Extract: management's explanation of the quarter's drivers, the outlook and its stated assumptions, segment commentary, items called out as one-time, and two or three direct quotes where the wording matters, each cited.

**Language changes.** `/call-diff` owns the comparison with the prior quarter. Reuse its report for Q0 if one qualifies; otherwise mention a change only when it bears on this report's conclusion, and point to `/call-diff {TICKER}`.

**Expert calls (optional)**, per `../earnings-methods.md` Section 8: one short section on where insiders confirm management's account, contradict it, or describe something not yet in the numbers. Each view is labelled as opinion and cited.

## 6. Quality of the Result
Before calling the quarter good or bad, check what it was made of, using the figures pulled in Step 2:
- **Cash conversion**: `CFO ÷ (NI + D&A + SBC)` on an LTM basis (`../metrics-definitions.md` Section 4), and its direction
- **GAAP to non-GAAP gap**: the size of the excluded items as a share of non-GAAP operating income, and whether it is widening
- **Stock-based compensation** as a share of revenue, and the change in diluted shares over the year
- **Receivables against revenue**: year-over-year growth of each; deferred revenue where it is material
- **One-time items** in the quarter and their effect on the headline numbers

Report only what is notable. If a check raises a concern, say so and point to `/forensic`, which owns the full treatment.

## 7. Market Reaction and Valuation
Compute the reaction to the Q0 release per `../earnings-methods.md` Sections 2 and 3, and state the convention. Set it against prior prints: reuse the reaction table from the `/guidance-tracker` report if one qualifies; otherwise compute the previous four and show them as a table (no average at that sample size).

From the latest close and the trailing four quarters, compute market cap, EV, trailing P/E and EV/EBITDA using the definitions in `../valuation-conventions.md` Sections 2 to 4, each marked "(calc.)". Say in one line what the market is paying for this growth rate after the print. Do not go further: `/comps` and `/reverse-dcf` own valuation.

Analyst reactions and price-target changes are optional. Include them only from a permitted source (`../data-access.md` Sections 2.5 and 8.6); do not run generic news or price-target queries.

## 8. Drivers, Risks and What It Means for Others
**Three drivers.** The three things that most determine where results go from here, each with its number: for example a KPI trajectory and what it implies for next quarter's revenue, a backlog or deferred-revenue build and when it converts, a margin lever and how much of it is left.

**Three risks.** The three most likely ways the forward view breaks, each with the assumption it attacks and the datapoint that would show it. If the guide needs several things to go right at once, say so.

**The single metric to watch next quarter**, and the level that would change the view.

**Read-throughs.** `/read-across` owns this. If its report for Q0 qualifies for reuse, give its top three names, one line each, and link to it. Otherwise name the three related companies most affected, one line each (the cited datapoint and the direction), and point to `/read-across {TICKER}`. No additional data pulls for this.

**Thesis check**, only if an active `thesis.md` exists: which pillars this quarter confirmed and which it weakened, one line each. `/thesis-tracker` does the scoring.

## 9. Save Report
Save to `reports/{TICKER}_earnings_review_{Q0}.html` (Q0 as `YYYYQn`) with `<meta name="daloopa-quarter" content="{Q0}">`, using the `<style>` block from `../report-template.html`. Build the tables and charts with a script from the pulled data (`../data-access.md` Section 8.1), asserting that segments sum to revenue and that every growth rate and margin recomputes from the table.

**Main report** (length target in `../earnings-methods.md` Section 10):
1. Title "{Company} ({TICKER}) — Earnings Review, {fiscal label of Q0}" and the meta line.
2. **Bottom-line block.** The call is the verdict on the quarter that a PM would act on, for example: "Above the guide, but on price: units fell for a third quarter and the full-year raise is smaller than the beat." Three cited supports, and what would change the view.
3. **Results table**: Q0 against the year-ago quarter and the prior quarter, with the guide and its classification where one exists. Rows: revenue, the main segments, gross and operating margin, EPS, FCF (calc.) and the lead KPIs.
4. **Chart 1, revenue and growth**: bars for quarterly revenue over 8 quarters, a line for year-over-year growth on a labelled second axis.
5. **Guidance and implied remainder**: the Q0 result against its guide, the new guides, and the implied-remainder working as a small table. **Chart 2, range versus actual** for the primary guided metric, over the quarters paired in Step 4: a vertical bar from guide low to high (steel blue) with the actual as a dot (green on the favorable side of the range, crimson on the unfavorable side, navy within it), and the new guide at the right.
6. **What drove the quarter**: the revenue and margin explanation from Step 3, in prose, with management's account from Step 5 and where the numbers support or contradict it. Quality-of-result findings from Step 6, only those that are notable.
7. **Market reaction and valuation** (Step 7), briefly.
8. **Three drivers, three risks, the metric to watch.**
9. **Read-throughs** (three lines) and the thesis check if applicable.
10. **Next steps** (`../data-access.md` Section 7), chosen from what this quarter showed.

**Appendix** (`<h2 id="appendix">`), tables for reference, with commentary only where one changes the conclusion:
- Financials, 8 quarters, with year-over-year sub-rows
- Margins and cost ratios, 8 quarters, and **Chart 3, margin trend** (gross, operating and net margin lines)
- Segment and geographic revenue with growth
- Operating KPIs, with any disclosure gap or redefinition noted
- Non-GAAP reconciliation items and the quality checks
- Prior reactions table; expert views if calls were available

Then the footer. Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved and give the call in one sentence, followed by the two or three findings that matter most: whether the result is sustainable or flattered, any quality concern, and what the guide implies for the rest of the year.
