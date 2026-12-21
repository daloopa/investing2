---
name: dcf
description: "Discounted cash flow valuation with WACC, terminal value and sensitivity analysis for one public company. Use when asked to build a DCF or estimate intrinsic value. Don't use for what the current price already implies (reverse-dcf), peer-multiple valuation (comps), a summary of several valuation methods (football-field), or general finance definitions."
argument-hint: TICKER
---

Build a discounted cash flow (DCF) valuation for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below), `../metrics-definitions.md` (pull windows, year-to-date cash flows, operating NWC) and `../kpi-taxonomy.md` (operating KPIs).**

`../valuation-conventions.md` defines the share count, the EV bridge, unlevered free cash flow, WACC, discounting, terminal value and the sensitivity grid. This skill applies those definitions and does not restate them. Where a step names a section ("Conventions §7"), it means that file.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

Apply the sector gate (Conventions §1) before pulling anything else, and state the outcome in the report:
- **Banks, insurers and other balance-sheet financials:** an FCF DCF does not apply. Run the excess-return model instead: project book value and ROE for 5 years from the last 12 quarters and guidance, compute `equity value = book value + PV of (ROE − cost of equity) × beginning book value`, discount at the cost of equity (Conventions §7), and let the excess return fade to zero after year 5 unless a durable advantage is argued. There is no EV bridge and no WACC. Title the report "Excess-Return Valuation" and skip Steps 4-8 below except the share count and the sensitivity grid (cost of equity × terminal ROE).
- **Captive finance arm:** value the industrial business ex-finance with this skill and say how the finance arm was excluded.
- **REITs and pre-revenue companies:** stop. Tell the user this skill does not apply and point to `/comps` (P/FFO) or a scenario framework (`/bull-bear`).
- **Loss-making with revenue:** continue, but the bottom line must state that the value rests on the projected path to margin, and show the year in which UFCF turns positive.

## 2. Data Pull
**Display window: 8 quarters. Pull window: 12 quarters** back from `latest_calendar_quarter` (YoY growth and LTM figures at the 8 displayed quarter-ends). Check the cash flow items for year-to-date reporting before any other calculation (`../metrics-definitions.md` Section 2).

- **Income statement:** revenue, operating income (EBIT), D&A, stock-based compensation, interest expense, interest income, pre-tax income, income tax, net income, diluted EPS
- **Cash flow:** operating cash flow, capex
- **Balance sheet (each quarter-end):** the EV bridge items in Conventions §3 (short- and long-term debt, finance leases, preferred, non-controlling interests, cash, short- and long-term marketable securities) and the operating NWC components in `../metrics-definitions.md` Section 4
- **Shares:** period-end basic shares, and option, RSU and convertible detail if disclosed (Conventions §2); diluted weighted-average shares as the fallback
- **Drivers:** segment revenue, segment KPIs chosen from `../kpi-taxonomy.md` (use `knowledge/{TICKER}/kpis.md` first if it exists), and guidance series

Compute EBITDA per `../metrics-definitions.md`. Check the window for a stock split before combining prices with per-share data (Conventions §5).

## 3. Market Inputs
- **Price:** latest close, plus the close at each of the 8 displayed quarter-ends, per `../data-access.md` Section 1.7. Never default or estimate the price.
- **Beta and risk-free rate:** per `../data-access.md` Section 2, with source, date and (for beta) window stated. Defaults are labelled "default assumption".
- **Own-history multiples:** LTM EV/EBITDA and P/E at the 8 displayed quarter-ends (Conventions §4). These anchor the exit multiple and the sanity checks.

## 4. WACC
Build WACC exactly as in Conventions §7 and show every input in a table with its source. The equity risk premium is an assumption: label it and carry it into the sensitivities in Step 8. Report any flag the conventions raise (WACC outside the stated bounds, cost of debt above cost of equity).

## 5. Projections (5 Years)
Year 1 is the 12 months following `latest_calendar_quarter`. Do not mix a partial fiscal year into Year 1.

### 5a. Revenue — KPI build (preferred)
For each segment with KPI data, project revenue with the "Revenue build" arithmetic for that segment's business model in `../kpi-taxonomy.md` (units × ASP, subscribers × ARPU net of churn, GMV × take rate, and so on). Sum the segments to total revenue for each year and show the build so a reader can challenge each driver.

**Expert calls (optional):** per `../data-access.md` Sections 1.8 and 8.4. Use insider views on unit demand, pricing and share to challenge the driver assumptions, never as calculation inputs.

### 5b. Revenue — top-down (fallback)
If segment KPIs are too sparse for 5a, say so in the report and project total revenue: Year 1 growth from management guidance if it exists, otherwise LTM YoY growth; then fade linearly toward terminal growth `g`, so that Year 5 growth is `g + (Year 1 growth − g) ÷ 5`. If `infra/projection_engine.py` is available it may supply the revenue and margin paths (`projection_quarters: 20`), but not the cash flow: compute UFCF in 5c from its lines.

### 5c. From revenue to unlevered free cash flow
Whichever revenue path is used, derive UFCF (Conventions §6) line by line, and show each line for every projected year:

| Line | How to project it |
|---|---|
| EBIT margin (after SBC) | LTM margin as the start; move it only for a stated reason (mix from the 5a build, guided margin, operating leverage shown in the history) |
| Tax | EBIT × `t`, with `t` from Conventions §7 |
| D&A | % of revenue, LTM ratio |
| Capex | % of revenue, LTM ratio, adjusted for guided capex |
| ΔNWC | LTM operating NWC ÷ LTM revenue × the year's change in revenue |
| **UFCF** | `EBIT × (1 − t) + D&A − capex − ΔNWC` |
| EBITDA | EBIT + D&A (needed for the exit multiple) |

Also show, as a reference line only, UFCF with SBC added back. Project SBC as a % of revenue from the 8-quarter trend and say if it is rising. Because SBC is charged to cash flow, value on the current diluted share count: do not also project future dilution.

In the historical table, show levered FCF (OCF − capex) beside historical UFCF so the reader sees the difference. Levered FCF is never discounted here.

## 6. Terminal Value
Compute both terminal values and both cross-checks as in Conventions §8.

- **Base case: perpetuity growth** at the default `g`, unless a different `g` is argued and stated.
- **Cross-check: exit multiple.** Use the lower of (a) the peer median LTM EV/EBITDA, read from a fresh `/comps` sidecar (`reports/{TICKER}_comps.json`) or, if none exists, built for the Conventions §9 peer set, and (b) the company's own median over the 8 quarter-ends in Step 3. A terminal multiple above today's needs an explicit argument.
- Show both terminal values, the implied exit multiple of the perpetuity method, the implied growth of the exit method, and the implied share price under each. If the two prices differ by more than about 20%, say which assumption drives the gap and which is more credible. Do not average them.

## 7. Enterprise Value to Share Price
1. Discount the five UFCFs and the terminal value with the mid-year factors in Conventions §8. This is EV as of the latest quarter-end.
2. Roll EV forward to the valuation date (Conventions §5, value date) and show the factor.
3. Bridge to equity value with the full Conventions §3 bridge in reverse, item by item, using the latest balance sheet.
4. Divide by diluted shares (Conventions §2). With option detail, the count depends on the implied price: iterate once.
5. Compare the implied price with the latest close.

Also report: the implied price under the exit-multiple terminal value; the implied price on unburdened UFCF (reference only); implied LTM EV/EBITDA and P/E against today's and the 8-quarter-end range; and terminal value as a share of EV.

**Low and high.** Low = WACC + 1 point and `g` − 0.5 point; high = WACC − 1 point and `g` + 0.5 point. Both are cells of the Step 8 grid. These are the values other skills read.

## 8. Sensitivities
- **WACC × terminal growth grid**, built per Conventions §8: WACC in rows from base − 2 points to base + 2 points in 0.5-point steps (9 rows), `g` in columns from base − 1 point to base + 1 point in 0.5-point steps (5 columns). The base case is the centre cell and equals the headline price; infeasible cells are blank. Render as a heatmap table: green tint above the current price, red below, the base cell outlined.
- **Equity risk premium:** WACC and implied price at ERP 4.5%, 5.5% and 6.5%.
- **Exit multiple:** implied price at the chosen multiple − 2x, at it, and + 2x.
- **Revenue growth × EBIT margin** (Year 1-5 average of each), if the build supports it.

## 9. Sanity Checks and Self-Challenge
Flag in the report:
- Implied price above 2x or below 0.5x the current price
- Terminal value above 80% of EV
- The perpetuity method's implied exit multiple above the peer and own-history range, or the exit method's implied growth above 4%
- A gap of more than 15% between the SBC-expensed base and the unburdened reference: SBC is then a first-order valuation issue and belongs in the bottom line
- If consensus is available (`../data-access.md` Section 3): where the revenue and EPS path differs from it, with the source named

Build the DCF from fundamentals and then compare with the price, never the reverse. State what has to go right for the high value and wrong for the low value. If the DCF only supports the current price with terminal growth or a WACC outside defensible ranges, say the stock is expensive on fundamentals.

## 10. Save Report and Sidecar
Write `reports/{TICKER}_dcf.html` from `../report-template.html` as described in `../design-system.md` (HTML Report Template), generated by a script from the pulled data.

Report outline:
1. Title "{Company} ({TICKER}) — DCF Valuation", meta line, bottom-line block. The call states the implied price against the current price and what the price requires; the three bullets are the implied price and upside or downside, the UFCF and growth path, and terminal value share of EV or the terminal cross-check gap.
2. **Summary table:** current price and date; implied price (base); low and high; implied price on the exit-multiple method; reference price on unburdened UFCF; WACC; terminal growth; terminal value % of EV.
3. **WACC build:** one row per input with value and source; defaults labelled.
4. **Historical cash flow (8 quarters):** revenue, EBIT, D&A, capex, SBC, ΔNWC, UFCF, levered FCF, margins.
5. **Revenue build:** the segment KPI build, or a statement that the top-down fallback was used and why.
6. **Projections (5 years):** every line of the Step 5c table, growth %, discount factor, PV. **Chart 1:** bars of the last 2 fiscal years of actual UFCF and the 5 projected years, with UFCF margin as a line on a labelled second axis.
7. **Terminal value, two methods:** inputs, terminal values, each method's implied input, PVs and implied prices side by side.
8. **Valuation bridge:** PV of UFCFs, PV of terminal value, EV at quarter-end, roll-forward, each bridge item, equity value, diluted shares and their basis, implied price. **Chart 2:** waterfall of the same bridge.
9. **Sensitivity grid** (heatmap table) and the other sensitivities.
10. **Assumptions and risks**, **sanity checks**, expert views if calls were available.
11. **Next steps:** always `/reverse-dcf` (what the current price already implies) and `/football-field` (this range beside the other methods); a third only if the findings call for it.

Write the summary sidecar `reports/{TICKER}_dcf.json` per Conventions §12. Its `methods` hold two entries, "DCF (perpetuity growth)" with the Step 7 low, base and high, and "DCF (exit multiple)". Add to `assumptions` the five-year arrays `revenue`, `ufcf` and `ebitda`, the exit multiple, and `ev_quarter_end`, so `/reverse-dcf` can reproduce this valuation.

Run the Final Checks in `../design-system.md` before saving. For this skill also assert in the script: PV of UFCFs + PV of terminal value equals EV; the bridge foots to the implied price; the centre cell of the grid equals the headline price; low and high are grid cells; UFCF recomputes from its lines in every year.

Tell the user where the report and sidecar were saved. Summarize: implied price against the current price, the main upside and downside drivers, the largest sensitivity, and whether the two terminal methods agree. Say plainly if the stock only looks cheap with SBC added back or with terminal assumptions above peer and GDP benchmarks.
