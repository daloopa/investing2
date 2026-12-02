# Metrics Definitions and Data-Pull Contract

The single definition of every operating, cash-flow and credit metric, and the rules for how much data to pull and how to read filings. A skill cites this file and states only its deviations. If a skill's text and this file disagree, this file wins.

Valuation inputs (share count, EV bridge, multiples, WACC, deal defaults) are defined in `valuation-conventions.md`. Tool usage and citations are in `data-access.md`. Earnings dates, reaction windows and guidance pairing are in `earnings-methods.md`.

## 1. Pull Windows

The **display window** is what the report shows. The **pull window** is what must be fetched to compute it. State both in the skill.

- YoY growth for N displayed quarters needs **N + 4** quarters.
- An LTM figure (or LTM-based ratio or multiple) at each of N quarter-ends needs **N + 3** quarters.
- Both together (LTM figures with YoY change) need **N + 7**.
- Never fill a gap by annualizing a quarter or by printing a placeholder: pull more history.

| Use | Display | Pull |
|---|---|---|
| Quarterly trend with YoY (tearsheet, earnings, deep dives) | 8 quarters | 12 |
| LTM ratios or multiples at 8 quarter-ends | 8 | 11 |
| LTM ratios with YoY, 8 quarter-ends | 8 | 15 |
| Own-history multiple range, 3 years | 12 quarter-ends | 15 |
| Annual-comparison scores (Section 6) | 2 fiscal years | 3 fiscal years of annual data, or 12 quarters |
| Acceleration (change in YoY growth), 8 quarters | 8 | 13 |

## 2. Year-to-Date Cash Flows

Some companies report cash flow statement items cumulatively within the fiscal year (Q2 is six months, Q3 nine months). **Check this on the first cash-flow pull for every company, before any other calculation.**

- **Detect.** Order the quarters by fiscal period. If, in every fiscal year pulled, a flow item (operating cash flow, capex, D&A, SBC, repurchases, dividends) grows in absolute value from FQ1 through FQ4, and FQ4 is close to the annual figure, the series is year-to-date.
- **Convert.** `Q1 = YTD1`; `Qn = YTDn − YTD(n−1)` for n = 2, 3, 4. Label converted rows "(calc. from YTD)".
- **Assert in the script.** The four converted quarters must sum to the fiscal-year value. A quarterly series must not be differenced twice.
- Everything built on cash flow items inherits the error if this is skipped: EBITDA from D&A, FCF, LTM sums, buyback and dividend tables, accrual ratios.

## 3. Periods

- Tool inputs are calendar quarters. Single-company reports label periods with the company's fiscal labels; cross-company reports use calendar labels. Never mix the two in one table.
- The fiscal year-end is not returned by the company lookup: infer it from the `fiscal_period` and `calendar_period` pair on any datapoint.
- Balance sheet dates and price dates follow the fiscal quarter-end, not the calendar month-end, when they differ.
- Guidance is filed under the quarter in which it was given. Pairing rules are in `earnings-methods.md`.

## 4. Core Definitions

All flow metrics in ratios are **LTM** (sum of the last four quarters). Balance sheet items are period-end unless "average" is stated; an average is the mean of the opening and closing balance of the LTM window. Computed values are labelled "(calc.)".

| Metric | Definition |
|---|---|
| EBITDA | `operating income + D&A`. SBC is not added back. Use Daloopa's `Derived \| EBITDA` series where it exists and equals this. Company-reported "Adjusted EBITDA" is shown on its own row, named as such, and is never mixed with calculated EBITDA in one series, ratio or comparison. |
| Levered FCF | `operating cash flow − capex`. Say "SBC-burdened" when SBC is also deducted. Unlevered FCF is in `valuation-conventions.md`. |
| Net debt | `total debt (short-term + long-term + finance leases) − cash and equivalents − short-term and long-term marketable securities`. Identical items to the EV bridge. Operating leases excluded unless the skill states a lease-adjusted version. |
| Leverage | `net debt ÷ LTM EBITDA`. Gross leverage uses total debt. Not meaningful when LTM EBITDA ≤ 0: say so. |
| Interest coverage | Primary: `LTM EBITDA ÷ LTM interest expense`. Secondary, labelled: `LTM EBIT ÷ LTM interest expense` and `(LTM EBITDA − LTM capex) ÷ LTM interest expense`. |
| Tax rate | As in `valuation-conventions.md` Section 7. |
| NOPAT | `LTM EBIT × (1 − t)` |
| Invested capital | `total debt + total equity + non-controlling interests − cash − marketable securities` |
| ROIC | `NOPAT ÷ average invested capital` |
| Incremental ROIC | `(NOPAT now − NOPAT 3 years ago) ÷ (invested capital now − invested capital 3 years ago)`; state the window if shorter. NM when the denominator is ≤ 0. |
| Operating NWC | `accounts receivable + inventory + other operating current assets − accounts payable − accrued liabilities − deferred revenue`. Excludes cash, securities, debt and tax balances. |
| DSO / DIO / DPO | `ending AR ÷ quarter revenue × 91`; `ending inventory ÷ quarter COGS × 91`; `ending AP ÷ quarter COGS × 91` |
| Cash conversion cycle | `DSO + DIO − DPO`. Compare each quarter with the same quarter a year earlier, not sequentially. |
| Working-capital intensity | `Δ operating NWC ÷ Δ LTM revenue` over the same four-quarter span. NM when LTM revenue declines: show the sign of each term instead. |
| Cash conversion | `LTM CFO ÷ (LTM net income + LTM D&A + LTM SBC)`. Around 1.0x is normal. `CFO ÷ net income` alone is above 1.0x for nearly every company and is not a quality signal. |
| FCF conversion | `LTM levered FCF ÷ LTM net income` |
| Shareholder yield | `(LTM dividends + LTM gross repurchases) ÷ diluted market cap`. Net version, labelled: subtract LTM SBC. |

### Accrual ratios

Both on an LTM basis, with thresholds that apply to that basis only.

- **Balance-sheet (Sloan):** `(LTM net income − LTM CFO) ÷ average total assets`.
- **Cash-flow (net operating assets):** `(LTM net income − LTM CFO − LTM investing cash flow excluding purchases, sales and maturities of investments) ÷ average NOA`, where `NOA = (total assets − cash − marketable securities) − (total liabilities − total debt)`.
- Default thresholds: above +10% is a flag, +5% to +10% is a watch item, and a rise of more than 5 points over four quarters is a flag at any level. A negative ratio is the normal state for a company with D&A and SBC and is not evidence of quality.

### Buybacks

- **Average price paid** comes from the filing's repurchase table first, then repurchase dollars ÷ shares repurchased. Prices and share counts must be on one split basis (`valuation-conventions.md` Section 5), and price windows follow fiscal-quarter dates.
- **Mark-to-market gain/(loss)** = `shares repurchased × (current price − average price paid)`. This is hindsight, not a verdict: do not call it value created or destroyed.
- **Buyback IRR**: outflows are repurchase dollars at each quarter; the terminal inflow is `shares repurchased × current price + cumulative dividends avoided on those shares`. Judge it against the cost of equity, and judge price discipline against a valuation anchor (a fresh `/dcf` or `/reverse-dcf`), not against the later share price alone.
- Net share change uses period-end basic shares, not the diluted weighted average.

## 5. Unit Economics

- **CAC** = sales and marketing expense ÷ **gross** customer additions, and **LTV** = contribution margin per customer ÷ churn rate. Compute them only when gross adds and churn (or retention) are disclosed.
- Without those disclosures, show `S&M per net add (not CAC)` and stop: no LTV, LTV/CAC or payback.
- Cohort analysis requires disclosed cohort data. Do not infer cohort behavior from aggregate growth and retention.
- A reconciliation is a test only against an independently reported figure. `units × (revenue ÷ units) = revenue` is true by construction and proves nothing: reconcile to reported ARPU, ASP or segment revenue instead.
- Price / volume / mix: `volume effect = ΔQ × P₀`; `price effect = ΔP × Q₁`, with P at constant mix; `mix effect = revenue change − volume − price`. Show the residual rather than forcing it to zero.

## 6. Composite Scores

Show every input and every index. If an input is missing, print "not computable: missing {input}"; never estimate it. All three compare fiscal year `t` with `t−1` (or two non-overlapping LTM periods). None applies to banks, insurers or other balance-sheet financials: print "not applicable".

**Beneish M-Score**

| Index | Formula | Higher means |
|---|---|---|
| DSRI | `(AR_t ÷ Sales_t) ÷ (AR_t−1 ÷ Sales_t−1)` | Receivables growing faster than sales |
| GMI | `gross margin_t−1 ÷ gross margin_t` | Margin deteriorated |
| AQI | `[1 − (current assets + net PP&E + securities) ÷ total assets]_t ÷ [same]_t−1` | More soft assets |
| SGI | `Sales_t ÷ Sales_t−1` | Faster growth |
| DEPI | `[dep ÷ (dep + net PP&E)]_t−1 ÷ [dep ÷ (dep + net PP&E)]_t` | Depreciation rate slowed |
| SGAI | `(SG&A_t ÷ Sales_t) ÷ (SG&A_t−1 ÷ Sales_t−1)` | SG&A growing faster than sales |
| LVGI | `[(current liabilities + long-term debt) ÷ total assets]_t ÷ [same]_t−1` | Leverage rose |
| TATA | `(income from continuing operations − CFO)_t ÷ total assets_t` | More accruals |

`M = −4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI + 0.115·DEPI − 0.172·SGAI + 4.679·TATA − 0.327·LVGI`. Above −1.78 is a flag. GMI and DEPI are prior-year over current-year; the other ratio indices are current over prior.

**Piotroski F-Score** — one point each, 0 to 9: (1) ROA > 0; (2) CFO > 0; (3) ROA higher than prior year; (4) CFO > net income; (5) long-term debt ÷ average assets lower; (6) current ratio higher; (7) no net new shares issued; (8) gross margin higher; (9) asset turnover higher. ROA = net income ÷ beginning total assets. 8-9 strong, 0-2 weak.

**Altman Z** — a distress score; it belongs to credit analysis.

| Variant | Use for | Formula | Zones |
|---|---|---|---|
| Z | Public manufacturers | `1.2·X1 + 1.4·X2 + 3.3·X3 + 0.6·X4 + 1.0·X5` | > 2.99 safe; < 1.81 distress |
| Z″ | Non-manufacturers, services, technology | `6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4″` | > 2.6 safe; < 1.1 distress |

`X1` = working capital ÷ total assets; `X2` = retained earnings ÷ total assets; `X3` = EBIT ÷ total assets; `X4` = market value of equity ÷ total liabilities; `X4″` = book equity ÷ total liabilities; `X5` = sales ÷ total assets.

## 7. Reading Filings

Read the section that holds the answer; search only for what a section does not cover.

1. List filings with `discover_company_documents` for the quarters needed.
2. Read the named section with `get_document_content`. Choose the section without asking the user. If section boundaries are unusable (one section holds most of the filing), fall back to step 3 and say so.
3. Then at most **8 phrase-level searches** per report (default), one phrase and one quarter per call, latest quarter first. Use filing wording, never single common words or word stems. Stop when the question is answered; if one rephrasing finds nothing, record the gap.

| Analysis | Read |
|---|---|
| Debt stack, maturities, covenants, rates | Debt footnote and liquidity section of the latest 10-K, updated by the latest 10-Q |
| Buybacks: shares, average price, authorization | Issuer purchases table (Item 5 in the 10-K, Part II Item 2 in the 10-Q) |
| Business model, customers, suppliers, competition | Item 1 (Business) of the latest 10-K |
| Supplier and customer concentration | Item 1, Item 1A, and the concentrations or segment note |
| Revenue quality, deferred revenue, contract assets | Revenue recognition note |
| Segments and geographic mix | Segment note |
| Controls, restatements, auditor | Item 9A, Item 4.02 and 4.01 8-Ks |
| Non-GAAP reconciliation | Earnings press release (8-K exhibit) |
| Guidance, tone, Q&A | Latest earnings call transcript in full (non-internal version) |
| Governance, pay, ownership | Proxy statement (DEF 14A). If Daloopa does not carry it, write "not sourced". |
| Acquisitions and impairments | Business combinations and goodwill notes |

## 8. Sector Applicability

| Metric family | Not meaningful for | Use instead |
|---|---|---|
| EBITDA, net debt, leverage, coverage, maturity wall | Banks, insurers, brokers, specialty finance; the finance arm of an industrial | Capital ratios, reserve coverage, funding mix, liquidity ratios |
| Gross margin, cash conversion cycle, operating NWC | Banks, insurers | Net interest margin, provisions vs. charge-offs, combined ratio, reserve development |
| Levered FCF, FCF conversion | Banks, insurers; REITs | Earnings and capital generation; FFO and AFFO |
| Beneish, Piotroski, Altman | Balance-sheet financials | Not applicable |
| RM / WIP / FG inventory split | Retailers, software, services, carriers | Total inventory days where inventory exists, otherwise omit |

A company with a captive finance arm is analyzed on an industrial ex-finance basis, with the split stated. A skill whose core analysis does not apply to the company says so at step 1 and either switches to the alternative or stops.

## 9. Currency and ADRs

- Carry three fields through every calculation: `reporting_currency`, `price_currency`, `adr_ratio` (ordinary shares per ADR; 1 for ordinary shares).
- Market cap needs price and share count in the same currency and unit: `market cap = price × shares ÷ adr_ratio`, converted at a stated rate and date when currencies differ.
- Compare ratios, growth rates and margins across currencies. Compare absolute amounts only after converting, with the rate and date shown.
- Format amounts with the reporting currency's symbol or code. Do not print "$" for a non-dollar reporter.
