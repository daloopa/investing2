---
name: football-field
description: "Football field valuation summary that combines DCF, trading comps, precedent transactions, SOTP, LBO and the trading range into one chart of value ranges. Use when asked for a valuation summary across methods or a football field chart. Don't use for a single valuation method (dcf, comps, precedent-transactions, sotp or lbo), or scenario cases (bull-bear)."
argument-hint: TICKER
---

Build a football field valuation summary for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below) and `../metrics-definitions.md` (pull windows).**

A football field puts every valuation method on one per-share axis, so the reader sees where the methods agree, where they disagree, and where the current price sits. This skill has **no valuation method of its own**. Each bar is produced by the skill that owns the method, on the definitions in `../valuation-conventions.md` ("Conventions"), so a bar means the same thing whether it was read from an existing output or computed during this run.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

Apply the sector gate (Conventions §1). It decides which bars exist:

| Company type | Bars |
|---|---|
| Standard | DCF; trading comps (EV/EBITDA, P/E, EV/Sales); precedent transactions; SOTP if multi-segment; LBO; references |
| Banks, insurers, balance-sheet financials | Excess-return valuation (from `/dcf`); trading comps (P/E, P/TBV); precedent transactions on P/TBV and P/E; references. No EV-based bar and no LBO. |
| Loss-making with revenue | DCF (with its stated reliance on the path to margin); trading comps on EV/Sales; precedents on EV/Sales; references |
| REITs, pre-revenue | Trading comps as the gate allows, and references. Say which bars are absent and why. |

## 2. Market Data and Baseline
- Latest close, and one year of daily prices in a single range call, per `../data-access.md` Section 1.7. The **52-week high and low are on a closing basis** (Conventions §5), computed by script.
- **Baseline financials. Display: 8 quarters. Pull: 12 quarters.** Revenue, operating income, D&A, EBITDA, net income, diluted EPS, levered FCF, the EV bridge items and share-count inputs (Conventions §2-3, `../metrics-definitions.md`). This is the table that shows what the multiples are applied to; it also supplies the current share count and bridge used in Step 4.
- Segment revenue and segment profit, to decide whether SOTP applies.

## 3. Collect One Bar Set per Method
For each method the gate allows, in this order of preference:

**(a) Read the owner's sidecar.** If `reports/{TICKER}_{skill}.json` exists and is reusable (Conventions §12, `../data-access.md` Section 7), take its `methods` entries: low, base and high per share, the basis, and the key assumptions. Record "read from /{skill}, generated {date}".

**(b) Otherwise compute it by the owner's method.** Open the owning skill's `SKILL.md` and follow its calculation steps exactly, skipping its report and writing only the numbers this skill needs. Record "computed in this run by the /{skill} method".

| Method | Owner | Sidecar | Calculation steps to follow when computing | Bars and their low / base / high |
|---|---|---|---|---|
| DCF | `/dcf` | `_dcf.json` | `../dcf/SKILL.md` Steps 2-8; the top-down revenue path (its Step 5b) is acceptable here | One bar: the low, base and high defined in its Step 7 |
| Trading comps | `/comps` | `_comps.json` | `../comps/SKILL.md` Steps 2-5 and 7 | One bar per multiple (EV/EBITDA, P/E, EV/Sales, or the gate's substitutes): peer 25th percentile, median, 75th percentile applied to the target |
| Precedent transactions | `/precedent-transactions` | `_precedent_transactions.json` | `../precedent-transactions/SKILL.md` Steps 2-5 and 7 | One bar on the primary multiple. Requires at least 3 usable deals. |
| SOTP | `/sotp` | `_sotp.json` | `../sotp/SKILL.md` Steps 1-6 | One bar. Only if the company has two or more segments with segment profit. |
| LBO | `/lbo` | `_lbo.json` | `../lbo/SKILL.md`, its purchase-price through returns steps and its LBO floor step | One bar: the price a sponsor can pay at the 25% and 20% IRR hurdles (Conventions §10), base at the midpoint |

A method is **omitted**, with the reason stated in the report, when the gate excludes it, when its own skill would stop (single segment for SOTP, fewer than 3 usable deals for precedents, an LBO that fails the leverage tests at any price), or when its inputs cannot be sourced. Never draw a bar from estimated or unsourced inputs.

**Reference bars** (not valuations):
- **52-week trading range**, closing basis.
- **Analyst price targets**, only if a consensus source provides low, mean and high (`../data-access.md` Section 3). Otherwise omit the bar and say "consensus price targets not available". Never assemble a range from individual targets.

## 4. Put the Bars on One Basis
Before drawing anything, check each bar against this run's price date, diluted share count and bridge (Conventions §12):
- **Share count differs by more than 1%** from this run's: restate the bar's per-share values as `value × sidecar shares ÷ current shares`, and note it.
- **Bridge items differ** (a different debt, cash, securities, preferred or minority figure): the bar is not comparable. Recompute it by route (b), or exclude it and say why.
- **Price in the sidecar is stale:** the valuation values are kept (they do not depend on the price, except through the share count above); the current-price line always uses the latest close.
- **Sidecar lists a deviation** from the conventions: carry the deviation into the bar's label.

Label every bar with its basis:
- **Minority, intrinsic:** DCF, SOTP
- **Minority, market-relative:** trading comps
- **Control:** precedent transactions, LBO. These include a takeover premium or a buyer's return requirement and are what the company might fetch in a transaction, not what a share should trade at.
- **Reference:** 52-week range, analyst targets

## 5. Build the Chart
One inline SVG range chart, following "Charts in HTML Reports" in `../design-system.md` (720-wide viewBox; taller than 200 when there are more than 6 bars), with geometry computed by script:
- **Axis:** per-share price, from 0.9 × the lowest low to 1.1 × the highest high, on clean tick values.
- **Bars, top to bottom, grouped by basis:** 52-week range; analyst targets; trading comps (one per multiple); DCF; SOTP; then, under a divider labelled "control values", precedent transactions and LBO.
- **Colors:** reference bars in dark gray, market-relative in steel blue, intrinsic in navy, control values in steel blue with a navy outline. A gold tick at each bar's base value. Low and high labelled at the bar ends, the method name at the left.
- A vertical dashed crimson line at the latest close, labelled with the price and date.

## 6. Read the Chart
Do not compute a composite or average across methods. An average of bars on different bases, with comps counted once per multiple, is not a valuation.

Instead report:
- **Where the minority-basis bars overlap**, as a price range, and how many of them cover it. If they do not overlap, say so.
- **Where the current price sits** against that range: below, inside or above, and by how much against the nearest edge.
- **Which method is the outlier and why**, in terms of the assumption behind it (for example: the DCF assumes margin expansion that peer multiples do not credit).
- **The control values separately:** the gap between them and the current price is takeout optionality, relevant only if a buyer is plausible. Say whether one is.
- **A judgment:** expensive, fair or cheap; or that the methods disagree too much to say, naming the single assumption that decides it.

Challenge the picture:
- A wide bar is not a margin of safety. A DCF spanning $80-$240 does not constrain the answer.
- Comps say how the stock is priced against peers, not whether the peer group is mispriced.
- If every bar sits below the price, say the stock is expensive on every measure. If every bar sits above, check the LTM figures for a one-time benefit before calling it cheap.

## 7. Save Report and Sidecar
Write `reports/{TICKER}_football_field.html` from `../report-template.html` as described in `../design-system.md`, generated by a script.

Report outline:
1. Title "{Company} ({TICKER}) — Valuation Summary (Football Field)", meta line, bottom-line block. The call is the Step 6 judgment; the bullets are the overlap range, the price's position against it, and the outlier method with its deciding assumption.
2. **Football field chart**, with one commentary block.
3. **Ranges by method:** method, basis, low, base, high, base versus current price, the key assumption, and the provenance ("read from /{skill}, {date}" or "computed in this run"), including any restatement from Step 4. Below it, the omitted methods with reasons.
4. **Baseline (8 quarters plus LTM):** revenue, EBITDA, net income, diluted EPS, levered FCF, and the current bridge items and diluted shares. **Chart 2:** quarterly revenue bars with EBITDA margin as a line.
5. **Method detail**, one short section per bar that was computed in this run: the inputs a reader needs to check it (WACC and growth path for the DCF; the peer table for comps; the deal table for precedents; the segment table for SOTP; sources and uses and returns for the LBO). For bars read from a sidecar, link to the owner's report instead.
6. **Reading the chart:** the Step 6 analysis, then key assumptions and risks, one line per bar on what it depends on most.
7. **Next steps**, chosen from the findings: the full version of whichever method is the outlier or was computed here, `/reverse-dcf` if the price sits above every bar, `/buyer-universe` if the control values are far above the price.

Write the sidecar `reports/{TICKER}_football_field.json` per Conventions §12: this run's price, shares and bridge, and under `methods` every bar drawn, each with its basis and a `"provenance"` field. `/research-note` and `/ib-deck` read the valuation summary from this file.

Run the Final Checks in `../design-system.md` before saving. For this skill also confirm: every bar's values match its source (sidecar or this run's calculation) after any restatement; every bar states its basis and provenance; the 52-week range is on closing prices; no composite or blended figure appears anywhere in the report.

Tell the user where the report and sidecar were saved. Summarize where the minority-basis methods agree, where the current price sits against that range, which method is the outlier and why, and which bars were read, computed or omitted. Give a clear read: if the stock is above every bar, say it is expensive; if the methods disagree widely, say the valuation is uncertain and name the assumption that decides it.
