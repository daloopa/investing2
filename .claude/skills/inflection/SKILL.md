---
name: inflection
description: "Detect the most significant accelerations and decelerations across a company's P&L, segment and KPI series. Use when asked what is inflecting, turning or changing trend at a company. Don't use for a full quarter analysis (earnings-review), screening many companies (screen), or scoring thesis pillars (thesis-tracker)."
argument-hint: TICKER
---

Detect the biggest financial and operating inflections for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access and citations), `../design-system.md` and `../report-template.html` (report format), `../earnings-methods.md` (Section 11 trend statistics, Section 2 earnings dates, Section 3 price reaction), `../metrics-definitions.md` (pull windows, year-to-date cash flows) and `../kpi-taxonomy.md` (which KPIs to look for).**

An inflection is a change in a series' rate of change that is large relative to that series' own history. This skill finds the few that matter, says whether each is good or bad for the business, and checks whether the stock has moved since the market first saw it. It is the single-company version of `/screen`. A short list is the goal: "nothing notable this quarter" is a valid result.

## 1. Company Setup
Run the standard company setup (`../data-access.md` Section 1.2). In addition:
- If `knowledge/{TICKER}/kpis.md` exists, load its series map. It lists series this skill should not miss and flags KPIs that were redefined: a definition change can look like an inflection and is not one.
- If `knowledge/{TICKER}/thesis.md` exists with `status: active`, note which series its pillars are tested on. An inflection in one of those ranks above an equally scored inflection elsewhere. Ignore a thesis with `status: draft`.

## 2. Build the Eligible Series Set
Eligibility follows `../earnings-methods.md` Section 11: P&L lines, segment and geographic lines, and operating KPIs only. Balance-sheet lines, guidance series and duplicate GAAP / non-GAAP versions of one metric are excluded (keep the version management leads with).

Discover the set:
- P&L: revenue, gross profit, operating income, net income, diluted EPS, and the main expense lines (cost of revenue, R&D, SG&A).
- Segments and geographies: every reported revenue and profit line.
- Operating KPIs: the rows of `../kpi-taxonomy.md` that match each segment's business model, plus the company's own product and metric names. Run this discovery without a period filter (`../data-access.md` Section 8.2), then check coverage in the window.

Do not pull every series Daloopa has. List the eligible set, and for each series record:
- **Type**: growth series (a level: revenue, units, users) or ratio series (a margin, rate or percentage).
- **Polarity**: higher is good, or higher is bad (costs, churn, inventory days, share count).
- **Role**: operating driver (KPI) or financial result, per `../kpi-taxonomy.md`.

## 3. Pull the Data
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from `latest_calendar_quarter` (`../metrics-definitions.md` Section 1), which gives 8 year-over-year growth rates and 7 changes in growth.
- If any cash-flow-statement item is in the set, run the year-to-date check in `../metrics-definitions.md` Section 2 first.
- Process the saved result with a script and carry each value's `id` through (`../data-access.md` Section 8.1).
- **Release dates:** list the results releases for the 12 quarters with `discover_company_documents` and record each filing date (`../earnings-methods.md` Section 2). Step 6 needs them.
- **Prices:** one `get_stock_prices` range covering five trading days before the earliest release date needed through today (`../data-access.md` Section 1.7).

## 4. Score the Changes
Apply `../earnings-methods.md` Section 11 exactly. In summary, with that section governing:
- **Growth series:** year-over-year growth per quarter; the change is the latest growth rate minus the prior quarter's, in percentage points.
- **Ratio series:** the change is the year-over-year change in the ratio, in bps.
- **Exclusions:** drop a series from ranking where the base period is zero or changes sign, or where the series is too small to matter (under 1% of revenue for money series; for unit series state the judgment). List what was dropped and why.
- **Score:** latest change ÷ standard deviation of that series' own prior changes in the window. A series with fewer than five prior changes cannot be scored: list it as "insufficient history".
- **Direction:** "improving" or "deteriorating" follows the polarity tag, not the sign of the change.
- **Sustained or single-quarter:** sustained means the same direction in at least two consecutive quarters.

Sequential (quarter-over-quarter) growth is not used for ranking: seasonality makes it unreliable. Mention it in a deep dive only when the business is not seasonal and it adds something.

## 5. Rank
Two rankings, never merged: growth series (percentage points) and ratio series (bps). In each, list the notable changes (score above the Section 11 default threshold), split into improving and deteriorating. **At most five improving and five deteriorating across both rankings combined.** If fewer are notable, show fewer. If none are, say "none notable" and show the three highest scores for reference, labelled as below the threshold.

Break ties in this order: a series a thesis pillar depends on; an operating driver over a financial result (drivers that inflect ahead of the financials are the most valuable finds); a sustained move over a single-quarter one.

For each ranked series record: latest value (cited), current and prior rate, the raw change, the score, type, polarity, role, and sustained or single-quarter.

## 6. Has the Stock Moved?
For each ranked inflection, find the quarter in which the change first appeared, take that quarter's release date `D` from Step 3, and compute the stock's move from `close(D−1)` to the latest close (`../earnings-methods.md` Sections 3 and 11). Label it "(calc.)". Do not compare quarter-end closes with that quarter's fundamentals: the market learned the numbers weeks later.

Also show the two-day reaction to the latest release, by the Section 3 convention. Prices are adjusted; returns are unaffected.

## 7. Explain the Top Inflections
For up to five ranked inflections (the highest scores, at least one deteriorating if any ranked):
- Read the latest earnings call transcript in full, once, by the method in `../earnings-methods.md` Section 7, and take from it what management said about each of these series. Use the capped fallback searches there only for a specific phrase the transcript does not cover.
- State what is driving the change, and whether it agrees with or contradicts management's guidance and commentary.
- Check for the causes that make a change look like an inflection when it is not: an acquisition or divestiture, a 53-week period, currency, an easy or hard comparison in the year-ago quarter, a one-time item, a redefined KPI. If one applies, say so and say what the change is without it.
- Judge durability. For an improvement: will it persist when the comparison normalizes, and is it organic or from pull-forward and price? For a deterioration: structural or temporary, and is the company investing through it or cutting to protect margins?

This skill does not use expert calls (`../earnings-methods.md` Section 8).

## 8. Synthesize
- Is the business accelerating or decelerating where it matters most?
- Divergences: revenue improving while margins deteriorate, a driver turning before the financial line it feeds, one segment masking another.
- Price: where fundamentals inflected and the stock has not moved since the release that showed it (or moved the other way), say so. Where the stock has moved with the change, say the market has seen it.

## 9. Save Report
Save to `reports/{TICKER}_inflection_{YYYYQn}.html`, where `{YYYYQn}` is `latest_calendar_quarter`, with the quarter tag in the `<head>` (`../earnings-methods.md` Section 10). Write the HTML from `../report-template.html` per `../design-system.md`. Use fiscal period labels.

Report outline:
1. **Title and meta line**: "{Company} ({TICKER}) — Inflection Analysis", date, price and its date.
2. **Bottom-line block**: the call is one sentence a PM would act on (is the business accelerating or decelerating where it matters, and has the stock reflected it); the three bullets are the inflections it rests on, each with its cited value, change and score; the flip line names the reading next quarter that would show the change was a comparison effect.
3. **Ranked inflections**: two tables, growth series and ratio series. Columns: metric, direction (improving / deteriorating), latest value, current rate, prior rate, change (pts or bps), score, sustained or single-quarter, driver or result. If nothing is notable, say so here.
4. **Deep dives**: one sub-section per explained inflection, each with its chart and the Step 7 explanation.
5. **Trend grid**: one row per ranked series and each deep-dive series, columns the 8 displayed quarters, cells showing year-over-year growth (or the ratio level for ratio series), shaded green where the change from the prior quarter is favorable by polarity and crimson where unfavorable. Shaded table cells, not SVG.
6. **Fundamentals vs. price**: per ranked inflection, the release date that first showed it, the close before that release, the latest close, and the move since. One commentary block.
7. **Not ranked**: series excluded in Step 4 and series with insufficient history, with the reason.
8. **Next steps**, then the footer.

**Charts.** One trend chart per deep dive, at most five, each an inline SVG in `<figure class="chart">` on `viewBox="0 0 720 200"`, built by script under the rules in `../design-system.md` (Charts in HTML Reports):
- Growth series: bars for the level in each of the 8 displayed quarters, the latest bar in gold, and a line for year-over-year growth on a labelled second axis.
- Ratio series: a line for the level, with the year-over-year change in bps labelled at each point.
- Every plotted value appears in the trend grid or a ranking table.

**Next steps.** Choose 2-3 from `../data-access.md` Section 7 by what was found: `/screen` to run the same test across peers; `/reverse-dcf` when the question is whether the price already reflects the change; `/earnings-review` or `/unit-economics` to explain a driver; `/forensic` or `/working-capital` when an improvement looks too good to be organic; `/thesis-tracker` when the inflecting series is a thesis pillar.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved. Then give the two or three most notable inflections with the number and score behind each, whether each looks durable, and whether the stock has moved since the release that first showed it. If nothing cleared the threshold, say that plainly.
