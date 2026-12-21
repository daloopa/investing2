---
name: expert-synthesis
description: "Synthesis of expert call transcripts for a company, triangulated against management commentary and reported numbers. Use when asked what experts or former employees are saying and the user's Daloopa account has expert call transcripts enabled. Don't use for management's own earnings call language (call-diff), or when expert transcripts are not enabled for the account."
argument-hint: TICKER
---

Build an expert call synthesis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access and citations; Sections 1.8 and 8.4 on expert calls), `../design-system.md` and `../report-template.html` (report format), `../earnings-methods.md` (Section 7 reading the call, Section 8 expert calls), `../metrics-definitions.md` (pull windows) and `../kpi-taxonomy.md` (which KPIs to look for).**

This skill turns a company's expert calls (interviews with former employees, suppliers, customers and industry insiders) into a structured view: the themes experts raise, where they agree and where they split, how much weight each voice deserves, and how their views compare with what management says and what the reported numbers show.

**Expert views are opinion, not fact.** They are never reported figures and never inputs to a calculation. Their value is as a third source to test management's narrative against. The usage and citation rules in `../data-access.md` Section 1.8 apply to every line of the report.

**Two stated exceptions to the shared defaults**, because expert calls are this skill's entire input:
1. **It stops without them** (Step 2). Every other skill treats expert calls as optional.
2. **It reads more calls in full** than the two-or-three default in `../data-access.md` Section 8.4, by the reading plan in Step 3.

## 1. Company Setup
Run the standard company setup (`../data-access.md` Section 1.2).

## 2. Pull Expert Calls (required)
Call `get_expert_call_transcripts(company_id)` once.

- If the tool is not in your tool list, the call errors, or it returns a message string instead of a list: tell the user that `/expert-synthesis` requires the firm-gated expert call feature, relay the reason returned if there was one, suggest `/call-diff` or `/bull-bear` as alternatives that do not need it, and **stop**. Do not retry. Do not substitute web search, filings or general knowledge for expert calls.
- If calls are returned, the result will be large and saved to a file (`../data-access.md` Section 8.1). Process it with a script: extract `summary`, `url`, `call_tone`, `interviewed_affiliation`, `call_date` and the length of `content` for every call into an inventory, and assign each a short ID (E1, E2, …), newest first.

## 3. Reading Plan
Decide which calls are read in full, before reading any:

| Calls returned | Read in full |
|---|---|
| 12 or fewer | All of them |
| More than 12 | The 12 that matter most: every call dated within the last 6 months first, then the remainder chosen to cover the vantage points and themes not yet represented, most recent first. The rest are used from `summary` only. |

The cap of 12 is a default; the user may raise it. A call used from its summary alone is marked "summary only" wherever it is cited, and cannot be the sole support for a theme's verdict.

**State in the report**: calls returned, calls read in full, calls used from summary only. Never present a summary as if the transcript had been read.

**Thin coverage.** With one or two calls, say prominently that the synthesis rests on very few voices, skip Step 6, and present individual call readouts with triangulation.

## 4. Call Inventory and Credibility
For each call, classify from `interviewed_affiliation` and the transcript:
- **Vantage point:** former employee (function and seniority) / supplier / customer / competitor / channel partner / industry consultant.
- **Recency of knowledge:** when the expert last had direct exposure. A former employee who left three years ago is describing a different company.
- **Call age:** Recent (6 months or less), Aging (6-18 months), Stale (over 18 months).

**Credibility: High / Medium / Low per call, and per topic where it differs.**

| Factor | Higher weight | Lower weight |
|---|---|---|
| Directness | First-hand, in-role knowledge of the topic | Second-hand, or speaking outside their function |
| Recency of knowledge | In the role or ecosystem within about 12 months | Knowledge several years old |
| Seniority and scope | Saw the relevant P&L, product or account | Narrow or junior vantage point |
| Specificity | Concrete detail, numbers, named examples | Generalities, speculation |
| Incentive | Neutral | Left on bad terms, works for a competitor, sells against the company |

Weight by topic, not only by person: a supplier is credible on order patterns and pricing pressure but not on internal strategy; a former sales lead is credible on win rates and discounting but not on the R&D roadmap. Give the rationale in one line per call so the reader can disagree.

## 5. Theme Extraction
Group what experts say into themes. Cover whichever of these the calls address, plus anything specific to the company: demand and end-market health; pricing and discounting; competitive position; product and technology; customer behavior; supply chain and cost; margins and unit economics; management, culture and execution; risks experts raise that are not on management's own list.

For each theme record: which calls address it (by ID), the direction of each view for the company (positive / negative / neutral), the specific claims, and `call_tone`. Paraphrase. Quote only where the exact wording matters, briefly.

## 6. Consensus and Dissent
For each theme addressed by three or more calls:
- **Consensus:** where most experts agree, how many, and from which vantage points. Agreement across different vantage points (a former employee, a customer and a supplier) is far stronger than agreement among three former colleagues.
- **Dissent:** each side, who holds it, and their credibility. Then explain the split where possible: different periods (favor the most recent `call_date`), different products or regions, different vantage points, or real disagreement.
- **Shift over time:** if the calls span more than about six months, did the view change between older and newer calls?
- **Outliers:** a single well-placed dissenter is reported with their credibility, not averaged away.

A theme addressed by one or two calls is **single-source**: report it with that label and never call it consensus.

## 7. Management Commentary
Read the latest earnings call transcript in full by the method in `../earnings-methods.md` Section 7, and record management's position on each theme, with the document citation. Then use the capped fallback searches in that section for the specific products, programs, competitors or claims that experts raised and the latest transcript does not address, including in earlier quarters where an expert's claim is dated. Say which documents were read in full.

Where management has said nothing on a theme, write "management has not addressed this" rather than inferring a position.

## 8. Reported Numbers
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from `latest_calendar_quarter` (`../metrics-definitions.md` Section 1).
- Pull only the series that can confirm or refute an expert theme, chosen with `../kpi-taxonomy.md` and, if present, the series map in `knowledge/{TICKER}/kpis.md`: revenue and the relevant segment lines, gross and operating margin, and the demand, pricing, customer-health, cost or headcount series that match the themes actually raised.
- Compute year-over-year growth and margin changes, labelled "(calc.)".

## 9. Triangulation
For each theme, set the three sources side by side and assign a verdict:

| Verdict | Meaning |
|---|---|
| **All aligned** | Experts, management and the numbers agree. Highest confidence. |
| **Experts and data vs. management** | Experts and the numbers agree; management's narrative diverges. The most important finding. |
| **Management and data vs. experts** | The numbers support management. The experts are likely stale, biased or seeing a narrow slice. |
| **Experts vs. management, data silent** | A real disagreement no reported series resolves. Name the disclosure or datapoint that would settle it. |
| **Experts lead the data** | Experts describe a change not yet visible in the numbers. A hypothesis to monitor, with the KPI and the timeframe in which it should appear. |
| **Experts split** | No expert consensus to triangulate. Report both sides. |

Rules:
- If an expert cites a number (a discount rate, a churn figure, a share estimate), report it as the expert's claim, attributed and cited, beside the reported figure and never in place of it.
- Weigh the Step 4 credibility before siding with experts against management. A stale or conflicted expert contradicting current reported data is not a finding.
- "Experts lead the data" is where this skill is most useful and where it is easiest to be wrong. State what would falsify each such hypothesis.

**Checkable claims (optional section).** Include it only if at least one expert made a dated, specific, directional claim about something a reported series measures (for example "orders will fall next quarter", in a call dated before that quarter was reported). For each such claim, show what the series did in the quarters after `call_date`. Do not force a verdict onto general commentary: most expert statements are not checkable, and if none are, omit the section.

## 10. Save Report
Save to `reports/{TICKER}_expert_synthesis.html`, with the quarter tag `<meta name="daloopa-quarter" content="{latest_calendar_quarter}">` in the `<head>`. Write the HTML from `../report-template.html` per `../design-system.md`. Use fiscal period labels.

Report outline:
1. **Title and meta line**: "{Company} ({TICKER}) — Expert Call Synthesis", date, price and its date, calls returned / read in full / summary only, earliest and latest `call_date`.
2. **Bottom-line block**: the call states where experts and the reported numbers contradict management, or that the calls add nothing new; the three bullets support it (reported numbers cited to Daloopa, expert views cited to their calls); the flip line names what would change the view.
3. **Call inventory**: a prose table (`class="text"`): ID, date, affiliation (role, tenure), vantage point, call age, tone, credibility, rationale, read in full or summary only, link.
4. **Themes**: a summary table (theme, calls, net expert view, consensus / split / single-source, shift over time), then one sub-section per theme with the views paraphrased and cited per call.
5. **Consensus and dissent**: a prose table: theme, majority view (calls, vantage points), dissenting view (calls, vantage points), likely reason for the split. Omitted under thin coverage.
6. **Triangulation**: a prose table: theme, experts say, management says, reported numbers show, verdict. One commentary block on the most important row.
7. **Supporting data**: the Step 8 series over 8 quarters with year-over-year sub-rows.
8. **Checkable claims** (only if any).
9. **Hypotheses to monitor**: expert-led hypothesis, KPI that would confirm it, expected by, what would falsify it.
10. **Coverage gaps and limitations**: missing vantage points, stale calls, single-source themes, calls used from summary only, possible biases.
11. **Next steps**, then the footer.

**Charts**, inline SVG built by script per `../design-system.md` (Charts in HTML Reports):
1. **Credibility-weighted expert view by theme**: one horizontal stacked bar per theme, segments for negative, neutral and positive views, each call weighted by its credibility for that topic (High 3, Medium 2, Low 1; a stated weighting assumption). Label each bar with the number of calls behind it. A chart data table under it lists, per theme, the calls in each segment with their weights, so every plotted value is in the report.
2. **The reported series behind the most disputed theme** (at most two such charts): bars for 8 quarters with a year-over-year growth line, and a marker at each relevant `call_date`. Plot only reported series, never an expert's claimed number.

**Citations.** Every piece of expert call content, whether quoted, paraphrased or summarized, in prose or in a table cell, carries that call's link in the form given in `../data-access.md` Section 1.8. A statement that synthesizes several calls cites each of them. Reported figures and management commentary are cited per `../data-access.md` Section 4.

**Next steps.** Choose 2-3 from `../data-access.md` Section 7: for example `/call-diff` where experts contradict management's language, `/thesis-tracker` to turn an expert-led hypothesis into a tracked pillar, `/forensic` if experts describe aggressive practices.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved. Then say how many calls the synthesis rests on, how many were read in full and how recent they are; the two or three themes where experts and reported numbers contradict management; any expert-led hypothesis not yet visible in the data, with the KPI that will test it; and where experts are split. Be as critical of the experts as of management: former employees carry grudges, suppliers and competitors have incentives, and old knowledge goes stale. If the calls are few, stale or all from one vantage point, say that the synthesis is thin and should not move a thesis on its own.
