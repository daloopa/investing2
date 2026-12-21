---
name: call-diff
description: "Quarter-over-quarter diff of management language, disclosures and tone on earnings calls, cross-checked against the reported numbers. Use when asked what changed in what management said between two quarters. Don't use for a full results analysis (earnings-review), guidance accuracy over time (guidance-tracker), or expert network interviews (expert-synthesis)."
argument-hint: TICKER
---

Build a quarter-over-quarter diff of management's language and disclosures for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md`, `../design-system.md` (with `../report-template.html`), `../earnings-methods.md` and `../kpi-taxonomy.md`.**

What management stops saying is often more informative than what it says. This skill reads the latest quarter's earnings call and results release in full, reads the prior quarter's the same way, and reports what changed: metrics dropped or introduced, definitions changed, guidance wording, tone, what analysts pressed on, and what went unanswered. Every change is then checked against the reported numbers. It owns this comparison (`../earnings-methods.md` Section 9).

**Default: the latest quarter against the prior quarter.** If the user asks for a longer view ("4 quarters", "trend"), read four quarters and add the trend table in Step 5.

## 1. Setup
Run the standard company setup (`../data-access.md` Section 1.2), then the ingestion gate in `../earnings-methods.md` Section 1. Define **Q0** = the latest reported quarter and **Q-1** = the one before (and Q-2, Q-3 in four-quarter mode). Use fiscal labels in the report and calendar quarters in tool calls.

## 2. Read the Documents
This skill works from full documents, as `../earnings-methods.md` Section 7 requires for its conclusions. For each quarter compared:
1. List the quarter's documents with `discover_company_documents`.
2. Read the earnings call transcript end to end with `get_document_content` (the non-internal version where two exist): prepared remarks and Q&A.
3. Read the results press release in full. Read the MD&A of the 10-Q or 10-K only for a specific point the release leaves open (a definition, a one-time item).

Compare like with like: call with call, release with release. Record which documents were read for each quarter.

**If a transcript is missing for either quarter**, say so at the top of the report, drop the tone and Q&A sections (Steps 5 and 6), and build the rest from the releases. Searches are a fallback only, within the cap in Section 7, for one purpose: checking whether a specific phrase or metric appeared in an earlier quarter. Absence from search results is never evidence that something was dropped.

While reading, keep a running list of every candidate change with the passage and its citation. Steps 3 to 6 classify that list; they are not separate passes over the documents.

## 3. Pull the Numbers
**Display:** 8 quarters. **Pull:** 12 quarters ending at Q0 (`../metrics-definitions.md` Section 1).
- Revenue, gross margin, operating margin, net income, diluted EPS, operating cash flow and capex (check for year-to-date reporting, `../metrics-definitions.md` Section 2)
- Segment and geographic revenue
- Every operating KPI the company reports (`../kpi-taxonomy.md`; `knowledge/{TICKER}/kpis.md` if it exists), discovered without a period filter
- GAAP and non-GAAP operating income and EPS where both exist; stock-based compensation; restructuring and other excluded items
- Guidance series given in each quarter compared
- Receivables, inventory and deferred revenue

**Disclosure continuity from the data.** For each KPI series, note the last quarter with a value. A series with values through Q-1 and none in Q0 is a candidate dropped disclosure; one whose first value is Q0 is a candidate new disclosure. Confirm each against the documents read in Step 2 before reporting it: a missing value can be a data timing gap, so say which it is.

## 4. Disclosure and Guidance Changes
Classify each change in what was disclosed:

- **Dropped**: a metric, segment or data cut given in Q-1 and absent from Q0. Give when it was last reported, its last four values, and whether management explained the removal. A metric dropped while deteriorating is a red flag: say so.
- **New**: introduced in Q0. Say what it replaces or sits beside, and whether it is more or less flattering than what it displaces.
- **Redefined**: a KPI or non-GAAP measure whose definition, scope or calculation changed (a new exclusion, a changed threshold, a resegmentation, recast prior periods). State the old and new definition and, where the data allows, the size of the difference.
- **Reframed**: the same metric with different emphasis: moved from headline to footnote or back, switched from year-over-year to sequential, to constant currency, or to "excluding" a troubled line.

Then set the guidance statements from the two quarters side by side:
- **Numeric**: a guide for the same target period raised, cut, narrowed or widened (definitions in `../earnings-methods.md` Section 5.2)
- **Form**: a point became a range, a quarterly guide became annual-only, a metric left guidance, guidance withdrawn or introduced
- **Wording**: qualifiers added or removed around the same number ("we expect" to "we are targeting", "at least" to "approximately", a new condition, a newly back-half-weighted year)

A reiterated number with weaker wording is a soft cut. Where a full-year guide exists, compute the implied remainder per `../earnings-methods.md` Section 6 and state the result in one line: a maintained full-year guide after a strong quarter is an implied cut to the rest of the year.

## 5. Tone and Hedging
Topic by topic (demand, pricing, margins, macro, competition, capital allocation), say how the language moved between Q-1 and Q0: more confident, unchanged, or more cautious, with one short quote from each quarter as evidence.

Things to look for: hedging words that appeared ("visibility", "prudent", "choppy", "elongated"); confident words that disappeared ("accelerating", "record"); blame moved to external factors; a pivot from results to long-term vision; "efficiency" and "discipline" where growth used to lead.

Describe emphasis qualitatively. Do not report word or mention counts (`../earnings-methods.md` Section 7).

In four-quarter mode, add a trend table: one row per topic, one column per quarter, a one-word rating in each cell.

## 6. Q&A
From the Q&A of both calls:
- **What analysts pressed on**: the four to six topics that drew the most questions or follow-ups in Q0, and how that list differs from Q-1. A topic that newly dominates is where the worry is.
- **Unanswered questions**: where management answered a different question, declined to quantify something it used to quantify, or deferred to a later event. For each: what was asked, what was said instead, and the reported number the question was really about.
- **Unprompted disclosures**: what management volunteered, which is often pre-emptive framing of a known weak spot.

**Expert calls (optional)**, per `../earnings-methods.md` Section 8: use them only as a third check on topics where management's language shifted, labelled as opinion and cited.

## 7. Talk Versus Data
This is the core of the skill. For every material change from Steps 4 to 6, take the corresponding numbers from Step 3 and assign a verdict:

| Verdict | Meaning |
|---|---|
| **Consistent** | The language change matches the direction of the data |
| **Talk ahead of data** | Language improved and the numbers have not: promotional, or a leading indicator. Say which is more likely |
| **Data ahead of talk** | Numbers moved and management did not acknowledge it: conservatism if positive, avoidance if negative |
| **Contradicted** | Language and data point in opposite directions |
| **Unverifiable** | No reported series tests the claim. Say what disclosure would be needed |

Typical checks: "strong demand" against bookings, backlog, RPO or deferred revenue growth; "pricing discipline" against ASP and gross margin; "efficiency" against opex as a share of revenue and SBC; a dropped KPI against its last four values; a new non-GAAP exclusion against the size of the item and the GAAP to non-GAAP gap; a "timing" explanation against receivables and whether the same explanation was used last quarter; softer guidance wording against the implied remainder.

**Do not manufacture findings.** Routine boilerplate edits are noise. If the quarter's language is essentially unchanged, say that plainly and keep the report short.

## 8. Save Report
Save to `reports/{TICKER}_call_diff_{Q0}.html` (Q0 as `YYYYQn`) with `<meta name="daloopa-quarter" content="{Q0}">`, using the `<style>` block from `../report-template.html`. Tables whose cells hold sentences take `class="text"`.

Contents, in order:
1. Title "{Company} ({TICKER}) — Call Diff: {fiscal Q0} vs {fiscal Q-1}", the meta line, and one line listing the documents read in full for each quarter, with any gap.
2. **Bottom-line block.** The call says whether management became more candid or more evasive, and whether the talk is ahead of, behind or in line with the data. The three supports are the three changes that matter most, each with its cited number. Then what would change the view.
3. **Change log**: one table of every material change. Columns: change, type (Dropped / New / Redefined / Reframed / Guidance / Tone / Unanswered), Q-1, Q0, the data check, verdict. This is the main exhibit; the sections below it give detail only for changes that need it.
4. **Disclosure changes**: dropped metrics with their last four values (if a KPI was dropped, a chart of its last 8 reported values ending where it disappeared); new metrics; redefinitions with old and new definition and effect.
5. **Guidance language**: item, Q-1 wording or range, Q0 wording or range, change, and the implied-remainder line.
6. **Tone and hedging** table (with the four-quarter trend table in that mode) and **Q&A** tables. Omitted, with the reason stated, when a transcript was not available.
7. **Talk versus data**: for each contradicted or talk-ahead-of-data item, the metric over 8 quarters, cited, and at most two charts (bars for the level, line for the growth rate, annotated at the quarter the language changed).
8. Expert views, only if calls were available.
9. **What to ask or watch next quarter**: the specific questions and KPIs that would resolve the open items.
10. **Next steps** (`../data-access.md` Section 7), for example `/guidance-tracker` for the full guidance record, `/forensic` if a non-GAAP definition changed, `/expert-synthesis` to test a contradicted claim.
11. Footer.

Quote sparingly: at most one short quote per quarter per change, only where the exact wording is the evidence. Every quote and paraphrase carries the citation the document tool returned.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved and give the verdict: the three changes that matter most, any disclosure dropped while deteriorating, any redefinition that flatters results, and every contradicted item.
