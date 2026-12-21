---
name: lbo
description: "Leveraged buyout analysis with sources and uses, debt schedule, sponsor returns and an LBO floor valuation. Use when asked whether a company could be taken private, what a sponsor could pay, or for an LBO model. Don't use for a strategic merger of two public companies (merger-model), standalone credit analysis (credit), or a list of likely buyers (buyer-universe)."
argument-hint: TICKER
---

Build a leveraged buyout (LBO) analysis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access, citations, reuse), `../design-system.md` and `../report-template.html` (report format), `../valuation-conventions.md` (share count, EV bridge, deal defaults, summary sidecar) and `../metrics-definitions.md` (EBITDA, net debt, leverage, coverage, pull windows, reading filings).**

An LBO answers two questions: what can a financial sponsor pay for this business and still earn its required return (the "LBO floor"), and can the business carry the debt? The floor is a control-basis value. It is written to the summary sidecar so `/football-field` can show it, labelled as such.

Share count, the EV bridge, EBITDA, net debt, leverage, coverage and every deal default (premium, fees, leverage limits and tests, minimum cash, hurdle rates, exit multiple, management pool, interest deductibility) are defined in the two reference files. This skill does not restate them. Every default is an assumption: list each one in the report's assumptions table with its value and source, and let the user's prompt override any of them. Where this skill sets a value the references leave open, it says "skill default".

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

Apply the sector gate (`../valuation-conventions.md` Section 1). Stop, and tell the user why, if the company is a bank, insurer, broker or other balance-sheet financial, a REIT, pre-revenue, or has LTM EBITDA at or below zero: there is no cash flow to lever, and the output would be meaningless. For a company with a captive finance arm, run the analysis on the industrial business ex-finance and state the split, or stop if the filings do not allow the split.

If `reports/{TICKER}_comps.json` or `reports/{TICKER}_precedent_transactions.json` passes the reuse rule (`../data-access.md` Section 7), read the peer median EV/EBITDA and the precedent median from it for the comparisons in Steps 4 and 9.

## 2. Prices
One `get_stock_prices` range covering the last 12 months (`../data-access.md` Section 1.7):
- Latest close.
- **Unaffected price**, as defined in `../valuation-conventions.md` Section 5. If no credible deal report exists, the unaffected price is the latest close: say so.
- 52-week high and low, for context on the premium.

Risk-free rate: per `../valuation-conventions.md` Section 7 (sourced and dated, or the labelled default).

## 3. Financial Profile
**Display:** the last 8 quarters plus LTM. **Pull:** 12 quarters, so every displayed quarter has a year-over-year comparison and the worst four-quarter stretch can be found. Check for year-to-date cash flows on the first cash-flow pull (`../metrics-definitions.md` Section 2).

Pull: revenue, gross profit, operating income, D&A, stock-based compensation, capex, the operating NWC components, income tax and pre-tax income, interest expense, total debt including finance leases, cash, short- and long-term marketable securities, preferred stock, non-controlling interests, period-end basic shares, and option, RSU and convertible detail where disclosed.

Compute, per `../metrics-definitions.md` Section 4: LTM revenue, LTM EBITDA (SBC not added back; this is the figure that sizes the debt), net debt, leverage, and the tax rate. If the company reports an adjusted EBITDA, show it on its own row and do not size debt on it. Also compute:
- EBITDA margin range across the 12 quarters (peak and trough)
- Unlevered cash conversion = `(LTM EBITDA − capex − ΔNWC − cash taxes) ÷ LTM EBITDA`
- The largest decline in four-quarter EBITDA within the window. This drives the downside case.

**Existing debt terms.** Read the debt footnote and liquidity section of the latest 10-K, updated by the latest 10-Q (`../metrics-definitions.md` Section 7): maturities, coupons, and change-of-control provisions. Take near-term guidance from the latest earnings release or call transcript. Use phrase-level searches only for what those sections do not answer, within the search cap.

## 4. Purchase Price
- Offer price per share = unaffected price × (1 + control premium), at the three premiums in `../valuation-conventions.md` Section 10. The middle one is the base case.
- Diluted shares at each offer price (`../valuation-conventions.md` Section 2). The share count rises with the offer price, so compute it per case.
- Equity purchase price = offer price × diluted shares.
- **Entry EV** = equity purchase price run through the EV bridge (`../valuation-conventions.md` Section 3).
- Entry multiples: entry EV ÷ LTM EBITDA, ÷ LTM revenue, and ÷ (LTM EBITDA − LTM capex).
- **Unaffected trading multiple** = EV at the unaffected price ÷ LTM EBITDA. This is the exit multiple in Step 8.

Show the three premium cases side by side, next to the unaffected trading multiple and, where a sidecar was read in Step 1, the peer and precedent medians.

## 5. Sources and Uses
The identity is in `../valuation-conventions.md` Section 10. For this skill:

```
Uses    = equity purchase price
        + existing debt refinanced, including any change-of-control premium
        + preferred stock redeemed
        + transaction and financing fees
        + minimum cash left on the balance sheet

Sources = new debt + all existing cash and marketable securities + sponsor equity

Sponsor equity = Uses − new debt − existing cash and marketable securities
Post-close net debt = new debt − minimum cash
```

Minimum cash appears once, as a use. Existing cash appears once, as a source, in full. Non-controlling interests stay outstanding: they are in entry EV, are not a use, and are held constant through the hold period (assumption).

**New debt.** Start from the leverage limits in `../valuation-conventions.md` Section 10 and split into two tranches (skill defaults):

| Tranche | Starting size | Rate | Amortization |
|---|---|---|---|
| Senior secured term loan | Up to the senior limit | Risk-free + 3.50% | 1% per year plus the cash sweep |
| Junior (unsecured notes or second lien) | The remainder up to the total limit | Risk-free + 6.00% | Bullet |

Then apply the three leverage tests from the same section and reduce debt until all pass, cutting the junior tranche first. For a cyclical, capex-heavy or sub-15% EBITDA margin business, start 1.0-1.5x lower and say why. State which test, if any, set the final debt amount.

Show the two-sided table with each line as a percentage of the total and as a multiple of LTM EBITDA. Assert in the script that sources equal uses.

## 6. Operating Projections (5 Years)
Build the projection in the report script. Do not use `infra/projection_engine.py` here: it does not model a new capital structure.

- **Revenue:** company guidance for year 1 where given; then fade linearly from the trailing two-year growth rate to 2.5% by year 5. Use a segment or KPI build where the data supports one.
- **EBITDA margin:** the LTM margin, held flat. No margin expansion in the base case.
- **Capex and D&A:** trailing percentage of revenue.
- **ΔNWC:** operating NWC as a percentage of revenue, applied to the change in revenue.
- **Cash taxes:** tax rate × (EBITDA − D&A − cash interest), floored at zero. Interest is treated as fully deductible, per the interest-deductibility assumption in `../valuation-conventions.md` Section 10: carry that caveat into the assumptions table.

Three cases:
- **Base.**
- **Upside (sponsor case):** base plus a cost programme of 100-200bps of margin over three years (skill default), labelled as an assumption.
- **Downside:** in year 2, revenue and margin repeat the worst four-quarter stretch found in Step 3, then recover to the base growth rate.

## 7. Debt Schedule
For each year and each case:
- Cash available for debt service = EBITDA − capex − ΔNWC − cash taxes − cash interest.
- Mandatory amortization first, then all remaining cash sweeps the term loan. Cash never falls below the minimum.
- Interest on average balances. Interest depends on the sweep and the sweep on interest: iterate until the closing balance changes by less than 0.1%.
- Track: tranche balances, total debt, net debt, leverage, interest coverage, cumulative paydown.

Assert that each year's opening balance equals the prior year's closing balance. In the downside case, flag any year in which coverage falls below 1.5x or cash available for debt service is negative. That is a financing failure, not just a lower return, and it belongs in the bottom line if it happens.

## 8. Exit and Returns
- **Exit year:** year 5 (base); also years 3 and 4.
- **Exit multiple:** the unaffected trading multiple from Step 4, or the peer median if lower, held fixed in every case and at every offer price (`../valuation-conventions.md` Section 10). Because the entry multiple includes the premium, the base case shows multiple contraction. That is correct: a sponsor cannot assume the next buyer pays its premium again.
- Exit EV = exit-year EBITDA × exit multiple.
- **Exit equity** = exit EV − non-controlling interests − exit net debt.
- **Management incentive pool** = pool percentage × max(0, exit equity − sponsor equity invested).
- Sponsor proceeds = exit equity − pool. **MOIC** = sponsor proceeds ÷ sponsor equity. **IRR** = `MOIC^(1 ÷ years) − 1`, with no interim dividends. Report both gross and net of the pool; the net figures are the headline.

**Returns attribution.** Decompose the sponsor's net gain (sponsor proceeds − sponsor equity) into five lines, with entry multiple = entry EV ÷ LTM EBITDA:

| Line | Formula |
|---|---|
| EBITDA growth | (exit EBITDA − LTM EBITDA) × entry multiple |
| Multiple change | (exit multiple − entry multiple) × exit EBITDA |
| Net debt reduction | post-close net debt − exit net debt |
| Fees and transaction costs | − (fees + change-of-control premium paid) |
| Management incentive pool | − pool |

Assert that the five lines sum to the sponsor's net gain. Show each in dollars and as a percentage of the total. If debt paydown supplies more than half the gain, say that the return depends on leverage, not on growth.

## 9. Sensitivities
Heatmap tables (shaded cells): 20% IRR and above green, 15-20% unshaded, below 15% red. All IRRs are net of the management pool. The base case must be a cell in each grid and must match the headline.

1. **Offer premium × exit multiple** (unaffected multiple −2x to +2x in 1x steps) → IRR.
2. **Total leverage × exit year** (3, 4, 5) → IRR, with leverage from 4.0x up to the total limit in 0.5x steps. A cell whose structure fails any leverage test shows "fails {test}" in place of a return.
3. **Operating case × exit year** → IRR and MOIC for base, upside and downside.

## 10. LBO Floor
Solve for the highest offer price per share at which the base case, exiting in year 5, returns 20% and then 25% net IRR.

At every trial price:
1. Recompute diluted shares, equity purchase price, entry EV, fees and uses.
2. Re-size the debt: the lesser of the leverage limits and what the three tests allow at that price. Sponsor equity is the remainder.
3. Hold the exit multiple fixed at the Step 8 value. It does not change with the trial price.

Net IRR falls as the price rises, so bisect between 0.25x and 3x the unaffected price, until the price changes by less than 0.1%. A price that reaches the hurdle only by breaching a test is not a valid floor.

Report for each hurdle: the price per share, the implied premium or discount to the unaffected price, the implied entry EV ÷ LTM EBITDA, and the constraint that bound. The 25%-20% range is the floor. If the unaffected price itself returns less than 20%, say plainly that the company is not an LBO candidate at the current price, and report the price at which it would be.

## 11. LBO-ability Verdict
Score each factor Strong / Adequate / Weak, with the number behind it:
- **Cash-flow stability:** peak-to-trough EBITDA in the window; recurring share of revenue where disclosed.
- **Cash conversion:** the Step 3 ratio (skill default bands: 60% and above strong, below 40% weak).
- **Capex intensity:** capex ÷ revenue and ÷ EBITDA.
- **Cyclicality:** the downside case outcome from Step 7.
- **Existing leverage and refinancing friction:** current leverage; change-of-control terms.
- **Size:** the sponsor equity required. As a labelled assumption, a cheque above roughly $15-20bn exceeds what a single fund writes and needs a consortium. Cite a Tier-1 source for any specific deal used as a reference point.
- **Operating levers:** margin gap to peers (from the comps sidecar if read), separable segments.

One-line verdict: **Attractive LBO candidate / Financeable but returns are thin / Not a viable LBO**, with the single assumption it is most sensitive to. Do not name private equity firms unless a Tier-1 source ties them to this company.

## 12. Save Report and Sidecar
Write `reports/{TICKER}_lbo.html` with a script, using the `<style>` block from `../report-template.html` and the rules in `../design-system.md`. Sections, in order:

1. Title; meta line with the date, the latest close and its date, and the unaffected price and its date.
2. **Bottom-line block:** the verdict and the floor range against the current price; three cited supports (base net IRR, the binding leverage test, cash conversion); the assumption that would change the view.
3. **Summary table:** unaffected and base offer price; entry EV and multiple; exit multiple; total leverage and sponsor equity share; base net IRR and MOIC; floor range; verdict.
4. **Financial profile:** 8 quarters plus LTM of revenue, EBITDA, margin, capex, ΔNWC and cash conversion.
5. **Purchase price:** the three premium cases.
6. **Sources and uses**, with the binding test stated.
7. **Assumptions:** every default used, its value, and whether it comes from the shared deal defaults, a skill default, the user, or a named source.
8. **Operating projections:** base case by year; upside and downside summarized.
9. **Debt schedule** by tranche and year, with leverage and coverage rows. Chart 1: stacked bars of debt by tranche at close and each year-end, with leverage as a line on a labelled second axis.
10. **Returns:** IRR and MOIC by exit year and case, gross and net of the pool; the attribution table. Chart 2: waterfall from sponsor equity invested through the five attribution lines to sponsor proceeds.
11. **Sensitivities:** the three grids.
12. **LBO floor.** Chart 3: horizontal range bars for the floor (25%-20% IRR), the 52-week range, and the three offer prices, with a line at the current price.
13. **LBO-ability scorecard** and verdict.
14. **Risks to the analysis:** financing-market conditions, rate sensitivity, the downside case, what a strategic buyer could pay instead.
15. **Next steps**, chosen from the findings (`../data-access.md` Section 7): for example `/buyer-universe` for what a strategic could pay, `/credit` for the existing debt stack, `/football-field` to set the floor against other methods.

Write the summary sidecar `reports/{TICKER}_lbo.json` in the format of `../valuation-conventions.md` Section 12. Its `methods` entry is "LBO floor (25%-20% net IRR)" with low, base and high per share, basis "control". Put the unaffected price and date, the exit multiple, total leverage, the binding test, base net IRR and MOIC, and sponsor equity under `assumptions`, and list any departure from the shared deal defaults under `deviations`.

Run the Final Checks in `../design-system.md` before saving. The script must assert: sources equal uses; the debt schedule rolls forward; the attribution sums to the sponsor's net gain; each grid's base cell equals the headline.

Tell the user where the report and sidecar were saved. Summarize: base net IRR and MOIC, the floor range against the current share price, which test bound the structure, where the return comes from, and whether this is a realistic sponsor target.
