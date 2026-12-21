---
name: comps
description: "Trading comparables analysis: peer multiples (EV/EBITDA, P/E, EV/Sales) and the valuation range they imply for a target company. Use when asked to value a company on peer multiples or to see how it trades against peers. Don't use for an Excel comp workbook (comp-sheet), an operating comparison across an industry without a valuation (industry), M&A deal multiples (precedent-transactions), or definitions of valuation multiples."
argument-hint: TICKER
---

Build a trading comparables analysis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below), `../metrics-definitions.md` (pull windows, year-to-date cash flows) and `../kpi-taxonomy.md` (operating KPIs).**

This skill owns two things other skills reuse: the company's **peer set** and its **trading multiples** (`../data-access.md` Section 7). `../valuation-conventions.md` ("Conventions") defines the share count, EV bridge and every multiple; this skill applies them and does not restate them.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2). Capture `industry_id`.

Apply the sector gate (Conventions §1). It decides which multiples the whole report uses, for the target and every peer:

| Company type | Multiples used |
|---|---|
| Standard | P/E, EV/EBITDA, EV/EBIT, EV/Sales, FCF yield |
| Banks, insurers, balance-sheet financials | P/E, P/TBV, with ROE as the explanatory metric. No EV-based multiples. |
| REITs | P/FFO and P/AFFO if FFO series exist in Daloopa; otherwise stop and say so |
| Loss-making with revenue | EV/Sales and EV/gross profit; other multiples shown as NM |
| Pre-revenue | Stop: trading multiples do not apply |

State the outcome in the report.

## 2. Peer Set
Build the set by the method in Conventions §9:
1. Call `discover_companies(industry_id=...)` with the target's `industry_id`. This list is the starting universe; peers are not chosen from memory.
2. Select 5-10 names on business model, end market, size and growth. A direct competitor at a different scale is more useful than a similar-sized company in another business.
3. If the industry list is a poor match for how the company is valued, add out-of-industry peers, each labelled as an addition with a one-line reason.
4. If `knowledge/{TICKER}/industry.md` records a peer set, start from it and say what you changed and why.

Look up each peer once (one ticker per lookup, check the returned name) and keep its `company_id` and `latest_calendar_quarter`.

**Common period.** All cross-company figures use the four calendar quarters ending at the latest `calendar_period` every company in the set has reported (Conventions §4, calendarization). Note any name that is a quarter ahead of the common period. Tables use calendar-period labels.

## 3. Data Pull
| | Display | Pull |
|---|---|---|
| Target | LTM at the common quarter and at the 8 latest quarter-ends, with LTM growth | 12 quarters |
| Each peer | LTM at the common quarter, with LTM growth | 8 quarters |

Use `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals` for the metrics the set shares, then fill what they omit per company with `discover_company_series` (`../data-access.md` Section 8.5). Check cash flow items for year-to-date reporting (`../metrics-definitions.md` Section 2). Run the peer pulls in parallel.

For the target and every peer:
- Revenue, gross profit, operating income, D&A, net income, diluted EPS
- Operating cash flow, capex
- At the common quarter-end: every EV bridge item (Conventions §3) and the share-count inputs (Conventions §2). Financials: common equity, goodwill and intangibles for tangible book.

Use one share basis and one EBITDA definition for every company in the set, and state both. If option and RSU detail is not available for all peers, use reported diluted weighted-average shares for all.

## 4. Prices
Pull the latest close for the target and all peers in **one batched call**, and the target's closes at its 8 latest quarter-ends, per `../data-access.md` Section 1.7. State the price date. Check for splits before combining prices with per-share data (Conventions §5).

## 5. Compute the Multiples
Compute every multiple from Daloopa fundamentals and these prices, per Conventions §3 and §4, for the target and each peer. Apply the NM rules and the statistics rules there: median as the central value, 25th-75th percentile as the range, `n` beside every statistic, min-max when fewer than 5 peers are meaningful. The target is never included in peer statistics.

Also compute for each company: LTM revenue growth, gross margin, operating margin, and LTM levered FCF margin.

**Target's own history.** LTM P/E and EV/EBITDA at each of its 8 latest quarter-ends, and the target's premium or discount to the *current* peer median at today's close versus its own 8-point range. State that this is 8 observations.

**Peers Daloopa does not cover.** Follow `../data-access.md` Section 2: a third-party multiple is labelled with its source in the table and kept out of the statistics unless its definition matches. Drop a peer with no usable data and say why.

**Forward multiples.** Only if sourced consensus exists (`../data-access.md` Section 3): build a separate NTM table, labelled per Conventions §4. If consensus is not available, the report has no forward columns at all and says "consensus not available" once.

## 6. Peer Operating KPIs
For the target and each covered peer, pull the KPIs for the group's business model from `../kpi-taxonomy.md` (for a mixed set, the row matching each company's largest segment; use `knowledge/{TICKER}/kpis.md` for the target if it exists) over the same common four quarters. The matrix will be sparse: say which KPIs are comparable across the group and which are company-specific. Comparable KPIs are the evidence for whether a premium is earned.

**Expert calls (optional):** per `../data-access.md` Sections 1.8 and 8.4, for views on competitive position, share shifts and pricing against the named peers. Use them in Step 8 as evidence for or against the premium.

## 7. Implied Valuation
For each meaningful multiple, apply the peer 25th percentile, median and 75th percentile to the target's LTM metric and convert to a share price as in Conventions §4 ("Implying value"): the reverse bridge for EV multiples, the yield inversion for FCF yield, shares per Conventions §2. This gives a low, base and high per multiple. Compare each with the latest close.

Name the **primary multiple** for this company and say why (what the market values this business model on, and which multiple is tightest across the peer set). Keep the multiples separate: do not blend them into one range.

If fresh `/dcf` or `/precedent-transactions` sidecars exist, cite their base values in one line each and link the reports. Do not recompute those methods here.

## 8. Premium or Discount: Is It Earned?
- For each multiple, the target's premium or discount to the peer median, today and against its own 8-quarter-end range.
- Test it against the growth, margin and KPI differentials from Steps 5-6. Quantify: how much growth or margin advantage would justify the current premium, and is the company delivering it?
- A company can deserve a premium and still be overvalued if the premium has widened while its growth advantage narrowed. If growth is converging on the peer level, flag the derating risk.
- "Market leader" is already in the price. Say what would sustain or widen the premium from here, with the KPI that would show it.
- Comps say how the stock is priced relative to peers, not whether the peer group is itself mispriced. If the group's median multiple is far from where it has been, say so.

## 9. Save Report and Sidecar
Write `reports/{TICKER}_comps.html` from `../report-template.html` as described in `../design-system.md`, generated by a script from the pulled data.

Report outline:
1. Title "{Company} ({TICKER}) — Comparable Companies Analysis", meta line including the price date, bottom-line block. The call says cheap, fair or expensive against peers and whether the gap is earned; the bullets are the primary multiple against the peer median, the growth or margin differential that should explain it, and the implied price range.
2. **Peer set:** each peer, in-industry or addition, and the one-line reason. Sector-gate outcome, share basis and EBITDA definition stated here.
3. **Comparables table**, sorted by market cap: company, market cap, EV, the multiples from the Step 1 table, LTM revenue growth, operating margin. Then rows for peer median, 25th percentile, 75th percentile and `n`, and the target row set apart with its percentile rank. The table has exactly the multiples computed in Step 5: no column for a multiple that was not computed. **Chart 1:** sorted horizontal bars of the primary multiple, peers in steel blue, the target in gold, a line at the peer median.
4. **Growth against multiple. Chart 2:** scatter of LTM revenue growth (x) against the primary multiple (y), one labelled point per company, median reference lines. With fewer than 5 companies, use paired horizontal bars instead.
5. **Premium or discount:** target versus peer median per multiple, and the 8-quarter-end history table.
6. **Implied valuation:** per multiple, the low, base and high multiple, the target metric, implied EV, implied equity value, implied price and the gap to the current price.
7. **NTM table**, only if consensus was sourced.
8. **Peer operating KPIs** (sparse matrix, footnoted), the Step 8 assessment, expert views if available.
9. **Next steps**, chosen from the findings: for example `/football-field`, `/reverse-dcf` if the premium looks demanding, `/comp-sheet` for a working spreadsheet of this set, `/sotp` if the peers only match one segment.

Write the sidecar `reports/{TICKER}_comps.json` per Conventions §12:
- `peer_set`: every peer with `in_industry` and `reason`. Other skills read the set from here.
- `methods`: one entry per multiple ("Trading comps — EV/EBITDA" and so on) with low, base and high per share, the multiple values behind them, `n`, and `"basis": "minority, LTM"`. Mark the primary multiple.
- `assumptions`: the common `calendar_period`, share basis, EBITDA definition, and the peer median and quartiles of each multiple.

Run the Final Checks in `../design-system.md` before saving. For this skill also assert in the script: every multiple recomputes from the price, bridge and LTM figures shown; statistics exclude the target and NM values and report `n`; every company uses the same LTM window, share basis and EBITDA definition; each implied price foots through the reverse bridge.

Tell the user where the report and sidecar were saved. Highlight where the stock trades relative to peers, whether the premium or discount is earned, the implied range on the primary multiple, and why that multiple is the relevant one.
