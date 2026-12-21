---
name: reverse-dcf
description: "Reverse DCF showing the growth, margins and duration that the current stock price implies. Use when asked what is priced in or what expectations the market is embedding. Don't use for a forward intrinsic value estimate (dcf), peer multiples (comps), or scenario cases (bull-bear)."
argument-hint: TICKER
---

Build a reverse DCF (market-implied expectations analysis) for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below) and `../metrics-definitions.md` (pull windows, year-to-date cash flows, reading filings).**

A forward DCF asks what a company is worth and buries the answer in assumptions. A reverse DCF fixes the price and asks what the market has to believe. The output is a set of implied operating numbers to compare with history, guidance and peers. This skill never produces a price target; `/dcf` gives the forward version.

`../valuation-conventions.md` ("Conventions") defines the share count, EV bridge, unlevered free cash flow (UFCF), WACC and discounting. This skill uses them unchanged, so that it reconciles with `/dcf` (Step 5).

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

Apply the sector gate (Conventions §1) and state the outcome:
- **Banks, insurers and other balance-sheet financials:** the cash-flow solve does not apply. Report the one implied number that does: the sustainable ROE the price requires, from `P/TBV = (ROE − g) ÷ (cost of equity − g)` with cost of equity per Conventions §7 and `g` = 2.5%. Compare it with ROE over the last 12 quarters and with any stated ROE target, write a short report on that basis, and skip Steps 4-9.
- **REITs and pre-revenue companies:** stop and say the skill does not apply.
- **Loss-making with revenue:** continue. The margin-held solves use a normalized margin (Step 6).

## 2. Data Pull
**Display window: 12 quarters. Pull window: 16 quarters** back from `latest_calendar_quarter`, which supports LTM figures at the 12 displayed quarter-ends, the 3-year revenue CAGR, and the history in Step 9. Also pull annual revenue (`"{year}FY"`) for the fiscal year five years back, for the 5-year CAGR. Check cash flow items for year-to-date reporting first (`../metrics-definitions.md` Section 2).

- Revenue (total and by segment), gross profit, operating income (EBIT), D&A, stock-based compensation, interest expense and income, pre-tax income, income tax, net income
- Operating cash flow, capex, and the operating NWC components
- At each quarter-end: the EV bridge items (Conventions §3) and the share-count inputs (Conventions §2)

Compute, all "(calc.)":
- LTM revenue, EBIT margin, UFCF and **UFCF margin** (`UFCF ÷ revenue`, Conventions §6) at each displayed quarter-end. UFCF is after SBC by definition; show the margin with SBC added back as a reference row only.
- Revenue growth: latest quarter YoY, LTM YoY, 3-year CAGR, 5-year CAGR
- UFCF margin: LTM, 3-year average, and the high and low over the window

## 3. Market Inputs — the Fixed Point
- Latest close, and a 3-year price history in one range call, per `../data-access.md` Section 1.7. Check the window for a split (Conventions §5).
- Beta and the risk-free rate per `../data-access.md` Section 2.
- **Target EV** = the Conventions §3 bridge at the latest close, with diluted shares per Conventions §2.

## 4. Discount Rate and Terminal Growth
If a fresh `/dcf` sidecar exists (`reports/{TICKER}_dcf.json`, reuse rule in `../data-access.md` Section 7), take its WACC, tax rate and terminal growth and say so. Otherwise build WACC per Conventions §7 and use the default terminal growth in Conventions §8.

These inputs are fixed for the whole solve. Do not tune them to make the implied numbers look reasonable.

## 5. The Valuation Function
One function produces every number in this report. It is the `/dcf` calculation with a parametric cash flow path:

```
EV_qe(path) = Σ t=1..H  UFCF_t ÷ (1 + WACC)^(t − 0.5)
            + [ UFCF_H × (1 + gT) ÷ (WACC − gT) ] ÷ (1 + WACC)^(H − 0.5)
EV(path)    = EV_qe(path) × (1 + WACC)^(days since quarter-end ÷ 365)

UFCF_t = Rev_t × m          Rev_0 = LTM revenue          gT = terminal growth
```

**Parametric path `(g, m, N)`**, with horizon `H = N + 5`:
- Years 1 to N: revenue grows at `g`.
- Fade years N+1 to N+5: growth in year N+k is `g + (gT − g) × k ÷ 5`, so growth equals `gT` in year N+5 and the terminal value continues at `gT`.
- UFCF margin is `m` in every year.

The discounting, terminal value and roll-forward are those of Conventions §8 and §5. State the mechanics in the report: a reader with a spreadsheet must be able to reproduce every implied number.

**Reconciliation check.** If a fresh `/dcf` sidecar exists, feed its own five-year `revenue` and `ufcf` arrays through `EV_qe` (H = 5, no fade). The result must equal its `ev_quarter_end` within 0.5%. If it does not, find the difference before solving and, if it cannot be removed, state the gap in dollars in the report.

**Solving.** Run the solves in a script and report each converged value with the EV it reproduces (tolerance 0.1% of Target EV). Each solve has a feasibility gate; when a gate fails, write "not solvable on this basis" with the reason, and use the stated alternative. A bound returned by a failed solve is never reported as a finding.

| Solve | Unknown | Feasible when | Method |
|---|---|---|---|
| 6a | `g`, holding `m` and `N` | `m > 0` | Bisection on `g` between −10% and +60% (EV rises with `g` when `m > 0`) |
| 6b | `m`, holding `g` and `N` | always | Closed form: EV is linear in `m`, so `m = Target EV ÷ EV(g, 1, N)` |
| 6c | `N`, holding `g` and `m` | `m > 0` and `g > gT`, and `EV(N=0) < Target EV < EV(N=40)` | Bisection on `N` between 0 and 40 (EV rises with `N` only when `g > gT`) |

If the target lies above the upper bound of a feasible solve, report that the price cannot be justified within the bound ("no growth rate below 60% justifies the price at this margin").

## 6. Solve for the Implied Expectations

**Margin and growth held in the solves:**
- *Held margin* = LTM UFCF margin. If it is zero or negative, the held margin is the **normalized margin**: the 3-year average UFCF margin if positive, otherwise the peer median UFCF margin (Step 7), labelled as such. Say in the bottom line that the result rests on a margin the company has not yet earned.
- *Trend growth* = the lower of the 3-year revenue CAGR and LTM YoY growth. State which was used.

**6a. Implied revenue CAGR at the held margin.** Solve for `g` with `N = 10`, and again with `N = 5`. Report implied year-10 revenue in dollars, as a multiple of today's, and against any total addressable market the company itself cites.

**6b. Implied steady-state margin at trend growth.** Solve for `m` with `N = 10`. Translate it to an EBIT margin using LTM ratios: `EBIT margin ≈ (m + capex % − D&A % + ΔNWC %) ÷ (1 − t)`, labelled "(calc., approximate)".

**6c. Implied duration of above-terminal growth.** Solve for `N` at trend growth and the held margin. Below 3 years, the price implies growth is nearly over. Above 20, it implies a durability few companies have achieved. If `EV(N=0)` already exceeds the target, report that the price implies no growth period at all.

**6d. Value without growth.** `EV_no-growth = LTM UFCF ÷ WACC` (a zero-growth perpetuity). `Share of EV from future growth = 1 − EV_no-growth ÷ Target EV`. If LTM UFCF is negative, report 100% and say why.

## 7. Benchmark Each Implied Number
Express every comparison as a gap: "the price requires an 18.4% revenue CAGR for 10 years against 11.2% over the last 3 years, a 720bps gap".

- **Company history:** the growth and margin statistics from Step 2.
- **Guidance and long-term targets:** guidance series from `discover_company_series`, and the latest earnings call transcript or investor-day document read in full (`../metrics-definitions.md` Section 7). Use capped phrase searches only for what those do not cover ("long-term target", "financial framework", "total addressable market"). Targets are aspirations: check how the company performed against earlier ones.
- **Peers:** the peer set recorded in a fresh `/comps` sidecar, otherwise built as in Conventions §9. For each peer compute LTM growth, 3-year CAGR where history allows, and UFCF margin, on calendar-period labels. Outside industry forecasts follow `../data-access.md` Section 2.5.
- **Expert calls (optional):** per `../data-access.md` Sections 1.8 and 8.4, for views on demand durability, pricing power and competitive entry.
- **Consensus (if available):** implied near-term growth against consensus, with the source named (`../data-access.md` Section 3).

## 8. Implied-Expectations Grid
Hold `N = 10`. Rows: 7 revenue CAGRs centred on the 6a result, in 2-3 point steps. Columns: 6 UFCF margins centred on the held margin, in 2-3 point steps. Each cell is `EV(g, m, 10) ÷ Target EV − 1`. Cells near zero trace every combination the market could be believing.

Mark the current-trajectory cell (trend growth, LTM margin), the management-target cell if targets exist, and the best-peer cell. If the current-trajectory cell is deeply negative, the stock needs acceleration, margin expansion, or both.

## 9. How Expectations Have Moved
Recompute the 6a implied CAGR at six past dates: every second quarter-end over the last three years. At each date use that quarter-end close, that quarter's bridge and share count, and LTM revenue and held margin as of that quarter, with WACC held constant so the series isolates the change in expectations. Plot it against the LTM growth actually delivered at each date. This shows whether the stock moved because fundamentals changed or because belief about the future changed.

## 10. Verdict
Classify the implied expectations:
- **Beatable:** below what the company has already delivered and below credible guidance
- **Fair:** in line with the current trajectory; returns will come from execution, not re-rating
- **Demanding:** above company history, above peers, or needing a growth period few companies sustain

Support the verdict with the two or three widest gaps. State what has to happen operationally (which segment, which KPI, by when) and the earliest reported datapoint that will show whether it is happening.

Challenge the result:
- A low implied growth rate does not make a stock cheap if margins are at a cyclical high. Re-run 6a at the 3-year average margin and report both.
- A high implied growth rate does not make a short if the company has a record of exceeding it. Check the record.
- If more than 80% of EV depends on future growth, small changes in belief move the price a lot.
- Show the 6a result at WACC ± 1 point, so the reader sees how much rests on the discount rate.

## 11. Save Report and Sidecar
Write `reports/{TICKER}_reverse_dcf.html` from `../report-template.html` as described in `../design-system.md`, generated by the same script that ran the solves.

Report outline:
1. Title "{Company} ({TICKER}) — Reverse DCF: What the Price Implies", meta line, bottom-line block. The call is the verdict, stated as what the price requires against what the company has delivered; the bullets are the three widest gaps.
2. **Summary table:** each implied number beside its trailing counterpart and the gap; share of EV from future growth.
3. **The fixed point:** price and date, diluted shares and basis, every bridge item, Target EV, the WACC inputs, terminal growth, and whether they were read from `/dcf`. The reconciliation check result, if one was run.
4. **Method:** the valuation function, the fade formula, the feasibility gates and which solves passed.
5. **Historical baseline (12 quarters):** revenue, YoY growth, EBIT margin, UFCF, UFCF margin, and the SBC-added-back reference row.
6. **Implied revenue growth:** a table of benchmarks (implied 10-year, implied 5-year, trailing YoY, 3- and 5-year CAGR, management target, consensus if sourced, peer median, best peer) with each gap. **Chart 1:** sorted horizontal bars of those growth rates, the implied 10-year bar in gold.
7. **Implied margin:** the same comparison for UFCF and EBIT margin.
8. **Implied growth duration** and **value without growth**.
9. **Implied-expectations grid** as a heatmap table with the three marked cells.
10. **Peer comparison** table.
11. **How expectations have moved:** table of the six dates. **Chart 2:** two lines over those dates, implied CAGR and LTM growth delivered.
12. **WACC sensitivity** of the implied CAGR, the **verdict**, expert views if available.
13. **Next steps:** chosen from the findings, for example `/dcf` for the forward valuation, `/thesis-tracker` for the KPIs the price depends on, `/bull-bear` to frame what has to go right.

Write the sidecar `reports/{TICKER}_reverse_dcf.json` per Conventions §12. It has no price `methods`; record the implied values under `assumptions` (`implied_cagr_10y`, `implied_cagr_5y`, `implied_margin`, `implied_years`, `growth_share_of_ev`, `held_margin` and its basis, `verdict`).

Run the Final Checks in `../design-system.md` before saving. For this skill also assert in the script: each converged solve reproduces Target EV within tolerance; the grid cell at the 6a solution is zero; the reconciliation check passed or its gap is reported.

Tell the user where the report and sidecar were saved. Summarize: the verdict, the implied growth and margin against what the company has delivered, and how much of the enterprise value depends on growth that has not happened yet. If the price requires the company to outperform its own history and every peer, say plainly that expectations are demanding.
