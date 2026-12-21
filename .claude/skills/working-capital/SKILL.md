---
name: working-capital
description: "Cash conversion cycle and working capital deep dive: receivables, inventory and payables trends, growth drag, and free cash flow at stable working capital. Use when asked about working capital, cash conversion or DSO/DIO/DPO. Don't use for earnings quality broadly (forensic), debt and liquidity (credit), or capital return policy (capital-allocation)."
argument-hint: TICKER
---

Perform a cash conversion cycle and working capital deep-dive for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` and `../report-template.html` (report format), `../metrics-definitions.md` (operating NWC, DSO / DIO / DPO, cash conversion cycle, working-capital intensity, pull windows, year-to-date cash flows, filing sections, sector applicability), `../valuation-conventions.md` (market cap, for FCF yield) and `../kpi-taxonomy.md` (business-model KPIs).** Those files define the metrics; this skill does not restate formulas.

**Scope.** This skill owns the cash conversion cycle, the working-capital components, and what working capital does to free cash flow. It takes no position on earnings quality: accrual ratios, cash-conversion quality, receivables-versus-revenue red flags, capitalization policies, reserves and composite scores are owned by `/forensic` (`../data-access.md` Section 7). Where a component trend here looks like an accounting question, describe the movement, say that `/forensic` is the place to test it, and name it in Next steps.

## 1. Setup
Run the standard company setup (`../data-access.md` Section 1.2), including the latest close.

## 2. Series Discovery and Working Capital Profile
Run `discover_company_series` without a period filter for the balance sheet working-capital lines (receivables, inventory and its raw materials / WIP / finished goods split, payables, deferred revenue and contract liabilities, contract assets and unbilled receivables, prepaid and accrued items), the cash-flow statement, and the business-specific series (backlog, billings, RPO, allowances, reserves). Start from `knowledge/{TICKER}/kpis.md` if it exists.

Classify the profile from what the company actually reports. The profile decides the framework:

| Series found | Profile | What the analysis centers on |
|---|---|---|
| Inventory, COGS, payables, receivables | Inventory-intensive (manufacturing, retail, consumer goods) | Full cycle: DIO + DSO − DPO. Inventory against sales; the raw / WIP / finished split where disclosed |
| Deferred revenue, contract liabilities, billings, RPO | Subscription / negative working capital | Deferred revenue days, billings against revenue, whether the cash-first dynamic is strengthening or fading. Working capital is a source of cash here |
| Receivables and payables, little or no inventory | Asset-light services | DSO, billed versus unbilled, DPO |
| Contract assets, unbilled receivables, progress billings | Long-cycle contracts (construction, defense, engineering) | Over- versus under-billing, contract assets against revenue, milestone collection timing |
| Loans, deposits, allowances, provisions | Banks and lenders | **The cash conversion cycle does not apply.** See the gate below |
| Policy and loss reserves, unearned premiums | Insurers | **The cash conversion cycle does not apply.** See the gate below |

**Sector gate** (`../metrics-definitions.md` Section 8). For banks, lenders and insurers, operating NWC and the cycle are not meaningful. Tell the user so, and stop: the questions that take their place (reserve coverage, provisions against charge-offs, reserve development) are credit and reserving questions, covered by `/credit`'s financials note and `/forensic`. For a company with a captive finance arm, analyze the industrial business excluding finance receivables and say so.

Other cases:
- **Hybrid**: build the framework from the components that are material, and say which segment drives the consolidated picture.
- **Seasonal**: all comparisons are against the same quarter a year earlier; state the seasonal pattern once so a normal seasonal build is not read as deterioration.
- **Pre-revenue**: report cash consumed by the operating cycle and runway.

## 3. Data Pull
**Display window: 8 quarters. Pull window: 15 quarters**, which supports YoY comparison of every quarterly figure and LTM figures with YoY change at each displayed quarter-end (`../metrics-definitions.md` Section 1). Process with a script.

- **Balance sheet**: every component of operating NWC that exists for this company, plus the inventory split, contract assets and deferred revenue (current and non-current)
- **Income statement**: revenue, cost of revenue
- **Cash flow statement**: operating cash flow, the change in each working-capital line where reported, capex
- **Business-specific**: backlog, billings, RPO, as identified in Step 2
- **For FCF yield**: the share count for market cap (`../valuation-conventions.md` Section 2)

**Run the year-to-date check on every cash-flow item before any calculation** and convert if needed (`../metrics-definitions.md` Section 2). Note the conversion in the report.

## 4. Read the Filings
Read (`../metrics-definitions.md` Section 7): the liquidity and capital resources section of the latest 10-K and 10-Q for management's explanation of working-capital movements, supplier finance or factoring programs, and payment terms; the revenue recognition note for deferred revenue and contract assets; the inventory note for the split and reserves. Read the latest earnings call for commentary on inventory, collections and channel. Use the remaining search budget only for a specific gap.

Check specifically for **supplier finance and receivables factoring programs**: they move DPO and DSO without any operating change, and the report must say so when one exists.

**Expert calls (optional)**: per `../data-access.md` Sections 1.8 and 8.4, for what the balance sheet shows only with a lag: channel inventory, sell-in versus sell-through, payment terms offered to close deals, supplier terms. Label as opinion and cite.

## 5. Analysis
Every measure follows `../metrics-definitions.md` Section 4.

**a. The cycle.** DSO, DIO, DPO and the cash conversion cycle for each of the 8 quarters, each with its change against the same quarter a year earlier. For a subscription profile replace DIO with deferred revenue days (`ending deferred revenue ÷ quarter revenue × 91`, "(calc.)") and show billings against revenue; for a services profile show billed and unbilled DSO separately. Flag any component that moved more than 5 days year over year (default threshold) and give the stated or likely operating cause.

**b. Components.** For the two or three components that matter for this profile: level, days or share of revenue, 8-quarter trend, year-over-year change, and whether the rate of change is itself accelerating. Tie each to management's explanation from Step 4. For inventory, show the raw / WIP / finished split where disclosed. Compare against the company's own history; add peers only by reusing a fresh `/industry` or `/comps` output.

**c. Growth drag.** Operating NWC and working-capital intensity at each displayed quarter-end. State the cash effect: over the latest four quarters, working capital absorbed or released how much cash, and what share of LTM levered FCF that is. Show capex intensity beside it: total reinvestment is capex plus the change in operating NWC, each as a share of LTM revenue.

**d. FCF at stable working capital.** `LTM levered FCF − (−Δ operating NWC over the same four quarters)`, that is, FCF with the working-capital movement removed, "(calc.)". Show reported FCF yield and FCF yield at stable working capital on the current diluted market cap. A stock that looks cheap on FCF because it is running down working capital, or expensive because it is temporarily building it, should be called out. This is the report's main contribution to valuation.

**e. Sensitivities and what to watch.** Quantify plausible moves: the cash effect of DSO, DIO or DPO moving 5 days from here (`5 ÷ 91 × the latest quarter's revenue or COGS`). Then name the specific balance-sheet lines to check in the next 10-Q, with the level that would mark a change in trend.

## 6. Save Report
Save to `reports/{TICKER}_working_capital.html`, written from `../report-template.html` per `../design-system.md`. Generate it with a script.

**Charts** (inline SVG; each plots only values shown in a table):
1. **Cycle components**: 8 quarters of DSO, DIO and DPO as three lines (or the profile's equivalents), with the cash conversion cycle labelled at each quarter in the chart-data row beneath.
2. **Working capital and FCF**: 8 quarter-ends of LTM levered FCF as bars, with LTM FCF at stable working capital as a line. The gap between them is the working-capital contribution.

**Sections, in order:**
1. Title, meta line, **bottom-line block**: is working capital a source or a use of cash right now, is the trend improving or deteriorating, and what does that do to FCF; three cited numbers (typically the cycle and its year-over-year change, the cash absorbed or released, FCF yield reported versus at stable working capital); what would change the view. This is the only summary.
2. **Profile**: two or three sentences on the profile, the component that carries the risk, and any YTD conversion, factoring or supplier finance program.
3. **Cash Conversion Cycle**: the 8-quarter table with year-over-year sub-rows, and chart 1.
4. **Components**: one short sub-section per component from 5b.
5. **Growth Drag and FCF at Stable Working Capital**: the table from 5c and 5d, and chart 2.
6. **Sensitivities and What to Watch**: 5e, with expert views if available.
7. **Next steps** (`../data-access.md` Section 7): `/forensic` whenever a component trend raises an accounting question (receivables outrunning revenue, contract assets building, inventory outrunning sales), `/supply-chain` for channel or supplier questions, `/dcf` if the stable-working-capital FCF changes the valuation. Then the footer.

Commentary blocks only where a table or chart supports the call. Citations, firm attribution and the reuse rule follow `../data-access.md` Sections 4, 4.5 and 7.

Also write `reports/{TICKER}_working_capital.json` with the 8 quarters of DSO, DIO, DPO, cycle, operating NWC, intensity, LTM FCF reported and at stable working capital, and `latest_calendar_quarter`. `/forensic` reads this file.

**Run the Final Checks in `../design-system.md` before saving.** In addition: the cycle equals its components in every quarter; LTM figures equal the sum of the quarters after any YTD conversion; no statement in the report characterizes earnings quality.

Tell the user where the report was saved, and give the headline: the direction of the cycle, the cash it absorbed or released, and what FCF looks like with that removed.
