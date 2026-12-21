---
name: capital-allocation
description: "Deep dive into how a company deploys capital: capex, M&A, buybacks, dividends, debt paydown and shareholder yield. Use when asked how management allocates capital or how effective buybacks and dividends have been. Don't use for debt structure and refinancing risk (credit), working capital efficiency (working-capital), or activist vulnerability (activism)."
argument-hint: TICKER
---

Perform a deep dive into capital allocation for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` and `../report-template.html` (report format), `../metrics-definitions.md` (every ratio, pull windows, year-to-date cash flows, buyback measures, filing sections), `../valuation-conventions.md` (share count, market cap, split handling, sector gate) and `../kpi-taxonomy.md` (growth KPIs).** Those files define the metrics; this skill says which to compute and how to judge them, and does not restate formulas.

The question this report answers: where does the cash go, is the company paying sensible prices for its own stock, and is it funding returns at the expense of the business?

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

**Sector gate** (`../metrics-definitions.md` Section 8):
- **Banks, insurers and other balance-sheet financials**: FCF, net debt and leverage are not meaningful. Run the buyback, dividend and share-count analysis only; replace FCF payout with payout as a share of net income and note regulatory capital (CET1 or the equivalent, where reported) as the constraint on returns. Skip Steps 6 and 7's leverage summary and say so in the report.
- **REITs**: use FFO/AFFO payout in place of FCF payout.
- **Captive finance arm**: state leverage on an industrial ex-finance basis.

## 2. Data Pull
**Display window: 8 quarters. Pull window: 15 quarters**, which gives LTM figures with YoY change at every displayed quarter-end (`../metrics-definitions.md` Section 1). Process the pull with a script (`../data-access.md` Section 8.1).

Pull:
- **Shares**: period-end basic shares outstanding; diluted weighted-average shares; shares repurchased (units), where reported
- **Returns**: share repurchase dollars; dividends paid; dividends per share; special dividends
- **Cash flow**: operating cash flow, capex, D&A, stock-based compensation, acquisitions (cash paid), debt issued and repaid
- **Income statement**: revenue, operating income, net income, diluted EPS, interest expense, R&D, tax expense and pre-tax income
- **Balance sheet**: cash and equivalents, short- and long-term marketable securities, total debt (including finance leases), total equity, non-controlling interests, goodwill
- **Growth KPIs**: the 2-4 drivers from `../kpi-taxonomy.md` that would show the business being harvested rather than grown (customer or subscriber adds, units, same-store sales, backlog). Discover without a period filter first.

**Before any calculation**, run the year-to-date check on every cash-flow item and convert if needed (`../metrics-definitions.md` Section 2). Then run the split check on share counts and per-share figures (`../valuation-conventions.md` Section 5) and restate to one basis if a split falls in the window.

## 3. Prices
One `get_stock_prices` range from the first day of the oldest displayed quarter to today (`../data-access.md` Section 1.7). From it, with a script, derive for each **fiscal** quarter (use the company's fiscal quarter-end dates): the quarter-end close, the average close, and the high and low close; plus the latest close and the highest close in the window.

Prices are adjusted. For every "price paid" comparison use the price disclosed in the filing; the adjusted series is a labelled proxy only, in windows with no split (`../valuation-conventions.md` Section 5).

If no price source is available, say that yields and the buyback price analysis cannot be computed and proceed with the rest. Do not describe buyback timing qualitatively as a substitute.

## 4. Read the Filings
Read, do not keyword-search (`../metrics-definitions.md` Section 7):
- **Issuer purchases table** in each 10-Q and 10-K covering the display window: shares purchased, average price paid, remaining authorization. This is the authoritative repurchase price.
- **Liquidity and capital resources** section of the latest 10-K, and the **latest earnings call transcript** in full: stated capital allocation priorities, leverage or payout targets, dividend policy, M&A intent, and any change in them.
- **Business combinations and goodwill notes** of the latest 10-K: acquisitions, prices paid, and any impairment.

Use the remaining search budget only for a specific gap. Quote sparingly, with the tool's citation.

**Expert calls (optional)**: per `../data-access.md` Sections 1.8 and 8.4. Triage for views on how past acquisitions were integrated and whether the business is being starved of investment to fund returns. Label as opinion and cite.

## 5. Capital Return Metrics
All per `../metrics-definitions.md` Section 4, on an LTM basis at each displayed quarter-end. Do not annualize a single quarter.
- Buybacks, dividends and total return (LTM dollars); shareholder yield, buyback yield and dividend yield on that quarter-end's diluted market cap; the net-of-SBC shareholder yield
- Levered FCF, FCF margin, FCF conversion; payout ratio = (LTM buybacks + LTM dividends) ÷ LTM levered FCF
- Capex and R&D as a share of revenue
- Net share change from period-end basic shares, QoQ and YoY
- Where the cash went over the window: buybacks, dividends, acquisitions, net debt repayment, change in cash and securities. The uses must sum to LTM FCF plus net borrowing, or the difference is shown as "other".

A payout ratio above 100% means returns are being funded from the balance sheet: say from which (cash drawdown or new debt), using the reconciliation above.

## 6. Buyback Price Discipline
Build one row per displayed fiscal quarter. Measures and wording follow `../metrics-definitions.md` (Buybacks).

1. **Average price paid**: from the issuer purchases table. If absent, repurchase dollars ÷ shares repurchased, "(calc.)". If neither exists, use the fiscal-quarter average close as a proxy and label it "proxy: assumes purchases spread evenly through the quarter". Never back shares repurchased out of the change in diluted share count.
2. **Execution in the quarter**: price paid versus the quarter's average close and its high-low range.
3. **Pro-cyclicality**: dollar-weighted average price paid versus the simple average of the 8 quarterly average closes; buyback dollars in the 4 highest-priced quarters versus the 4 lowest; share of dollars spent within 10% of the window's highest close.
4. **Mark-to-market gain/(loss)** per quarter and in total. Present it as hindsight, which is what it is.
5. **Buyback IRR** over the window, compared with the cost of equity (`../valuation-conventions.md` Section 7).
6. **Price paid versus value.** This is the verdict. If a fresh `/dcf` or `/reverse-dcf` exists (`../data-access.md` Section 7), compare the dollar-weighted price paid with its per-share value or with the growth the price paid implied. If none exists, compare the earnings yield at purchase (LTM diluted EPS ÷ price paid) with the cost of equity, and name `/reverse-dcf` in Next steps.
7. **Net of dilution**: gross repurchase dollars versus the net change in period-end basic shares, and LTM SBC dollars alongside. Effective price per share of net reduction = total repurchase dollars ÷ net shares retired; NM if the share count rose.

State the confounders rather than over-reading the result: programs sized to offset SBC, accelerated share repurchases priced over a later period, blackout windows, and a steadily rising stock, which makes any regular program look pro-cyclical.

## 7. Reinvestment and Returns on Capital
Compute before asserting anything about reinvestment quality:
- **ROIC and incremental ROIC** (`../metrics-definitions.md` Section 4) at the latest quarter-end and a year earlier. State the window used for incremental ROIC.
- **Reinvestment intensity**: R&D and capex as a share of revenue over 8 quarters, against the growth KPIs from Step 2.
- **Acquisitions**: cumulative cash paid for acquisitions over the pull window against goodwill impairments recorded in the same period and the change in ROIC. If the company made no material acquisitions, say so in one line and drop the section.
- **Peers**: compare R&D and capex intensity with peers only by reusing a fresh `/comps` or `/industry` output; otherwise state that no peer comparison was run.

Verdict, in one paragraph: is the company reinvesting at returns above its cost of capital and returning what is left at sensible prices, or under-investing to fund returns at demanding valuations? Tie each half to a number computed above. Falling R&D or capex intensity with weakening growth KPIs and record returns is harvesting; say so.

**Leverage, summary only.** Show net debt, leverage and interest coverage at the 8 quarter-ends (`../metrics-definitions.md` Section 4) to show whether returns are funded from cash flow or the balance sheet. The debt stack, maturities and refinancing risk belong to `/credit`: link a fresh report, or name `/credit` in Next steps if leverage is rising or payout exceeds 100%.

## 8. Save Report
Save to `reports/{TICKER}_capital_allocation.html`, written from `../report-template.html` per `../design-system.md`. Generate it with a script.

**Charts** (inline SVG; each plots only values shown in a table):
1. **Buyback dollars versus price**: 8 quarterly bars of repurchase dollars with the fiscal-quarter average close as a line on a labelled second axis, and average price paid as point markers. Goes in Buyback Price Discipline.
2. **Cumulative capital returned**: stacked bars by quarter, cumulative from the start of the window, split into buybacks and dividends. Goes in Capital Returned.

**Sections, in order:**
1. Title, meta line, **bottom-line block**: is capital allocation adding or subtracting value, with three cited numbers (typically payout ratio, price paid versus the valuation anchor, ROIC) and what would change the view. This is the only summary in the report.
2. **Snapshot**: diluted market cap, LTM FCF, FCF yield, shareholder yield (gross and net of SBC), payout ratio, leverage, remaining authorization.
3. **Capital Returned**: 8-quarter table of repurchase dollars, dividends, period-end basic shares and net change, LTM yields and payout ratio. Chart 2.
4. **Where the Cash Went**: the sources-and-uses reconciliation over the window.
5. **Buyback Price Discipline**: the quarter-by-quarter table from Step 6 (price paid and its basis, quarter average close, price paid versus average, mark-to-market gain/(loss)), then the window measures, the buyback IRR against cost of equity, price paid versus value, and net of dilution. Chart 1. Footnote that market prices are adjusted and state the split basis.
6. **Reinvestment and Returns on Capital**: 8-quarter table of R&D, capex, their share of revenue and the growth KPIs; ROIC and incremental ROIC; the acquisition test; the verdict paragraph.
7. **Stated Framework**: management's priorities and targets from the filings, and where actions have matched or departed from them. Expert views, if available, labelled as opinion.
8. **Leverage Summary**: the 8-quarter table and one line pointing to `/credit`.
9. **Next steps** (`../data-access.md` Section 7), then the footer.

Commentary blocks only where a table or chart supports the call. Citations, firm attribution and the reuse rule follow `../data-access.md` Sections 4, 4.5 and 7.

Also write `reports/{TICKER}_capital_allocation.json` with the price date, share count and basis, LTM returns, payout ratio, dollar-weighted price paid, buyback IRR, ROIC and `latest_calendar_quarter`, so other skills can reuse the figures.

**Run the Final Checks in `../design-system.md` before saving.** In addition: quarterly mark-to-market figures sum to the window total; the cash uses reconcile; every price paid is from a cited filing or labelled as calculated or proxy; prices and share counts are on one split basis.

Tell the user where the report was saved. State the capital allocation story in two or three sentences: how much was returned and at what yield, what was paid for the stock against the valuation anchor, whether the company leaned in at high or low prices, and whether returns on reinvested capital justify the mix.
