---
name: guidance-tracker
description: "Track management guidance against actual results over time and derive the bar that current guidance implies. Use when asked how accurate or conservative a company's guidance has been, or what guidance implies for the coming quarter. Don't use for a full quarter analysis (earnings-review), changes in management language (call-diff), or scoring an investment thesis (thesis-tracker)."
argument-hint: TICKER
---

Track management guidance accuracy for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md`, `../design-system.md` (with `../report-template.html`), `../earnings-methods.md` and `../kpi-taxonomy.md`.**

This skill owns two things (`../earnings-methods.md` Section 9): the history of guidance versus actual results, and the **guidance-implied bar** for the next print. `/earnings-prep` and `/earnings-review` reuse its output. The pairing, classification and sample-size rules are all in `../earnings-methods.md` Section 5; this file says how to apply them, not what they are.

## 1. Setup
Run the standard company setup (`../data-access.md` Section 1.2). In addition:
- Establish the fiscal calendar from the first datapoint pulled. Every pairing rule is in fiscal terms.
- If `knowledge/{TICKER}/guidance.md` exists, read it for what management guides and on what cadence, and use `kpis.md` as the series map.

Call the latest reported quarter **Q0** (`latest_calendar_quarter`).

## 2. Discover What Is Guided
Run `discover_company_series` without a period filter (`../data-access.md` Section 8.2) for guidance series: "guidance", "outlook", "target", plus the KPI names this business model guides on (`../kpi-taxonomy.md`). Guided KPIs (net adds, deliveries, same-store sales, bookings) are often more informative than guided financials, so look for them explicitly.

For every guidance series found, record four attributes before pulling anything:

| Attribute | Values |
|---|---|
| Target | Quarterly (next quarter) or annual (fiscal year) |
| Form | Range (low / high), point, or directional text |
| Basis | GAAP, a named non-GAAP definition, constant currency, ex-items |
| Polarity | Higher is favorable, or lower is favorable |

Then find the actual series **on the same basis** for each. If none exists, the metric is listed in the report as "excluded: basis mismatch" and goes no further.

## 3. Pull
**Display:** up to 12 quarterly pairs and the last three fiscal years of annual guidance. **Pull:** 13 quarters ending at Q0, for every guidance series and its matched actual. The extra quarter at the start is needed because a guide is filed under the quarter in which it was given.

## 4. Build the Tracker
Apply `../earnings-methods.md` Section 5 to every series:

- **Quarterly pairs** (5.1, 5.2). One row per pair: the quarter the guide was given, the quarter it targets, the range and midpoint, the actual, the classification against the range (translated to BEAT / IN-LINE / MISS by polarity), and the midpoint surprise in the unit Section 5.2 specifies.
- **Annual records** (5.3). One record per fiscal year: the initial guide, each revision with the quarter it was made and whether it was a raise, cut or maintain, and the actual. Never pooled with quarterly pairs.
- **Directional guidance** (5.2). Its own table: the wording, the actual, and whether the actual was consistent with it. No statistics.
- **Excluded pairs**, each with its reason.

Before going further, re-check every row: no guide is ever compared with the actual for the quarter in which it was given.

## 5. Statistics and the Guidance-Implied Bar
Compute, per metric and separately for quarterly pairs and annual records, what `../earnings-methods.md` Section 5.4 allows at the sample size available: beat rate with `n`, median and mean midpoint surprise, and how often the actual landed above, within and below the range. Where the record is shorter than the Section 5.4 threshold, show the table and say the record is too short to characterize.

Then look at how the pattern is moving: compare the midpoint surprise in the latest four pairs with the four before (only when both halves exist), and note whether ranges are being set wider or tighter.

**Guidance-implied bar.** For each metric with an outstanding guide for the next quarter, compute the bar exactly as `../earnings-methods.md` Section 4 defines it and only when its sample condition is met. Every appearance carries the required note that it is derived from the company's guidance history and is not Street expectations. Where the condition is not met, write "not computed: {n} valid pairs".

## 6. How the Stock Has Reacted
Take each print's release date from filing dates and compute the reaction per `../earnings-methods.md` Sections 2 and 3, pulling the whole history in one price range call.

Build one table of observations, one row per print: the result versus the guide for that quarter (classification), what happened that day to any guide for a period that already had one (raise / cut / maintain, per Section 5.2; a new next-quarter guide is "introduced"), and the reaction. Report the mean absolute move with `n`. Make a directional statement ("the stock falls on beats") or a bucket average only where Section 3's sample rule allows it; otherwise let the table stand on its own.

## 7. Credibility Assessment
State what the record shows, within what the sample supports:
- **A consistent beat by a similar margin** means the guide is a floor, not a forecast. Say so: a high beat rate is not in itself bullish, and it can mask deceleration. The guidance-implied bar is then the number to anchor on.
- **A shrinking cushion** is the early warning that the pattern may break.
- **Cuts and misses**: did management acknowledge them plainly, or move the conversation to adjusted metrics?
- **Annual guides**: does the initial guide tend to be raised through the year, and by how much relative to the beats already banked? Use the implied-remainder reading in `../earnings-methods.md` Section 6 for the current fiscal year.

## 8. What Changed in the Guidance Itself
Read the guidance section of the Q0 results release and the prior quarter's, and the outlook portion of the Q0 call transcript, following `../earnings-methods.md` Section 7. Record:
- Metrics added to or dropped from guidance, a quarterly guide that became annual-only, guidance withdrawn or reinstated
- The stated assumptions behind the current guide (currency, macro, items included or excluded)
- One or two direct quotes where the wording is the evidence, cited

Use searches only to date a change that happened in an earlier quarter (for example the phrase "no longer providing"), within the cap in Section 7. `/call-diff` owns the broader language comparison: note a wording change here only when it bears on credibility, and point to it otherwise.

**Expert calls (optional)**, per `../earnings-methods.md` Section 8: one short section on how forecasts are built internally and whether the current guide looks achievable, each view labelled as opinion and cited. Never an input to the tracker.

## 9. Save Report
Save to `reports/{TICKER}_guidance_tracker_{Q0}.html` (Q0 as `YYYYQn`) with `<meta name="daloopa-quarter" content="{Q0}">`, using the `<style>` block from `../report-template.html`. Build the tables and charts with a script from the pulled data (`../data-access.md` Section 8.1).

Also save `reports/{TICKER}_guidance_tracker_{Q0}.json`: the quarter, every pair and annual record with its classification, the statistics with `n`, and the guidance-implied bar per metric. Other skills reuse this file under `../data-access.md` Section 7.

Report contents, in order:
1. Title "{Company} ({TICKER}) — Guidance Tracker, through {fiscal label of Q0}" and the meta line.
2. **Bottom-line block.** The call is the credibility verdict and what it means for the next print, for example: "Guidance is a floor: revenue has finished above the high end of the range in 8 of 10 quarters, so the bar for next quarter is about $97.1bn (guidance-implied), not the $94.9bn midpoint." Three cited supports and what would change the view (for example, two consecutive quarters inside the range).
3. **Quarterly tracker table**, grouped by metric, in fiscal labels. Columns: guide given in, target quarter, range, midpoint, actual, classification, midpoint surprise.
4. **Chart 1, range versus actual**, for the primary guided metric (revenue unless the company guides something else): for each target quarter a vertical bar from guide low to guide high (steel blue; a tick for a point guide) and the actual as a dot (green on the favorable side of the range, crimson on the unfavorable side, navy within it). The outstanding guide sits at the right with no dot, and the guidance-implied bar is marked in gold when it was computed.
5. **Chart 2, midpoint surprise over time**, for the same metric: one bar per target quarter, with a dashed line at the median. This shows whether the cushion is stable, growing or shrinking.
6. **Statistics table** per metric, each rate with its `n`, and the guidance-implied bar table with its note.
7. **Annual guidance records**: one row per fiscal year with the revision path, and the implied remainder for the current year.
8. Directional guidance table and excluded pairs.
9. **Price reaction table** (Step 6) with the convention stated.
10. Credibility assessment (Step 7) and guidance changes with quotes (Step 8). Expert views only if calls were available.
11. **Next steps**, chosen from the findings (`../data-access.md` Section 7): for example `/earnings-prep` if a print is coming, `/call-diff` if the wording changed, `/read-across` if the latest guide moved, `/forensic` if beats lean on adjusted metrics.
12. Footer.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved. Give the verdict in two or three sentences: whether guidance is informative, what the record supports saying at its sample size, and the number an investor should anchor on for the next print.
