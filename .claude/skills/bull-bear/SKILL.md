---
name: bull-bear
description: "Bull, base and bear case scenario framework for one public company, with drivers and a value for each case. Use when asked for scenarios, upside and downside cases, or a risk/reward view. Don't use for tracking an existing thesis quarter by quarter (thesis-tracker), a single-case intrinsic valuation (dcf), or a full written report (research-note)."
argument-hint: TICKER
---

Build a bull/bear/base case scenario framework for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below), `../metrics-definitions.md` (pull windows, year-to-date cash flows, reading filings) and `../kpi-taxonomy.md` (operating KPIs).**

This skill owns the scenario framework (`../data-access.md` Section 7). Each scenario is a bottoms-up operating case that ends in a **12-month price target**, so the three can be weighed against today's price. `../valuation-conventions.md` ("Conventions") defines the share count, EV bridge and multiples used to get there.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2). If `knowledge/{TICKER}/thesis.md` exists with `status: active`, relate the scenarios to its pillars.

Apply the sector gate (Conventions §1). It fixes which valuation metrics Step 6 may use:

| Company type | Metric for scenario prices |
|---|---|
| Standard, profitable | P/E (default); EV/EBITDA for capital-intensive, levered or D&A-heavy companies; FCF yield when cash conversion differs materially from earnings |
| Banks, insurers, balance-sheet financials | P/E or P/TBV only |
| REITs | P/FFO |
| Loss-making with revenue | EV/Sales, stated to be the weakest anchor |
| Pre-revenue | No multiple applies: scenarios are stated as operating outcomes with probabilities and no price. Say so in the bottom line. |

## 2. Data Pull
**Display window: 8 quarters. Pull window: 12 quarters** back from `latest_calendar_quarter`, which supports YoY growth for the displayed quarters and LTM multiples at the 8 displayed quarter-ends. Check cash flow items for year-to-date reporting (`../metrics-definitions.md` Section 2).

- Revenue, gross profit, operating income, D&A, EBITDA, net income, diluted EPS, operating cash flow, capex, levered FCF (definitions in `../metrics-definitions.md`)
- Segment and geographic revenue
- Operating KPIs: choose them from `../kpi-taxonomy.md`, one row per segment's business model, using `knowledge/{TICKER}/kpis.md` first if it exists. These are the building blocks of the scenario revenue builds.
- Capital return: period-end shares, repurchases, dividends
- At each displayed quarter-end: the EV bridge items (Conventions §3) and share-count inputs (Conventions §2)
- Guidance series

Compute LTM revenue, EBITDA, net income, diluted EPS and levered FCF: the baseline the scenarios build from. Flag one-time items that distort a quarter.

**Prices** (`../data-access.md` Section 1.7): the latest close, and the close at each of the 8 displayed quarter-ends. Check the window for a split (Conventions §5).

**Own-history multiple range.** Compute the Step 1 metric on an LTM basis at each of the 8 quarter-ends (Conventions §4): low, median, high, and today's. State that the range is 8 observations.

**Peer range.** Read the peer median and quartiles of the same LTM multiple from a fresh `/comps` sidecar (`reports/{TICKER}_comps.json`). If none exists, build the peer set by the method in Conventions §9 and compute the multiple for it, compactly.

## 3. Qualitative Research
Read first (`../metrics-definitions.md` Section 7): the latest earnings call transcript in full, and Item 1A and Item 1 of the latest 10-K. From these take the risk factors, growth drivers, competitive dynamics, management's outlook, capital-allocation intentions and macro or regulatory exposures.

Then, for anything those do not answer, a few phrase-level searches under the rules in `../data-access.md` Section 8.3.

**Expert calls (optional):** per `../data-access.md` Sections 1.8 and 8.4. Use insider views on demand, pricing, competition and margins to sharpen scenario assumptions: an expert-flagged share loss belongs in the bear case.

**Consensus (if available, `../data-access.md` Section 3):** where consensus revenue and EPS sit against the base case, and the direction of recent revisions, with the source named. If not available, skip.

## 4. Construct the Three Scenarios
Each scenario covers the **next four quarters** after `latest_calendar_quarter` (NTM). For each, build revenue bottoms-up with the "Revenue build" arithmetic for each segment's business model in `../kpi-taxonomy.md` (units × ASP, subscribers × ARPU, segment growth by driver), then margins, then earnings. Show the arithmetic: a revenue range without a build is not a scenario.

- **Base:** current trends continue. Growth rates, margins and KPI progression from the last 4-8 quarters, adjusted for guidance. This is the most likely case.
- **Bull:** the most favorable realistic path. Say what has to go right in each business line, anchored on the company's own historical highs, and name the catalysts. Include how buybacks add to EPS.
- **Bear:** realistic downside. Say what breaks in each business line, anchored on historical lows, the risk factors, and specific cost headwinds from filings. Consider how capital return changes in a downturn.

For each scenario compute NTM revenue, EBITDA, net income, levered FCF and diluted EPS (net income ÷ the scenario's share count, reflecting its buyback assumption), all "(calc.)".

## 5. Probabilities
Do not default to 25 / 50 / 25. Weight the scenarios from the most recent evidence (accelerating results raise the bull weight, intensifying headwinds the bear weight) and give the reasoning. The weights sum to 100%.

Be honest about which case is most likely. If the bear case is more probable, say so. If the bull case needs several things to go right at once, say that the requirements compound.

## 6. Turn Each Scenario Into a 12-Month Price
**Basis.** In twelve months, a scenario's NTM earnings will be the company's LTM earnings. Each scenario price is therefore:

```
12-month price = scenario NTM metric × the LTM multiple expected to prevail in 12 months
```

Both sides are on an LTM basis as of that date, which is why the multiple is drawn from the LTM ranges in Step 2 and no forward multiple is needed. Use the same metric for all three scenarios.

**The multiple for each scenario** comes from the two ranges in Step 2, and the reason is stated:
- The market pays more for accelerating growth and expanding margins (bull: toward the upper end of the own-history and peer ranges) and less for the reverse (bear: toward the lower end). The base case uses a multiple near today's unless there is a stated reason for it to change.
- A multiple outside both observed ranges needs an explicit argument.
- Show, for each scenario, how much of the price change from today comes from earnings and how much from the multiple. If the bull case is mostly multiple, call it a multiple-expansion bet.

**Compute.**
- Equity multiples (P/E, P/TBV, P/FFO): price = scenario per-share metric × multiple.
- FCF yield: equity value = scenario NTM levered FCF ÷ yield; price = equity value ÷ scenario shares.
- EV multiples: scenario EV = scenario metric × multiple; equity value through the Conventions §3 bridge in reverse, with **net debt as of 12 months out** (latest net debt less the scenario's NTM levered FCF, plus its buybacks and dividends); price = equity value ÷ scenario diluted shares (Conventions §2).
- Return to target = `scenario price ÷ latest close − 1`. This is a 12-month price return; state the dividend yield separately.

**Cross-check against the DCF.** If a fresh `/dcf` sidecar exists, compare the base scenario price with its base value and the bull and bear prices with its high and low. A DCF value is a value today, not a 12-month target: expect the base target to sit above it by roughly the cost of equity, and explain any gap beyond about 20%. If no sidecar exists, skip this and point to `/dcf` in Next steps. Do not build a DCF here.

**Weighted value, skew and what the price implies.**
- `Probability-weighted price = Σ probability × scenario price`; expected return against the latest close.
- `Skew = bull return ÷ |bear return|`, and the probability-weighted version `P(bull) × bull return ÷ (P(bear) × |bear return|)`.
- **Breakeven bull probability.** Holding the base probability fixed, the bull probability at which the weighted price equals today's price `P0`:

  ```
  p_bull* = (P0 − P(base) × Base − (1 − P(base)) × Bear) ÷ (Bull − Bear)
  ```

  If `p_bull*` falls outside 0 to `1 − P(base)`, today's price is outside what these scenarios can explain: say which side. Otherwise compare it with your own bull probability: that difference is the disagreement with the market.
- State which scenario the current price sits closest to.

Be direct. A 1:1 skew with a base case near the current price is not an idea.

## 7. Save Report and Sidecar
Write `reports/{TICKER}_bull_bear.html` from `../report-template.html` as described in `../design-system.md`, generated by a script from the pulled data.

Report outline:
1. Title "{Company} ({TICKER}) — Bull / Base / Bear", meta line, bottom-line block. The call names the most likely scenario, the weighted 12-month value against the current price, and the skew; the bullets are the three scenario prices and returns, the LTM baseline, and the single KPI the bull-bear spread turns on.
2. **Baseline:** 8-quarter financial table with YoY rows, LTM column, segment and geographic revenue, KPI trends, capital return.
3. **The three scenarios**, each with its assumptions, the segment revenue build, NTM revenue, margins and EPS, the implied KPI path, and its catalysts or risks.
4. **Scenario valuation table:** for each scenario the metric, the NTM figure, the multiple and its rationale, the 12-month price, the return against the latest close, the split of that return between earnings and multiple, and the probability. Then the weighted price, expected return, skew and breakeven bull probability. Beside it, the own-history and peer multiple ranges (with their observation counts) and the DCF cross-check if one was available. **Chart 1:** a range bar (720 × 200) from the bear to the bull price with markers at bear, base, bull and the weighted price, and a line at the current price.
5. **Scenario comparison. Chart 2:** NTM revenue and NTM diluted EPS for bear, base and bull as two adjacent panels, each with the LTM actual as a reference bar.
6. **Probability reasoning**, **key swing factors** (the 3-5 variables that decide which scenario plays out, each with the reported datapoint to watch), risk factors and growth drivers from filings, expert views mapped to scenarios if calls were available.
7. **Next steps**, chosen from the findings: typically `/thesis-tracker` to monitor the swing factors, `/reverse-dcf` to see which scenario the price already embeds, `/dcf` if no DCF was available for the cross-check.

Write the sidecar `reports/{TICKER}_bull_bear.json` per Conventions §12, with one `methods` entry "Scenario 12-month targets" (low = bear, base = base, high = bull, `"basis": "12-month price target, {metric} on LTM multiples"`), and under `assumptions` the probabilities, the multiple used in each scenario, the weighted price, skew and breakeven bull probability. These are 12-month targets, not present values: a consumer must not place them on the same axis as present-value methods without saying so.

Run the Final Checks in `../design-system.md` before saving. For this skill also assert in the script: probabilities sum to 100%; each scenario's segment build sums to its total revenue; each scenario price recomputes from its metric and multiple (through the bridge for EV multiples); the weighted price and the breakeven probability recompute from the scenario prices and weights.

Tell the user where the report and sidecar were saved. State the three 12-month prices, the weighted value and the skew in one sentence; then which scenario is most likely and why, the swing factors between bull and bear, and which scenario the current price already reflects.
