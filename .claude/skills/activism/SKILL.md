---
name: activism
description: "Activist vulnerability assessment with Daloopa data: performance gaps versus peers, the likely activist playbook, and defense analysis. Use when asked whether a public company is an activist target or how it would defend against a campaign. Don't use for acquirer screens (buyer-universe), general capital return analysis (capital-allocation), or questions about activism in general."
argument-hint: TICKER
---

Assess activist vulnerability for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access, citations, reuse, prices), `../design-system.md` and `../report-template.html` (report format), `../valuation-conventions.md` (share count, EV bridge, multiples, total shareholder return, peer set, deal defaults), `../metrics-definitions.md` (EBITDA, net debt, leverage, ROIC, pull windows, reading filings) and `../kpi-taxonomy.md` (operating KPIs by business model).**

This skill serves two readers with one analysis. A banker preparing a board for a possible campaign needs to know where the company is exposed and how to answer. An investor looking for activist-style ideas needs to know where value is trapped and what unlocking it is worth per share. Both need the gaps between this company and its peers, priced per share.

Share count, the EV bridge, multiples, total shareholder return, net debt, leverage and ROIC are defined in the reference files. This skill does not restate them. It summarizes several analyses other skills own (`../data-access.md` Section 7): buybacks and M&A (`/capital-allocation`), sum of the parts (`/sotp`), the debt stack (`/credit`), the peer set (`/comps`). Take those from a fresh output where one exists and otherwise keep them to the few numbers listed below.

## 1. Setup, Gate and Feasibility
Run the standard company setup (`../data-access.md` Section 1.2). Check `reports/` for sidecars or reports from `/comps`, `/capital-allocation`, `/sotp` and `/credit` that pass the reuse rule.

**Sector gate** (`../valuation-conventions.md` Section 1). For a bank, insurer or other balance-sheet financial, EBITDA margins, ROIC and leverage capacity are not meaningful: run only returns, valuation on P/E and P/TBV, and governance, and say at the top of the report which sections were dropped and why.

**Governance and feasibility, read first.** List the latest proxy statement (DEF 14A) with `discover_company_documents` and read it with `get_document_content` (`../metrics-definitions.md` Section 7). Record, each with its source:
- Controlling holder or dual-class structure
- Board: size, average tenure, directors serving more than 10 years, classified or annual election, combined or separate chair and CEO
- Shareholder rights: special meeting, written consent, supermajority provisions, rights plan
- Pay: CEO pay against shareholder return, last say-on-pay result, the metrics in the incentive plan
- Ownership: insiders, largest holders, any activist already on the register
- The peer group the company names for pay or performance
- CEO start date

If Daloopa does not carry the proxy, write "not sourced" in each of those cells. Do not fill governance facts from memory. A prior campaign, settlement or cooperation agreement is recorded only from an 8-K or a Tier-1 source.

A controlling holder or dual-class structure makes a campaign largely impractical. If either exists, say so in the bottom line: it caps the rating at low (Step 8).

## 2. Peer Set
Use the `/comps` peer set from its sidecar if one was found. Otherwise build it by the method in `../valuation-conventions.md` Section 9: five to eight peers from the target's `industry_id` list, with labelled out-of-industry additions. Add any company from the proxy's own peer group that is a genuine competitor: an activist will use the company's chosen peers against it. State the set and the reason for each name. Identify the **best-in-class peer** on operating margin and on ROIC.

## 3. Data Pull
**Target. Display:** LTM, plus multiples at the last 12 quarter-ends. **Pull:** 16 quarters, which covers the multiple history and three-year growth (`../metrics-definitions.md` Section 1). Check for year-to-date cash flows (Section 2 of that file).

**Peers. Pull:** the latest four calendar quarters and the four ending three years earlier. Start with `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals`, then pull per peer whatever the common set lacks.

Series for all: revenue, gross profit, SG&A, R&D, operating income, D&A, income tax and pre-tax income, net income, diluted EPS, operating cash flow, capex, total debt including finance leases, cash, marketable securities, total equity, non-controlling interests, preferred stock, shares. For the target add: dividends, repurchases, cash paid for acquisitions, goodwill and impairments, segment revenue and operating income, and the two or three KPIs from the company's row in `../kpi-taxonomy.md` that explain its margin.

**Prices.** One batched `get_stock_prices` range covering five years plus a month, for the target and all peers. Take closes at today, each quarter-end needed, and 1, 3 and 5 years ago, using a window around each date (`../data-access.md` Section 1.7). Check the window for splits before combining prices with share counts or EPS (`../valuation-conventions.md` Section 5).

Use calendar-period labels in every cross-company table.

## 4. Shareholder Returns
Total shareholder return per `../valuation-conventions.md` Section 5: the ratio of adjusted closes, with no dividend add-back, since the adjusted series already includes dividends.

- TSR over 1, 3 and 5 years for the target and each peer, and the peer median.
- The target's rank in the set and its gap to the peer median in percentage points, per window.
- TSR since the CEO's start date, if that date was sourced in Step 1.
- An index comparison only if a total-return index series is available from a named source (`../data-access.md` Section 2). A price-only index is not comparable: leave it out.

Underperformance against peers in all three windows is the strongest single sign that a campaign would gain support.

## 5. Valuation Discount
Multiples per `../valuation-conventions.md` Section 4, including the not-meaningful rules and `n` beside each statistic: EV/EBITDA, EV/Sales, P/E, FCF yield.

- Target against peer median, as a percentage discount or premium, per multiple.
- Target against its own history: EV/EBITDA and P/E at each of the last 12 quarter-ends; current against its own median, with the number of observations.
- Value of closing the gap to the peer median, per share: for an EV multiple, `(peer median − target multiple) × target LTM metric ÷ diluted shares`; for P/E, `(peer median − target P/E) × LTM diluted EPS`.
- Whether the discount is explained by lower growth or margins. Set the target's growth and operating margin beside the peers' and say which it is. Only an unexplained discount counts toward the score.

## 6. Operating Gap and Balance Sheet Capacity
All on an LTM basis, per `../metrics-definitions.md` Section 4.

**Operating gap.** For the target and each peer: gross margin, SG&A and R&D as a percentage of revenue, operating margin, ROIC, three-year revenue growth.
- Margin gap = peer operating margin − target operating margin, against the peer median and against the best-in-class peer, in basis points.
- EBIT opportunity = margin gap × target LTM revenue.
- Value per share = EBIT opportunity × target's current EV/EBIT ÷ diluted shares. Show it at full and at half closure against the peer median. Full closure is rarely achievable: say which structural differences (mix, scale, geography) explain part of the gap.
- Where the gap sits: gross margin, SG&A or R&D. If segment margins are disclosed, check whether one segment accounts for it.

**Balance sheet capacity.**
- The company's net leverage against the peer median.
- Excess capacity = (reference leverage − the company's net leverage) × the company's LTM EBITDA, where reference leverage is the lower of the peer median and the strategic leverage ceiling in `../valuation-conventions.md` Section 10. For a net-cash company also show net cash as a percentage of market cap.
- As a buyback: shares retired = excess capacity ÷ current price; EPS accretion = `(LTM net income − excess capacity × pre-tax cost of debt × (1 − t)) ÷ (diluted shares − shares retired)` against LTM diluted EPS.
- Constraints, in one or two lines: cyclicality, rating commitments, pension obligations. Take the debt detail from a fresh `/credit` output if one exists.

## 7. Capital Allocation and Portfolio
A short summary. The full versions belong to `/capital-allocation` and `/sotp`: reuse their figures if fresh, and otherwise report only these:
- **Buybacks:** dollars repurchased over the 16 quarters and the change in period-end shares. Average price paid only from the filing's repurchase table or a fresh `/capital-allocation` output, never inferred.
- **M&A:** cumulative cash paid for acquisitions over the window against the change in LTM operating income; goodwill impairments taken.
- **Reinvestment:** capex and R&D intensity against peers, beside the ROIC trend. Spending more for lower returns is the activist's argument.
- **Portfolio:** segment revenue, margin and growth. Name any segment whose growth, margin or returns differ sharply from the rest. If there are two or more distinct businesses, state the break-up case in two or three sentences and point to `/sotp`. Do not build a sum of the parts here.
- Assets management itself has called non-core, only where the filings read in Step 1 or the latest 10-K say so.

**Expert calls (optional):** call `get_expert_call_transcripts(company_id)` (`../data-access.md` Sections 1.8 and 8.4). Skip if unavailable. Otherwise use former-employee views on cost structure, underinvestment and non-core businesses, labelled as opinion and cited.

## 8. Playbook, Defense and Score
**The playbook.** Choose the two to four demands the evidence supports, from: a cost programme to close the margin gap, a leveraged buyback, a sale or spin of a segment, a sale of the company, a halt to M&A, board or management change. For each:
- The argument in one or two sentences, in the terms an activist letter would use.
- The supporting numbers, cited.
- Value per share (calc.), with the assumption that drives it. A sale of the company uses the default control premium in `../valuation-conventions.md` Section 10, labelled.
- **The company's best honest rebuttal**, and whether it holds: structural reasons for the gap, investments under way, actions already announced, the risk in the demand itself.

Per-share values overlap: a cost programme raises the EBITDA a re-rating is applied to. Show a combined figure that avoids double counting, say how overlap was handled, and compare it with the current price. List the pre-emptive steps that would most reduce exposure.

**Vulnerability score.** Score each criterion 0 (not exposed), 1 (partly) or 2 (exposed). The tests for a 2 are default thresholds, labelled as such in the report:

| Criterion | Score 2 when |
|---|---|
| Shareholder return | Below the peer median over 1, 3 and 5 years |
| Valuation | More than a 20% discount to peer median EV/EBITDA, unexplained by growth or margins |
| Margin gap | Operating margin more than 300bps below the peer median |
| ROIC | Below the peer median and declining |
| Balance sheet | Net leverage more than 1.0x below the peer median, or net cash above 10% of market cap |
| Capital allocation | Acquisition spend with impairments or no operating-income growth to show for it |
| Portfolio | A separable segment with a clearly different profile |
| Governance | Long-tenured or classified board, pay out of line with returns, weak say-on-pay |
| Feasibility | No controlling holder or dual class, and rights that allow a contest |

A criterion whose facts are "not sourced" scores 0 and is marked as unscored, and the total is shown out of the points that could be scored. Out of 18: 0-5 low, 6-10 moderate, 11-14 high, 15-18 very high; scale the bands if fewer points were scorable. A controlling holder or dual-class structure caps the rating at low whatever the total. For a financial, score only the criteria that were run.

## 9. Save Report
Write `reports/{TICKER}_activism.html` with a script, using the `<style>` block from `../report-template.html` and the rules in `../design-system.md`. Keep the report to what drives the score and the playbook. Sections, in order:

1. Title; meta line with the date and the close and its date.
2. **Bottom-line block:** how exposed the company is and the one line of attack that matters; three cited supports (the return gap, the margin gap priced per share, the score); what would change the view. A controlling holder or dual class is stated here.
3. **Vulnerability score:** the criterion table with score and evidence, and the rating.
4. **Shareholder returns:** target, each peer and the peer median over the three windows; the target's rank. Chart 1: sorted horizontal bars of three-year TSR, target in gold.
5. **Valuation discount:** the peer multiples table with medians and `n`; the target's own-history range; value per share of closing the gap.
6. **Operating gap:** the peer margin and ROIC table; the gap-closure table (peer median, best-in-class, half closure). Chart 2: sorted horizontal bars of operating margin, target in gold, peer median marked.
7. **Balance sheet capacity:** leverage against peers, excess capacity, buyback accretion.
8. **Capital allocation and portfolio:** the Step 7 summary, with links to the owning skills' reports where reused.
9. **Playbook and defense:** one prose table (`class="text"`) with demand, argument, value per share, rebuttal, and whether the rebuttal holds; the combined value with overlap explained; pre-emptive steps. Chart 3: waterfall from the current price through each demand's value, net of overlap, to the combined value.
10. **Governance:** the fact table from Step 1 with a source column, "not sourced" where unavailable.
11. **Data gaps and assumptions:** defaults used, sections dropped by the sector gate, expert-call sources if used.
12. **Next steps**, chosen from the findings (`../data-access.md` Section 7): for example `/sotp` if the playbook includes a break-up, `/buyer-universe` if it includes a sale, `/capital-allocation` for the full buyback and M&A record.

Run the Final Checks in `../design-system.md` before saving. The script must assert that each per-share value recomputes from the tabled inputs and that the score total equals the sum of its lines.

Tell the user where the report was saved. Summarize: the vulnerability rating, the line of attack that would do the most damage, the value per share an activist could credibly claim, and the defense that holds up best. Take a side. If the margin gap is structural and the company is well run, say the activist case is weak. If the company has trailed its peers for five years and the board has not changed, say it is exposed and the defense is thin.
