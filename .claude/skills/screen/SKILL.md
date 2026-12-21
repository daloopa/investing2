---
name: screen
description: "Idea-generation screen across a universe of companies for long and short candidates, using Daloopa fundamentals and KPIs. Use when asked to screen or rank a list, sector or universe for ideas. Don't use for a detailed comparison of a few named peers (industry), a buyer list (buyer-universe), or analysis of a single company."
argument-hint: TICKER1 TICKER2 ... [criteria] or a seed TICKER plus "industry"
---

Run an idea-generation screen across the universe specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access and citations; Section 8.5 peers), `../design-system.md` and `../report-template.html` (report format), `../earnings-methods.md` (Section 11 trend statistics, Section 5 guidance pairing, Section 2 earnings dates), `../valuation-conventions.md` (sector gate, share count, EV bridge, multiples), `../metrics-definitions.md` (pull windows, metric definitions, year-to-date cash flows) and `../kpi-taxonomy.md` (sector KPIs).**

`/inflection` finds what is changing inside one company. This skill runs the same test across many companies and ranks them, so the analyst knows which three or four names deserve a full day of work. It is a filter: its output is a short list with reasons, and every candidate still needs the follow-up skill named beside it.

## 1. Parse the Request
Split `$ARGUMENTS` into:
- **Universe:** a list of tickers, or one seed company whose industry is to be screened (for example "NVDA industry", or a sector description that names a company).
- **Criteria** (optional): conditions the user states ("revenue accelerating and EV/EBITDA under 15x", "guidance raised last quarter", "shorts only").
- **Firm name**, if the user gave one (`../data-access.md` Section 4.5).

If the user gives only a sector or theme with no ticker ("semicap equipment"), ask for one representative company to seed the universe, or a ticker list. Do not assemble a universe from memory.

Derive `SLUG`: a short kebab-case label for the universe (`semicap`, `us-restaurants`, `custom-12-names`).

## 2. Build and State the Universe
Do these in order. No screening data is pulled until the universe is stated.

1. **Candidates.**
   - Tickers given: look up each with `discover_companies`, one ticker per lookup, checking the returned name. Report any not found.
   - Seed given: look up the seed, take its `industry_id`, and list the industry with `discover_companies(industry_id=...)` (`../data-access.md` Section 8.5). Keep companies whose primary business matches the seed's; drop those for which it is a minor segment, and say which were dropped. A company from outside the list may be added only as a labelled out-of-industry addition with a one-line reason.
2. **Sector gate.** Classify every candidate by `../valuation-conventions.md` Section 1. Banks, insurers and other balance-sheet financials are screened on the financials metric set in Step 4 and ranked in their own table, never together with operating companies. REITs, pre-revenue and loss-making companies are flagged, and the multiples that do not apply to them show "n/m".
3. **Cap.** The default cap is 25 companies (the user may change it). If more qualify, make one preliminary pull of latest-quarter revenue for the candidates (`get_comparable_companies_fundamentals`), keep the 25 largest, and list the rest under "Universe exclusions" with the reason. This sizing pull is the only data pulled before the universe is stated.
4. **State the final universe** to the user: the names, the count, the sector-gate groups, and any exclusions. Then proceed.

**Anchor quarter.** Set it to the most common `latest_calendar_quarter` across the universe. A company whose latest quarter is earlier is screened on its own latest quarter and marked "one quarter behind, per Daloopa coverage as of {date}". Its older quarter is never compared silently against peers' newer one, and it is left out of universe medians.

For every company, note whether a `knowledge/{TICKER}/` folder or a fresh report exists (`../data-access.md` Sections 6 and 7); mention these beside the candidates in Step 8.

## 3. Pull the Common Metric Set
- **Display window:** the latest 4 quarters per company in the tables. **Pull window:** 12 calendar quarters ending at the anchor quarter (`../earnings-methods.md` Section 11; `../metrics-definitions.md` Section 1). All periods are calendar quarters and all labels are calendar labels: this is cross-company work.
- **Common lines.** Use `discover_comparable_companies_metrics` to find the metrics the universe shares and `get_comparable_companies_fundamentals` to pull them: revenue, gross profit, operating income, net income, diluted EPS, operating cash flow, capex, D&A. For lines the common set lacks (debt, cash, marketable securities, shares), pull per company with `discover_company_series` (`../data-access.md` Section 8.5).
- **Year-to-date cash flows:** run the check in `../metrics-definitions.md` Section 2 on every company's cash-flow items before computing anything from them.
- **Guidance series** where they exist: revenue and EPS or margin guidance, with the prior quarter's guide for the same target periods.
- **Sector KPIs.** Choose 2-4 from `../kpi-taxonomy.md` and use the same ones for every company so they rank together. A KPI reported by fewer than half the universe goes in a secondary table and is not used for ranking.
- **Prices.** One batched `get_stock_prices` call for all `company_ids`, as a range covering the last 7 days (`../data-access.md` Section 1.7).
- **Currency.** For companies that report in another currency, compare ratios, growth rates and margins only (`../metrics-definitions.md` Section 9).

Run the companies in parallel. Process saved results with a script and carry every `id` through so table cells are cited (`../data-access.md` Sections 4 and 8.1).

## 4. Compute Screening Metrics
All computed values are labelled "(calc.)". Definitions come from the shared references; this table says which to use, not how to compute them.

**Operating companies:**

| Metric | Definition |
|---|---|
| Revenue growth | Year over year, for each of the latest 4 quarters |
| Change in growth, and its score | `../earnings-methods.md` Section 11: latest growth minus the prior quarter's, in points, and that change ÷ the standard deviation of the company's own prior changes |
| Gross and operating margin, and change | Latest quarter, and the year-over-year change in bps, with its Section 11 score |
| Incremental operating margin | Year-over-year change in operating income ÷ year-over-year change in revenue. **"n/m" when revenue declined.** |
| FCF margin | LTM levered FCF ÷ LTM revenue (`../metrics-definitions.md` Section 4) |
| KPI growth | Year over year, with the Section 11 change and score, for each ranking KPI |
| Guidance direction | Step 5 |
| Market cap, EV | `../valuation-conventions.md` Sections 2 and 3. A screen normally uses the reported-diluted fallback share basis for every company: say so in the table's source line. |
| EV/Sales, EV/EBITDA, P/E, FCF yield | LTM, per `../valuation-conventions.md` Section 4, including its not-meaningful rules |
| Growth-adjusted multiple | EV/Sales ÷ LTM revenue growth %, and EV/EBITDA ÷ LTM EBITDA growth %. "n/m" when growth is below 1% or negative. |

**Financials** (banks, insurers; own table): revenue and EPS growth with the Section 11 change and score; return on equity; the sector KPIs from `../kpi-taxonomy.md` (net interest margin, efficiency ratio and credit costs for banks; combined ratio and book value per share growth for insurers); P/E and P/TBV. No gross margin, EBITDA, EV multiples or FCF.

Forward multiples are added only with sourced consensus (`../data-access.md` Section 3). Do not estimate forward numbers.

## 5. Guidance Direction
Classify each company's latest guidance as **Raised / Lowered / Maintained / Initiated / None**, under `../earnings-methods.md` Section 5.2: raise and cut are defined only between two guides for the **same target period**, issued in consecutive quarters. A quarterly guide has no prior value for its period and is never "raised".

- Use guidance series where they exist, and record the size of the change ("FY revenue midpoint +2.1%").
- Where a company has no guidance series, mark it "None / not determinable" at this stage. Do not search documents for all 25 companies: the document check is done for candidates only, in Step 8.

## 6. Apply the Screens
**If the user gave criteria:** translate each into an explicit test on the Step 4 metrics, state the test as you read it, apply it, and report pass or fail per company. If a criterion needs data the screen does not have, say so and apply the rest.

**Otherwise run the default screens.** A company can appear in more than one. Thresholds are defaults.

| Screen | Test | Needs |
|---|---|---|
| 1. Accelerating growth | Change-in-growth score above the Section 11 threshold, favorable direction, sustained (same direction for two consecutive quarters); stronger if a ranking KPI also scores | Any universe size |
| 2. Margin inflection | Operating-margin change score above the threshold, favorable, after flat or unfavorable changes in the prior two quarters | Any universe size |
| 3. Guidance movers | Raised (long list) and Lowered (short list), ranked by size of change | Any universe size |
| 4. Growth versus multiple | LTM growth and FCF margin both above the universe median while EV/EBITDA or EV/Sales is below it; ranked by growth-adjusted multiple | At least 8 companies with meaningful values |
| 5. Deteriorating quality (short candidates) | Growth decelerating for two consecutive quarters with a score beyond the threshold, operating margin down year over year, and a multiple above the universe median | At least 8 companies |

Screens 1 and 2 rank on each company's score against its own history, so a slow-growth sector and a volatile one are judged on the same footing. Growth-rate changes and ratio changes are ranked separately (Section 11).

**Small universes.** With fewer than 8 companies in a group (the default in `../earnings-methods.md` Section 11), skip the median-relative screens and the composite rank for that group, state the universe size, and present the table with screens 1-3 only.

**Composite rank** (8 or more companies): the sum of each company's percentile ranks on change-in-growth score, operating-margin change score, FCF margin and inverse growth-adjusted multiple, with a guidance adjustment (Raised up, Lowered down). It sets the default sort of the main table. It is an ordering aid, and the report says so.

## 7. Data Coverage
List every company dropped or partly screened, with the reason: not found; fewer than the quarters needed to score a change ("insufficient history"); missing series for a ranking metric; one quarter behind; price unavailable. A company missing one metric stays in the table with that cell blank and is excluded only from the screens that need it.

## 8. Select Candidates
Pick the **top 3-5 long candidates** and the **top 3-5 short candidates**, or fewer: do not fill slots with weak names, and "no shorts pass" is a valid result. For each candidate, and only for candidates:
- **Why:** the specific numbers that put it on the list, cited.
- **False-positive check:** read the guidance and results sections of its latest results press release (`../metrics-definitions.md` Section 7; `../earnings-methods.md` Section 7) for the causes that fake a signal: an acquisition or divestiture, a 53-week period, currency, an easy comparison, a one-time item, a redefined KPI. If the acceleration is inorganic, say so and demote the name. If the company's guidance direction was "not determinable" in Step 5, settle it from the same read.
- **Follow-up skill:** `/tearsheet` for an unfamiliar name, `/inflection` when the signal is a change in trend, `/bull-bear` or `/reverse-dcf` when it is a valuation gap, `/forensic` when the short case rests on quality of earnings.

## 9. Save Report
Save to `reports/screen_{SLUG}_{YYYYQn}.html`, where `{YYYYQn}` is the anchor quarter, with the quarter tag in the `<head>` (`../earnings-methods.md` Section 10). Write the HTML from `../report-template.html` per `../design-system.md`.

**Sortable table.** The ranked-universe table is a plain HTML table with a small inline vanilla-JS script that sorts rows when a header is clicked. This is the one script in the report; charts remain static SVG.
- Every `<td>` carries a numeric `data-sort` attribute (the raw number; empty when blank), so sorting never parses formatted text. Blank values sort last in both directions.
- Clicking a header toggles ascending and descending and marks the active column with an arrow.
- **DOM safety:** reorder existing rows with `appendChild()`; create the sort arrow with `createElement()` and set it with `textContent`. Never use `innerHTML`, `outerHTML` or `insertAdjacentHTML`. No external libraries.
- The table is fully readable with JavaScript disabled, pre-sorted by composite rank (or by change-in-growth score for a small universe).

Report outline:
1. **Title and meta line**: "Screen — {Universe label}", date, number of companies, anchor quarter, price date.
2. **Bottom-line block**: the call names the one or two companies that most deserve a full day of work and why, or says that nothing stands out; the three bullets are cited supporting numbers; the flip line says what would change the view.
3. **Long candidates** and **Short candidates**: prose tables (`class="text"`): rank, company, screens passed, why (key numbers, cited), false-positive check result, follow-up skill. One commentary block.
4. **Ranked universe** (sortable, `class="wide"`): rank, company, revenue growth, change in growth (pts) and score, gross margin, operating margin, margin change (bps) and score, FCF margin, guidance, EV/Sales, EV/EBITDA, P/E, growth-adjusted multiple, composite. Split into two tables if it does not fit (growth and margins; valuation). Financials, if any, get their own table with their own columns.
5. **Screen results**: one sub-section per screen (or per user criterion): the test and thresholds used, the companies passing, ranked, with the deciding numbers. A screen skipped for universe size says so.
6. **Sector KPIs**: companies as rows, each KPI and its year-over-year growth as columns.
7. **Universe and data coverage**: how the universe was built (tickers given, or seed and `industry_id`), out-of-industry additions with reasons, exclusions, companies partly screened or one quarter behind.
8. **Method**: windows, the Section 11 scoring, thresholds used, composite definition, share basis, price source and date.
9. **Next steps**, then the footer.

**Charts**, inline SVG built by script per `../design-system.md` (Charts in HTML Reports):
1. **Change in growth by company**: sorted horizontal bars of the latest change in year-over-year revenue growth (points), green or crimson by sign, candidates marked. With more than 12 companies, show the six largest in each direction.
2. **Growth versus multiple** (8 or more operating companies): LTM revenue growth on the horizontal axis against EV/EBITDA (or EV/Sales) on the vertical, universe medians as dashed lines, long candidates green, short candidates crimson. Label only the candidates and the extremes, so the label-gap check in the design system passes; every plotted company is in the ranked table.

**Next steps.** Choose 2-3 from `../data-access.md` Section 7: the follow-up skill named beside each top candidate, plus `/industry` or `/comp-sheet` for a full side-by-side of the short list.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved. Then give the top long and short candidates with the one number that earned each its place, the follow-up skill for each, and which companies were dropped for missing data. Be selective: a screen that flags half the universe has found nothing, and if only one name stands out, name one. Say so when a cheap stock is cheap for a reason and when an accelerating one is already priced for it.
