# Earnings Methods

Shared rules for every skill that works with a reported quarter, guidance, an earnings date or a price reaction: `/earnings-flash`, `/earnings-prep`, `/earnings-review`, `/guidance-tracker`, `/call-diff`, `/read-across`, `/inflection`, `/screen`, `/thesis-tracker`, `/expert-synthesis`. Each rule is stated once here. A skill cites the section and states only what it does differently.

Tool signatures, citation rules, price-pull mechanics and search mechanics are in `data-access.md`. Number formats are in `design-system.md`.

## 1. Ingestion Gate: Is the Quarter in Daloopa Yet?

Run this before any analysis of a "just reported" quarter.

1. Take `latest_calendar_quarter` from `discover_companies`. Call it the **fundamentals quarter**.
2. List filings with `discover_company_documents` for that quarter and the one after it. Look for a results release (earnings press release, results 8-K, or equivalent) and note its filing date and the period it covers.
3. Decide:

| Situation | Action |
|---|---|
| The newest results release covers the fundamentals quarter | Proceed normally. |
| A results release exists for a quarter later than the fundamentals quarter | The print is filed but not yet ingested. Read the release with `get_document_content`, take figures from it, and label every one "(per filing)" with the document citation. Say at the top of the report that structured data is pending. |
| No release exists for the quarter the user asked about | Stop. Tell the user the quarter is not yet available and give the latest quarter that is. |

Never present the prior quarter as the new print. If the user names a quarter, analyze that quarter or stop.

## 2. Earnings Dates

- **Past dates** come from the filing date of the results release in `discover_company_documents`. Never estimate a date as quarter-end plus a number of days.
- **Next date**: give it only if the company has announced it, with the source. Otherwise write "not yet announced". If a rough expectation helps the reader, give last year's date for the same fiscal quarter, labelled as such.
- **"Has X reported yet?"** is answered from filing dates, not from comparing `latest_calendar_quarter` values across companies. Label the answer "per Daloopa coverage as of {date}".
- **Release timing** (before open or after close) is stated only when the release or call transcript shows it. Section 3 does not depend on it.

## 3. Price Reaction

**Convention (state it in the report):** reaction = `close(D+1) / close(D−1) − 1`, where `D` is the release date from Section 2 and `D−1`, `D+1` are the adjacent trading days. This two-day window captures both before-open and after-close reporters without needing to know which.

| Rule | Detail |
|---|---|
| Pulling prices | Use a `start_date`/`end_date` range from `D−5` to `D+5` and pick the closes from what is returned. Single dates are silently dropped (`data-access.md`, stock price conventions). |
| Relative move | Where a benchmark is already pulled (peer median, the related set), also show reaction minus benchmark over the same window. Do not pull an index only for this. |
| Contamination | Flag any related name that had its own results release inside the window. Exclude it from averages. |
| Sample size | State `n` beside every average. With `n < 5`, show the observations in a table and no average. No bucket averages (for example "beat and raise") when a bucket has `n < 5`. |
| What to average | Default statistic is the mean absolute move, which says how much the stock moves on prints. Directional claims ("falls on beats") need `n ≥ 5` in the bucket. |
| Prices are adjusted | Closes are split- and dividend-adjusted. Returns are unaffected; do not compare an adjusted close with an as-reported per-share figure. |

## 4. The Expectations Bar: Three Names, Never Mixed

| Name | Definition | When it may be used |
|---|---|---|
| **Guidance** | What management said: the range or point, on its stated basis, for a stated period. | Always, cited. |
| **Guidance-implied bar** | `guide midpoint × (1 + median historical midpoint surprise)`, from the company's own record (Section 5). It describes management's guiding habit. | Only with `n ≥ 6` like-for-like pairs. Always carries the note "derived from the company's guidance history; not Street expectations". Never called a whisper. |
| **Consensus** | Analyst estimates from a named source. | Only when sourced; name the source and date. Otherwise write "consensus not available". |

**Verdict vocabulary.** BEAT, MISS and IN-LINE are used only against one of the three benchmarks above, and the benchmark is named in the same cell: "BEAT vs guide midpoint", "MISS vs consensus (source)". Comparisons with the prior year or prior quarter use UP, DOWN, ACCELERATED, DECELERATED. A year-over-year decline is not a "miss".

A chart or table column uses one benchmark. Do not put a surprise versus guidance and a year-over-year change on the same axis.

## 5. Guidance-Versus-Actual Pairing

### 5.1 Which guidance pairs with which actual

Rules are in **fiscal** terms. `FQn` is the company's fiscal quarter; `FY` its fiscal year.

| Guidance given on the call for… | Type | Pairs with |
|---|---|---|
| `FQn` | Quarterly ("next quarter") | Actual for `FQ(n+1)` |
| `FQ1`, `FQ2` or `FQ3` | Annual | Actual for the current `FY` |
| `FQ4` | Annual | Actual for the next `FY` |

Never compare guidance with the actual for the quarter in which it was given.

**Daloopa filing convention.** A guidance datapoint sits in the period of the quarter in which it was given, not the period it targets. Pull one extra quarter at the start of the window, and shift when pairing.

**Worked example (fiscal year ends in September).** The call for `FQ4'25` (July to September 2025, calendar `2025Q3`) is held in late October. It gives quarterly guidance for `FQ1'26` (October to December 2025) and annual guidance for `FY26`. Both datapoints are filed under calendar `2025Q3`. The quarterly guide pairs with the actual in calendar `2025Q4`; the annual guide pairs with the `FY26` actual, reported a year later. Applying a calendar-Q4 rule to this company would attach the annual guide to the wrong year.

### 5.2 Rules for a valid pair

| Rule | Requirement |
|---|---|
| Basis | Pair like with like: GAAP with GAAP, non-GAAP with the same non-GAAP definition, constant-currency with constant-currency, ex-items with ex-items. If no basis-matched actual exists, exclude the pair and list it as "excluded: basis mismatch". |
| Polarity | Higher is favorable for revenue, margins, EPS, cash flow, bookings. Lower is favorable for opex, capex, tax rate, share count, leverage. Record polarity per metric; a "beat" is the favorable side. |
| Classification | Against the range: **above the high end**, **within range**, **below the low end**, translated to BEAT / IN-LINE / MISS by polarity. A point guide uses a default band of ±1% (amounts) or ±25bps (ratios). |
| Secondary number | Midpoint surprise: `(actual − midpoint) / |midpoint|` in percent for amounts; `actual − midpoint` in bps for ratios; absolute difference for EPS when `|midpoint| < $0.10`. |
| Directional guidance | "Low teens", "roughly flat", "modest improvement": record as text, state whether the actual was consistent with it, and keep it out of every statistic. Do not convert it to a number. |
| Raise / cut / maintain | Defined only between two guides for the same target period (for example the `FY26` guide in `FQ1` versus in `FQ2`). A quarterly guide has no prior value for its period, so it is never "raised". |

### 5.3 Annual guidance

Track each fiscal year as one record: initial guide → each revision with its date → actual. Report the initial-guide surprise and the revision path. The three or four in-year updates for one fiscal year are one observation, never pooled with quarterly pairs or counted separately in a beat rate.

### 5.4 Statistics and sample size

- Beat rate = BEAT pairs ÷ valid pairs. IN-LINE is not a beat. Report quarterly and annual records separately, and per metric before any overall figure.
- State `n` with every rate. A beat rate or a statement about credibility ("guides conservatively") needs `n ≥ 6` valid quarterly pairs for that metric (default threshold). Below that, show the table and say the record is too short to characterize.
- List excluded pairs and the reason.

## 6. Implied Remainder

Compute whenever full-year guidance exists, and always when it changes.

```
implied remainder (new)   = new FY guide midpoint − year-to-date actuals
implied remainder (prior) = prior FY guide midpoint − year-to-date actuals before this quarter − prior guide for this quarter (midpoint)
change in FY guide        = new FY midpoint − prior FY midpoint
quarter's beat            = this quarter's actual − prior guide for this quarter (midpoint)
implied change to the rest of the year = change in FY guide − quarter's beat
```

Read it as follows. A raise smaller than the quarter's beat is an implied cut to the remaining quarters. A maintained guide after a beat is an implied cut. A maintained guide after a miss is an implied raise that the remaining quarters must deliver. If the company gave no guide for the quarter, use the year-ago quarter's share of the full year to split the prior guide, and label the result an approximation. Show the implied remainder as growth versus the same quarters a year earlier, so the reader can judge whether it is achievable.

## 7. Reading the Call

1. **Full transcript first.** List the quarter's documents with `discover_company_documents`, choose the earnings call transcript (the non-internal version where two exist), and read it end to end with `get_document_content`: prepared remarks and Q&A. Skills that compare quarters (`/call-diff`) read the prior quarter's transcript the same way.
2. **Press release and filing** for figures, guidance tables and reconciliations: read the relevant section in full rather than searching.
3. **Searches are a fallback**, used when a transcript is unavailable or to check one earlier quarter for a specific phrase. Follow the search rules in `data-access.md`. Default cap: 8 searches per report on top of the documents read.

| Conclusion | Needs |
|---|---|
| What management said about a topic, guidance wording, a quoted passage | Passages are sufficient. |
| A metric or disclosure was dropped or newly introduced | The full release or transcript for both quarters. Absence from search results is not evidence of absence. |
| Which topics drew the most questions; a question was not answered; tone or hedging shifted | Full transcripts for the quarters compared. Without them, omit the finding. |
| Exact word or mention counts | Not supported. Describe emphasis qualitatively. |

Say in the report which documents were read in full.

## 8. Expert Calls in Earnings Work

`get_expert_call_transcripts` is optional and firm-gated; the never-block and citation rules are in `data-access.md`.

| Skill | Use |
|---|---|
| `/earnings-flash` | Not used. Speed matters more. |
| `/inflection`, `/screen` | Not used. |
| `/earnings-prep`, `/earnings-review`, `/guidance-tracker`, `/call-diff`, `/read-across`, `/thesis-tracker` | Optional. Triage every call on `summary`; read in full at most two calls dated within the last two quarters that bear on the specific question. One short section, each view labelled as expert opinion with affiliation and date. |
| `/expert-synthesis` | Owns the full treatment. It reads all calls up to its own stated cap and reports how many were read in full. |

State how many calls were returned and how many were read. Expert views are never inputs to a calculation and never the benchmark for a verdict.

## 9. Who Owns What

The owner does the full analysis. Every other skill gives at most two or three lines and a pointer, reusing the owner's report when one exists for the same quarter (reuse rule in `data-access.md`).

| Analysis | Owner | Others |
|---|---|---|
| First read of a print | `/earnings-flash` | — |
| Full analysis of the quarter | `/earnings-review` | — |
| Outbound read-through (what this print means for suppliers, customers, peers) | `/read-across` | `/earnings-review`: top three names, one line each. `/earnings-flash`, `/guidance-tracker`: none. |
| Inbound read-through (what others' prints mean for a company about to report) | `/earnings-prep` | — |
| Guidance accuracy history and the guidance-implied bar | `/guidance-tracker` | `/earnings-prep` and `/earnings-review` reuse it; if absent they compute only the pairs for the metrics they discuss. |
| Implied remainder | `/earnings-review` | `/call-diff` and `/earnings-flash` state the result in one line. |
| Quarter-over-quarter language diff | `/call-diff` | `/earnings-review`, `/guidance-tracker`, `/thesis-tracker`: note a change only when it bears on their conclusion. |
| Thesis scoring | `/thesis-tracker` | `/earnings-review` names the pillars the quarter confirmed or weakened, when an active (non-draft) thesis exists. |
| Cross-company ranking of changes | `/screen` | `/inflection` is the single-company version. |

## 10. Report Hygiene

- **Filename** carries the calendar quarter analyzed: `reports/{TICKER}_{skill}_{YYYYQn}.html` (for `/earnings-prep`, the upcoming quarter). A new quarter never overwrites an old report.
- **Quarter tag** in the `<head>`: `<meta name="daloopa-quarter" content="2025Q3">`. Reuse checks read this tag instead of parsing the report.
- **Titles and tables** use fiscal labels (`FQ4'25`) for single-company work and calendar labels for cross-company work, never mixed in one table.
- **Length targets** (defaults; the bottom-line block counts toward them):

| Skill | Target |
|---|---|
| `/earnings-flash` | One screen: bottom line, one key-numbers table, guidance change, up to three flags. At most one chart. |
| `/earnings-prep` | One page: when the company reports, the bar table, three metrics with thresholds, the top three inbound reads, the checklist. Everything else in a linked detail section. |
| `/earnings-review` | Bottom line, one results table, guide and implied remainder, three drivers, three risks. Supporting tables go in an appendix. |

A commentary block is required only where a table or chart changes the conclusion.

Reports that are not about one ticker use the same suffix without the ticker (`reports/screen_{SLUG}_{YYYYQn}.html`). Reports that are not per-quarter (`/expert-synthesis`, `/thesis-tracker`) carry no quarter in the filename but still set the `daloopa-quarter` meta tag to the latest quarter they reflect.

## 11. Trend and Inflection Statistics

For skills that rank changes across series (`/inflection`) or companies (`/screen`).

| Rule | Detail |
|---|---|
| Eligible series | P&L lines, segment lines and operating KPIs. Exclude balance-sheet lines, guidance series and duplicate GAAP/non-GAAP versions of one metric (keep the one management leads with). Cap the pull at the eligible set; do not pull every discovered series. |
| Window | 12 quarters, which gives 8 year-over-year growth rates and 7 changes in growth. |
| Polarity | Tag each series: higher is good (revenue, margin, users) or higher is bad (churn, costs, inventory days, share count). "Improving" and "deteriorating" follow the tag, not the sign. |
| Exclusions | Drop a series from ranking if the base period is zero, changes sign, or is under 1% of revenue (money series) or too small to be meaningful (unit series: state the judgment). |
| Two lists | Growth-rate series are ranked on the change in year-over-year growth (percentage points). Ratio series (margins, rates) are ranked on the year-over-year change in bps. Never mix them in one ranking. |
| Scaling | Score = latest change ÷ standard deviation of that series' own prior changes over the window. Rank on the score, and show the raw change beside it. Default threshold for "notable": score above 1.5. |
| Sustained versus one-off | "Sustained" requires the same direction in at least two consecutive quarters. Otherwise label it a single-quarter move. |
| Output | At most five in each direction. "None notable" is a valid result; do not fill the list. |
| Price comparison | Measure the stock from the close before the release that first showed the change (Section 3) to now, not from quarter-end. |
| Cross-company screens | Percentile or median-relative screens need at least 8 companies (default). State the universe size. Use a separate metric set for banks and insurers, where gross margin, EBITDA and FCF do not apply. Show "n/m" for incremental margin when revenue declined. |

A series needs at least five prior quarter-to-quarter changes before its latest change is scored; with fewer, list it as "insufficient history" rather than ranking it.
