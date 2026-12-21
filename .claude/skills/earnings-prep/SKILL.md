---
name: earnings-prep
description: "Pre-earnings preparation note written before a company reports: what to watch, the guidance-implied bar, key debates and questions. Use when asked to prepare for an upcoming earnings release. Don't use for results that are already out (earnings-flash for a quick read, earnings-review for the full analysis), or long-run guidance accuracy (guidance-tracker)."
argument-hint: TICKER
---

Generate a pre-earnings preparation report for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md`, `../design-system.md` (with `../report-template.html`), `../earnings-methods.md` and `../kpi-taxonomy.md`.**

This is the note an analyst reads the night before a print. It has to fit on one page: when the company reports, where the bar is, the three metrics that decide the reaction, what already-reported companies say about this quarter, and a checklist. Everything that supports the page goes in a linked detail section below it.

This skill owns **inbound** read-throughs (what other companies' prints say about this one). It reuses `/guidance-tracker` for the guidance record and the guidance-implied bar (`../earnings-methods.md` Section 9).

## 1. Setup
Run the standard company setup (`../data-access.md` Section 1.2). Define **Q0** = `latest_calendar_quarter` (the last reported quarter) and **Qnext** = the quarter after it, which is the one being prepped. From the prior-reports check note: a `/guidance-tracker` report for Q0, `/read-across` reports for peers, and the last `/earnings-review`.

If `knowledge/{TICKER}/` exists, read `guidance.md`, `supply-chain.md`, `industry.md` and `debates.md`. If an active `thesis.md` exists, the metrics in Step 6 should include the KPIs its pillars are tested on.

**When the company reports.** State the date only if the company has announced it, with the source; otherwise follow `../earnings-methods.md` Section 2 ("not yet announced", with last year's date for the same fiscal quarter as a labelled reference).

## 2. Where the Last Print Left Things
**Display:** Q0 and the three quarters before it, with year-over-year growth. **Pull:** 8 quarters ending at Q0: revenue, gross profit, operating income, net income, diluted EPS, operating cash flow and capex, segment revenue, and the KPIs that lead revenue or that management guides on (`../kpi-taxonomy.md`, or the knowledge-base series map).

Compute the reaction to the Q0 print per `../earnings-methods.md` Sections 2 and 3, and the stock's move from the close after that print to the latest close. A stock up 20% into a print has a different setup from one that has drifted down.

Read the Q0 call transcript in full (`../earnings-methods.md` Section 7). From it and the numbers, write three to five bullets: what came in above or below the guide (benchmark named, per Section 4), the narrative that emerged, and the single most debated metric. This is what everyone on the next call is anchored to.

## 3. Outstanding Guidance for Qnext
The guide for Qnext was given on the Q0 call and is filed under Q0 (`../earnings-methods.md` Section 5.1). Pull every guidance series for that period, and read the guidance section of the Q0 release and the outlook part of the transcript for anything not carried as a series: directional guidance in management's own words, and the stated assumptions (currency, macro, items included or excluded).

Check for an update since the call: list documents filed after the Q0 release with `discover_company_documents` and read any 8-K or press release that revises the outlook.

One table: metric, guide (range or wording), basis, form (range / point / directional), and source document. Directional guidance stays as text (Section 5.2).

## 4. The Bar
For each metric guided for Qnext, establish the three benchmarks in `../earnings-methods.md` Section 4, using those names and nothing else:

- **Guidance**: from Step 3.
- **Guidance-implied bar**: if a `/guidance-tracker` report for Q0 qualifies under the reuse rule (`../data-access.md` Section 7), take the bar and the record behind it from its JSON, and link to the report. If not, build the quarterly pairs for these metrics only (pull 9 quarters of guidance and matched actuals; pair and classify per Section 5), and compute the bar only where Section 4's sample condition is met. Point the reader to `/guidance-tracker {TICKER}` for the full record.
- **Consensus**: only if a source provides it (`../data-access.md` Section 3), named and dated. Otherwise "consensus not available".

**Bar table:** metric, guide range and midpoint, guidance-implied bar (with its required note, or "not computed: {n} pairs"), consensus (or not available), and the record (for example "above the high end in 6 of 8").

## 5. Inbound Read-Throughs
Companies in the same chain that have already reported the same quarter carry direct signal about this print.

**The related set (5 to 8 names).** Competitors from the peer set (`../data-access.md` Section 8.5: reuse the `/comps` set if one exists, otherwise start from `discover_companies(industry_id=...)`), plus suppliers and customers named in `knowledge/{TICKER}/supply-chain.md` or in the company's filings. State why each name is included.

**Who has reported.** Decide from filing dates per `../earnings-methods.md` Section 2, and label the status as that section requires. Names that have not reported are listed as "reports after {TICKER}", with a pointer to `/read-across {TICKER}` for the outbound direction once the print is out.

**For each name that has reported:**
1. If a `/read-across` report for that name and quarter qualifies for reuse, take its stated implication for {TICKER} and link to it.
2. Otherwise pull the two to four metrics that bear on {TICKER} (a supplier's relevant segment revenue and inventory; a competitor's growth and pricing; a customer's capex or demand KPI), and read the relevant part of its release or transcript. If you need to find where it discusses {TICKER}'s product or end market, use one phrase search for that name, within the cap in Section 7 across the whole report.
3. Get all the reported names' price reactions in one batched call (Section 3).

**Each read-through states:** the cited datapoint, what it implies for {TICKER}'s Qnext and for which metric, the direction (positive / negative / neutral), and confidence (High: disclosed relationship. Moderate: inferred from the same end market. Low: circumstantial).

Rank them. The top three go on the page; the rest go in the detail section, grouped as competitors, suppliers and customers.

## 6. Three Metrics to Watch
Choose the three metrics that will decide how the print is read, preferring, in order: metrics where the guide is directional or vague, metrics where the inbound read-throughs conflict, metrics the multiple rides on, and KPIs that lead revenue.

For each: the current level (cited), the bar from Step 4 where one exists, a bullish threshold and a bearish threshold, and why it matters. Thresholds are specific numbers with their meaning ("gross margin above 47% confirms the services mix shift; below 45% says hardware pricing is under pressure"), and each rests on something in this report: the guide range, the bar, the year-ago level or a peer datapoint.

## 7. How the Stock Has Traded on Prints
For the last 8 prints, take release dates from filing dates and compute reactions per `../earnings-methods.md` Sections 2 and 3, in one price range call. Build a table of observations: quarter, result versus the guide (classification from Step 4 or the tracker), and the reaction. Report the mean absolute move with `n`, the largest move each way, and any directional statement only where Section 3's sample rule allows.

Give an options-implied move only if a permitted source provides it, attributed; otherwise write "implied move not sourced". Never back into one.

## 8. What Else Is in Play
From documents filed since the Q0 call and the company's investor-relations newsroom (`../data-access.md` Section 8.6), list three to five developments that could show up in the quarter or on the call, each tagged Positive / Negative / Uncertain and cited: product launches, management changes, a buyback authorization close to exhausted, an announced investor day, a regulatory or tariff change the company has addressed. Include only what a source supports. Do not list speculated announcements.

**Expert calls (optional)**, per `../earnings-methods.md` Section 8: where a recent call bears on Qnext demand, pricing or margins, say whether it points above or below the guide and on which metric, labelled as opinion and cited.

## 9. Save Report
Save to `reports/{TICKER}_earnings_prep_{Qnext}.html` (Qnext as `YYYYQn`) with `<meta name="daloopa-quarter" content="{Qnext}">`, using the `<style>` block from `../report-template.html`. Build tables and charts with a script from the pulled data.

**The page** (everything above the detail section; target one printed page):
1. Title "{Company} ({TICKER}) — Earnings Prep, {fiscal label of Qnext}" and the meta line, including when the company reports.
2. **Bottom-line block.** The call is the setup in one sentence: where the bar is and which way the risk skews, for example "Revenue has to clear about $96.8bn (guidance-implied) rather than the $94.9bn midpoint, and the stock is up 14% since the last print." Three cited supports, and the one metric on the print that would flip the view.
3. **Bar table** (Step 4).
4. **Three metrics to watch** (Step 6), as a table with thresholds.
5. **Top three inbound read-throughs** (Step 5), one line each.
6. **Checklist**: the bullish outcome and the bearish outcome in one sentence each; the stock's move since the last print; the mean absolute reaction with `n` (and the implied move only if sourced); the names that report after this one.
7. A link to the detail section.

**Detail section** (`<h2 id="detail">`):
- Last print recap and key numbers table (Step 2)
- Outstanding guidance table with sources (Step 3), and the pairs behind the bar if they were built here
- **Chart 1, range versus actual**, for the primary guided metric: for each past target quarter a vertical bar from guide low to high (steel blue) and the actual as a dot (green on the favorable side of the range, crimson on the unfavorable side, navy within it); at the right, the Qnext guide with the guidance-implied bar marked in gold when computed
- All inbound read-throughs with peer datapoints and reactions (Step 5)
- Reaction history table (Step 7) and **Chart 2, reactions**: one bar per print, oldest to newest, labelled with the result versus the guide, and a dashed pair at plus and minus the mean absolute move
- What else is in play, and expert views if available (Step 8)
- **Next steps** (`../data-access.md` Section 7): `/earnings-flash {TICKER}` when the print drops, then `/earnings-review` and `/read-across`; add `/guidance-tracker` if the bar was not available from it.

Then the footer. Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved, when the company reports (or that the date is not announced), and the single most important thing to watch.
