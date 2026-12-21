---
name: credit
description: "Credit and capital structure analysis: debt stack, maturity wall, leverage, coverage and refinancing risk. Use when asked about a company's debt, liquidity, covenants headroom or ability to refinance. Don't use for a buyout returns model (lbo), buyback and dividend policy (capital-allocation), or accounting quality (forensic)."
argument-hint: TICKER
---

Perform a credit and capital-structure analysis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` and `../report-template.html` (report format), `../metrics-definitions.md` (EBITDA, net debt, leverage, interest coverage, levered FCF, Altman Z, pull windows, year-to-date cash flows, filing sections, sector applicability) and `../valuation-conventions.md` (market cap, the EV bridge, tax rate, share count for convertibles).** Those files define the metrics; this skill does not restate formulas.

The questions this report answers: what does the company owe, at what cost, and when is it due? Can it pay from cash it generates, or does it depend on open markets? How much EBITDA can it lose before leverage, coverage or covenants become a problem? `/capital-allocation` covers buybacks, dividends and reinvestment; this skill covers the debt side and what it means for the equity.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2), including the latest close.

**Sector gate** (`../metrics-definitions.md` Section 8):
- **Banks, insurers, brokers and specialty finance**: debt is the raw material of the business, so the debt stack, maturity wall, leverage and coverage are not meaningful. **Stop**, and tell the user that this skill does not apply, naming what a credit view of such a company rests on instead (regulatory capital ratios, funding mix and deposit stability, reserve coverage, liquidity ratios).
- **Industrial with a captive finance arm**: run the analysis on the industrial business. Exclude finance-arm debt and finance receivables where the company discloses the split, show the finance arm's debt and receivables as a separate memo table, and state the split at the top of the report. If the split is not disclosed, say so and treat consolidated leverage as overstated.
- **REITs**: use debt ÷ EBITDAre and fixed-charge coverage as reported, and say so.

## 2. Data Pull
**Display window: 8 quarter-ends. Pull window: 11 quarters**, which gives LTM figures at every displayed quarter-end (`../metrics-definitions.md` Section 1). Process with a script.

- **Debt**: short-term debt and current portion, long-term debt, finance leases, convertible debt, commercial paper
- **Leases**: operating lease liabilities and operating lease cost (for the lease-adjusted view)
- **Liquidity**: cash and equivalents, short- and long-term marketable securities, restricted cash
- **Earnings and interest**: operating income, D&A, company-reported adjusted EBITDA if any, interest expense, interest income, pre-tax income, income tax
- **Cash flow**: operating cash flow, capex, dividends paid, repurchases, debt issued and repaid, cash interest and cash taxes paid
- **Other claims**: pension deficit, preferred stock, non-controlling interests
- **Balance sheet, for Altman**: total assets, total liabilities, current assets and liabilities, retained earnings, book equity

Run the year-to-date check on every cash-flow item before any calculation (`../metrics-definitions.md` Section 2). EBITDA, net debt, leverage, coverage and levered FCF follow `../metrics-definitions.md` Section 4. Use calculated EBITDA as the base for every ratio; show company-adjusted EBITDA and the leverage it implies as a separate, labelled row.

**Rates**: a 10-year government yield and the current short-term reference rate, with source and date (`../data-access.md` Section 2). If neither is available, use the stated default and label it.

## 3. Debt Stack: Read the Footnote
Read the debt footnote and the liquidity and capital resources section of the latest 10-K, then the same sections of the latest 10-Q for changes since (`../metrics-definitions.md` Section 7). Read the market-risk section (Item 7A) for the company's own rate sensitivity. Do not assemble the stack from keyword searches. If section boundaries are unusable, fall back to the search budget and say so.

Build one row per instrument: name, face amount outstanding, coupon or spread, fixed or floating, maturity date, secured or unsecured, seniority, issuer entity if disclosed, and call or conversion terms where material. For the revolver: commitment, drawn amount, letters of credit, undrawn availability and its own maturity. Record financial covenants as written, with any scheduled step-downs, and any disclosed ratings.

**Reconcile** the sum of the instruments to reported total debt. Show the difference and its explanation (discounts, issuance costs, hedge adjustments, leases). If more than 5% of total debt is unexplained, say so in the report.

**Expert calls (optional)**: per `../data-access.md` Sections 1.8 and 8.4, for views on customer payment behavior, supplier terms tightening or asset sale plans. Label as opinion and cite.

## 4. Maturity Wall Against Liquidity
- **Principal due by year**: the remainder of the current fiscal year, each of the next five, and thereafter. The schedule must sum to the debt stack.
- **Liquidity** at the latest quarter-end = cash + marketable securities + undrawn revolver availability, excluding restricted cash. A revolver that matures before the notes do is not durable liquidity: say when it expires.
- **Refinancing gap** for each year = cumulative maturities − (liquidity + cumulative LTM levered FCF after dividends at the current rate). A positive gap is debt that must be refinanced in the market.
- **Runway**: the first year the gap turns positive, and the share of total debt maturing within 12, 24 and 36 months. If LTM FCF is negative, show months of liquidity at the LTM burn rate.

## 5. Leverage and Coverage
At each of the 8 quarter-ends, per `../metrics-definitions.md` Section 4: total debt, net debt, LTM EBITDA, gross and net leverage, interest coverage and its two labelled secondary versions, LTM levered FCF ÷ total debt, and average cost of debt (`../valuation-conventions.md` Section 7).

Also show, as labelled variants:
- **Lease-adjusted leverage** = `(total debt + operating lease liabilities) ÷ (LTM EBITDA + LTM operating lease cost)`
- **Leverage on company-adjusted EBITDA**. Flag when it differs from calculated leverage by more than 0.5x.
- **Leverage including other claims** (pension deficit, preferred) where material.
- **Equity cushion**: total debt ÷ EV (`../valuation-conventions.md` Section 3).

Say what moved leverage: EBITDA, the debt balance, or both. Leverage that fell only because EBITDA peaked is not deleveraging.

## 6. Covenant Headroom
Only if financial covenants are disclosed. For each: the test as written with its citation; the current level on the closest available approximation, stating that covenant EBITDA is defined in the credit agreement and carries add-backs that cannot be fully replicated; and headroom as the EBITDA decline that would trip the test at the current debt balance (for a maximum-leverage test, `1 − current leverage ÷ covenant maximum`).

If no maintenance covenants are disclosed, say so in one line and skip the table. Never invent a threshold.

## 7. Rate and Refinancing Sensitivity
- **Floating-rate exposure**: floating debt as a share of the total, net of disclosed swaps. Annual interest change at ±100bps and ±200bps, in dollars and as a share of LTM pre-tax income and LTM levered FCF. Show the company's own disclosed sensitivity beside it.
- **Refinancing at current rates**: for each instrument maturing within 36 months, new coupon = the government yield of matching tenor (the 10-year as a labelled proxy) + a credit spread. Take the spread from the company's own most recent issuance or a sourced index level for its rating; if neither is available, show three spreads (150 / 300 / 500bps, labelled assumptions) rather than one guess. Incremental annual interest = face × (new coupon − existing coupon); show the total and pro forma coverage.

**Ratings**: report a rating and outlook, and any published upgrade or downgrade thresholds, only when they come from a filing, a company release or the agency itself, with source and date. Otherwise write "ratings not sourced". Never infer a rating from ratios.

## 8. Downside Case
Stress LTM EBITDA by −20% and −30% with debt held constant and FCF reduced by the EBITDA decline net of tax at the rate from `../valuation-conventions.md` Section 7. Add a third case at the largest peak-to-trough LTM EBITDA decline in the data pulled (extend the pull with annual periods to capture a prior downturn where one exists); if the business has fallen 40% before, −30% is not conservative. For each case: gross and net leverage, interest coverage, covenant status where covenants exist, FCF after interest, and the change in the first refinancing-gap year.

## 9. Distress Classification
Classify on the worst of the tests below. These thresholds are **defaults of this skill**, stated in the report, and apply to non-financial companies:

| Class | Net leverage | Interest coverage | First refinancing gap | Covenant headroom (if any) |
|---|---|---|---|---|
| Negligible | Net cash, or below 1.0x | Above 10x | None within 5 years | n/a |
| Low | 1.0x to 2.5x | 6x to 10x | Beyond 36 months | Above 40% |
| Moderate | 2.5x to 4.0x | 3x to 6x | 24 to 36 months | 25% to 40% |
| Elevated | 4.0x to 6.0x | 1.5x to 3x | 12 to 24 months | 10% to 25% |
| High | Above 6.0x, or LTM EBITDA ≤ 0 | Below 1.5x | Within 12 months, or under 12 months of liquidity at the current burn | Below 10% |

Show which test set the class, and how the class changes in each downside case. Then compute the **Altman Z-Score**, choosing the variant by company type as in `../metrics-definitions.md` Section 6, with every input shown. Report it beside the classification as a cross-check; where the two disagree, say why.

Name the **trigger and its date**: the specific maturity, covenant step-down or rating threshold that would turn the classification into an event.

## 10. Equity Implications
- **Capital return capacity**: debt the company could add, or must retire, to reach its stated leverage target (or the top of its current class), and whether buybacks and dividends are covered by FCF or by borrowing. Take the return history from a fresh `/capital-allocation` output (`../data-access.md` Section 7); otherwise use the LTM figures pulled here.
- **Earnings drag**: EPS effect of the refinancing step-up = incremental interest × (1 − t) ÷ diluted shares.
- **Dilution**: convertibles (conversion price against the current price, shares issuable, treated per `../valuation-conventions.md` Section 2), and whether closing a refinancing gap would need equity.

## 11. Save Report
Save to `reports/{TICKER}_credit.html`, written from `../report-template.html` per `../design-system.md`. Generate it with a script.

**Charts** (inline SVG; each plots only values shown in a table):
1. **Maturity wall**: principal maturing by year as bars, with a horizontal line at current liquidity.
2. **Leverage trend**: net debt at the 8 quarter-ends as bars with net leverage as a line on a labelled second axis, and the covenant maximum as a reference line where one is disclosed.

**Sections, in order:**
1. Title, meta line, **bottom-line block**: is the balance sheet a problem for the equity, and by when; the distress class and its trigger date; three cited numbers (typically net leverage, coverage, the first refinancing-gap year); what would change the view. This is the only summary.
2. **Snapshot**: total and net debt, gross and net leverage, coverage, liquidity, share of debt maturing within 24 months, floating-rate share, distress class and the test that set it. State the basis (consolidated, or industrial ex-finance).
3. **Debt Stack**: the instrument table with document citations and the reconciliation row.
4. **Maturity Wall Against Liquidity**: the year-by-year table and chart 1.
5. **Leverage and Coverage**: the 8-quarter-end table with the labelled variants, and chart 2.
6. **Covenant Headroom**: the table, or the one-line statement.
7. **Rate and Refinancing Sensitivity**, including ratings.
8. **Downside Case**: the stress table, with the class in each case.
9. **Distress Classification**: the threshold table with the company's reading on each test, and the Altman inputs and score.
10. **Equity Implications**, with expert views if available.
11. **Data Gaps and Assumptions**: instruments not reconciled, covenant definitions approximated, spreads and rates assumed.
12. **Next steps** (`../data-access.md` Section 7): for example `/capital-allocation` if returns are debt-funded, `/forensic` if leverage only works on adjusted EBITDA, `/lbo` if the balance sheet is under-levered. Then the footer.

Commentary blocks only where a table or chart supports the call. Citations, firm attribution and the reuse rule follow `../data-access.md` Sections 4, 4.5 and 7.

Also write `reports/{TICKER}_credit.json` with total and net debt, LTM EBITDA, gross and net leverage, coverage, liquidity, the maturity schedule, the first refinancing-gap year, the distress class and `latest_calendar_quarter`.

**Run the Final Checks in `../design-system.md` before saving.** In addition: the instruments reconcile to reported total debt with the stated difference; the maturity schedule sums to the same total; every threshold shown is labelled a default.

Tell the user where the report was saved. Summarize: leverage and its direction, the year the company first needs the market, how much EBITDA it can lose before something breaks, and what that means for the equity. If the balance sheet is fine, say so and spend the words on what would change that. If buybacks are debt-funded into a maturity wall, or leverage is comfortable only on adjusted EBITDA, say so plainly.
