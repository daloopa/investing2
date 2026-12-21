---
name: buyer-universe
description: "Potential acquirer screen for a target company: strategic and financial buyers ranked by capacity to pay, strategic fit and likelihood. Use when asked who could buy a company or to build a buyer list for a sell-side process. Don't use for historical deal multiples (precedent-transactions), accretion/dilution of one specific deal (merger-model), or activist vulnerability (activism)."
argument-hint: TICKER
---

Build a buyer universe analysis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access, citations, reuse, peers, web sourcing), `../design-system.md` and `../report-template.html` (report format), `../valuation-conventions.md` (share count, EV bridge, multiples, peer set, deal defaults, capacity to pay, accretion test), `../metrics-definitions.md` (EBITDA, net debt, leverage, pull windows, reading filings) and `../kpi-taxonomy.md` (operating KPIs by business model).**

This is the sell-side strategic-alternatives view: who could realistically acquire this company, what each could afford, why they would want it, and what stops them. It names the counterparties that `/precedent-transactions` (what has been paid) and `/lbo` (what a sponsor can pay) leave anonymous.

Share count, the EV bridge, multiples, net debt, leverage, the capacity-to-pay formula, the accretion test and every deal default (premium, fees, minimum cash, leverage ceiling) are defined in the reference files. This skill does not restate them. Every default is an assumption: show it in the report and let the user's prompt override it. Be candid. If there is no credible buyer, that is the finding.

This is an illustrative analysis: no transaction is implied, and the report's meta line says so.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

Apply the sector gate (`../valuation-conventions.md` Section 1). If the target is a bank, insurer or other balance-sheet financial, stop and say why: capacity to pay for a financial is a regulatory-capital question, which this skill does not model. A candidate **buyer** that is a financial stays on the list with its capacity marked "not assessed (financial)".

Check `reports/` for sidecars that pass the reuse rule (`../data-access.md` Section 7): `{TICKER}_comps.json` (peer set), `{TICKER}_lbo.json` (sponsor case), `{TICKER}_precedent_transactions.json` (premiums paid).

## 2. Target Profile and Deal Size
**Display:** LTM plus an 8-quarter trend. **Pull:** 12 quarters. Check for year-to-date cash flows (`../metrics-definitions.md` Section 2).

Pull: revenue, gross profit, operating income, D&A, net income, diluted EPS, operating cash flow, capex, total debt including finance leases, cash, marketable securities, preferred stock, non-controlling interests, period-end basic shares and dilution detail, segment revenue and operating income, geographic revenue, and the three to five KPIs that define the business (`../kpi-taxonomy.md`).

Compute per the references: LTM EBITDA, net debt, the unaffected price (`../valuation-conventions.md` Section 5), diluted market cap, EV, EV/EBITDA and P/E.

**Deal size** at the three control premiums in `../valuation-conventions.md` Section 10: offer price, diluted shares at that price, offer equity value, offer EV. The base premium is the cheque every buyer is measured against.

**Target-side blockers.** List the latest proxy statement with `discover_company_documents` and read its ownership and governance sections; read the change-of-control terms in the 10-K debt footnote (`../metrics-definitions.md` Section 7). Record: controlling holder, dual-class structure, rights plan, required regulatory approvals. If Daloopa does not carry the proxy, write "not sourced" for those items. Do not fill them from memory. A controlling holder or dual-class structure changes the whole analysis: put it at the top of the report.

## 3. Identify Strategic Buyers
Build the long list from four directions, recording the evidence for each name:

**a. Competitors.** The `/comps` peer set from the sidecar if one was found; otherwise `discover_companies(industry_id=...)` for the target's industry (`../valuation-conventions.md` Section 9). Add the competitors the target names in Item 1 of its latest 10-K, read once.

**b. Adjacent players.** Companies selling other products to the same customers, or the same products where the target is strong and they are weak. Use segment and geographic data, and `knowledge/{TICKER}/industry.md` if it exists.

**c. Vertical integrators.** Major customers and suppliers named in the Item 1 and concentration disclosures already read. Reuse a fresh `/supply-chain` report or `knowledge/{TICKER}/supply-chain.md` if either exists.

**d. Reported interest.** Only from the target's own filings and press releases, or from one or two specific Tier-1 press searches about an approach to this company (`../data-access.md` Sections 2.5 and 8.6). Attribute each item to publication and date. If nothing citable is found, say so and move on.

Label any name added from outside the Daloopa industry list as an out-of-industry addition, with the reason.

**Cut to the short list: at most 8 buyers.** Keep those where the offer EV is no more than about 60% of the buyer's own EV (skill default), or where a Tier-1 source reports actual interest. A larger combination is a merger of equals: list it separately and do not run capacity on it. Prefer buyers with Daloopa coverage. A buyer Daloopa does not cover stays on the list only with figures from its own filings or Tier-1 press, attributed, and its capacity marked "limited data".

## 4. Buyer Financials
For each short-listed buyer, one lookup per ticker, then pull the latest four calendar quarters. Start with `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals` for the common set, then pull per buyer whatever that set lacks (debt, cash, marketable securities, D&A, interest): revenue, operating income, D&A, net income, diluted EPS, shares, operating cash flow, capex, dividends, repurchases, cash paid for acquisitions, goodwill, total debt, cash and securities, interest expense and income, segment revenue.

One batched `get_stock_prices` call for all buyers. Compute market cap, EV, net debt, leverage, P/E and EV/EBITDA per the references. Use calendar-period labels, since this is a cross-company comparison. For a buyer reporting in another currency, compare ratios only, or convert at a stated rate and date.

**One document per buyer.** Read the liquidity and capital-allocation discussion of each buyer's latest 10-K, or its latest earnings call transcript if that is where management discusses capital priorities. Take from it: the stated leverage target or rating commitment, M&A appetite and criteria, and any priority that competes with a deal (deleveraging, buybacks). Do not run a search battery per buyer. If a buyer's document does not address a point, write "not stated".

## 5. Capacity to Pay
For each buyer, apply the formula in `../valuation-conventions.md` Section 11, with the minimum-cash condition:
- **Leverage ceiling:** the buyer's stated target from the Step 4 document, cited; otherwise the default strategic ceiling. Say which.
- **Maximum cash consideration**, and its coverage of the offer equity value at the base premium: "can fund all-cash", "needs X% stock", or "cannot fund".
- **Pro forma net leverage** at close for an all-cash deal, and for the least-stock mix that stays within the ceiling.
- **Stock route:** new shares for an all-stock deal = offer equity value ÷ buyer price; target holders' pro forma ownership. Flag issuance above about 20% of the buyer's shares, which typically requires a buyer shareholder vote.
- **Relative size:** offer EV ÷ buyer EV.

Buyer cash is counted once, inside net debt. Do not add "excess cash" to the result.

## 6. Accretion Screen
At the base premium, with the least-dilutive feasible mix from Step 5, excluding synergies:
- The **accretion test** inequality in `../valuation-conventions.md` Section 10, both sides shown as percentages.
- Pro forma EPS = `(buyer LTM net income + target LTM net income − after-tax interest on new debt − after-tax interest foregone on cash used) ÷ (buyer shares + new shares)`, with new debt at the buyer's LTM cost of debt. Accretion or dilution in percent.
- **Breakeven synergies:** the pre-tax synergies at which dilution is zero, in dollars and as a percentage of the target's operating expenses.

This is a screen with no purchase accounting. Point to `/merger-model {BUYER} {TICKER}` for the full build on the top-tier names.

## 7. Strategic Fit and Impediments
For each buyer, argue from data, not adjectives:
- **Fit:** the specific segment, product, geography or KPI overlap or gap, with the cited figures ("adds $X.Xbn of recurring revenue to a mix that is 85% transactional").
- **Deal history:** cash paid for acquisitions over the pulled window and the change in goodwill, from the fundamentals. Largest deal done relative to this one, where the Step 4 document says.
- **Stated priorities:** from the Step 4 document. A buyer that has told investors it is deleveraging or prioritizing buybacks is a weaker candidate: quote and cite it.
- **Impediments:** overlap in the same segments (antitrust), with any prior challenged deal in the sector only from a Tier-1 source; foreign-investment or sector regulatory review; leverage from Step 5; a pending large deal; the target-side blockers from Step 2.

**Expert calls (optional):** call `get_expert_call_transcripts(company_id)` for the target (`../data-access.md` Sections 1.8 and 8.4). Skip if unavailable. Otherwise use insider views on competitive overlap and on which rivals would value the target's assets, labelled as opinion and cited.

## 8. Financial Buyer Assessment
If `reports/{TICKER}_lbo.json` was found in Step 1, read from it: the floor price range, base net IRR, total leverage, the binding test and the sponsor equity required. Do not recompute.

Otherwise run a compact check on exactly the `/lbo` basis, using the deal defaults in `../valuation-conventions.md` Section 10: debt at the total leverage limit reduced until the three tests pass; fees and minimum cash at the defaults; EBITDA grown at the trailing two-year rate, capped at 8% (skill default), with free cash flow repaying debt; exit in year 5 at the **unaffected trading multiple, held fixed**; returns net of the management pool. Report the approximate net IRR at the base premium and the highest premium that still returns 20%. Label it a compact check and point to `/lbo`.

Conclude: **sponsor-feasible / feasible only as a consortium or with a strategic partner / not feasible**, from the equity required, cash conversion and cyclicality. Describe the buyer type (large buyout funds, sector specialists, infrastructure capital). Do not name private equity firms unless a Tier-1 source ties them to this company, and then cite it.

## 9. Rank the Universe
Assign each buyer a tier with a one-paragraph justification:
- **Tier 1, most likely:** clear logic in the data, can fund the base premium within its ceiling, no disqualifying overlap, and stated intent or history consistent with a deal this size.
- **Tier 2, plausible:** logic and capacity exist, with one material impediment.
- **Tier 3, long shot:** logic on paper; two or more impediments, or the deal would transform the buyer.

State how many buyers could credibly appear in a process. If Tier 1 is empty, say so directly and say what it implies: any takeout premium in the stock is not supported by an identifiable buyer. Give the most likely alternative to a sale (status quo, divestiture, leveraged recapitalization) in two or three sentences.

## 10. Save Report
Write `reports/{TICKER}_buyer_universe.html` with a script, using the `<style>` block from `../report-template.html` and the rules in `../design-system.md`. It is a static page: no JavaScript. Show tiers as text in a column, not as custom badges. Sections, in order:

1. Title; meta line with the date, the close and its date, and "Illustrative analysis: no transaction is implied".
2. **Bottom-line block:** whether this is a realistic takeout candidate and who the most likely buyer is, or that there is no credible buyer; three cited supports; what would change the view.
3. **Target profile and deal size:** LTM figures, market values and multiples; offer equity value and EV at the three premiums; target-side blockers.
4. **Buyer universe overview** (wide table, one row per buyer, sorted by tier): type, tier, market cap, offer EV ÷ buyer EV, maximum cash consideration, pro forma leverage all-cash, all-stock ownership given up, accretion excluding synergies, key impediment.
5. **Capacity to pay:** per buyer, the ceiling and its source, net debt, maximum cash consideration, coverage, shares to issue. Chart 1: sorted horizontal bars of maximum cash consideration by buyer, with a vertical line at the offer equity value at the base premium.
6. **Accretion screen:** both sides of the accretion test, accretion percent, breakeven synergies. Chart 2: sorted horizontal bars of accretion or dilution by buyer, green and crimson by sign.
7. **Buyer profiles:** one sub-section per buyer with fit, deal history, stated priorities and impediments, as a prose table (`class="text"`) or short paragraphs.
8. **Financial sponsors:** the figures read or computed in Step 8, and the feasibility verdict.
9. **Process read:** competitive tension, alternatives, what would change the ranking.
10. **Sources and gaps:** documents read per buyer, web sources with publication and date, items marked "not sourced" or "not stated".
11. **Next steps**, chosen from the findings (`../data-access.md` Section 7): for example `/merger-model {BUYER} {TICKER}` on the Tier 1 names, `/lbo` for the full sponsor case, `/precedent-transactions` for what has been paid.

Run the Final Checks in `../design-system.md` before saving. The script must assert that each buyer's maximum cash consideration recomputes from the tabled inputs.

Tell the user where the report was saved. Highlight: the Tier 1 buyers and the strongest reason for each, whether any of them can fund an all-cash bid at the base premium, whether a sponsor bid is feasible, the biggest impediment across the universe, and your honest view of whether this is a realistic takeout candidate.
