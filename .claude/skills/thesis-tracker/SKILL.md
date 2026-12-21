---
name: thesis-tracker
description: "Define an investment thesis as testable pillars and score it against reported KPIs each quarter. Use when asked to track, test or update a thesis on a position over time. Don't use for building scenarios from scratch (bull-bear), guidance accuracy (guidance-tracker), or a full quarter analysis (earnings-review)."
argument-hint: TICKER [thesis text]
---

Define or score the investment thesis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access, citations, Section 6 knowledge base), `../design-system.md` and `../report-template.html` (report format), `../earnings-methods.md` (ingestion gate, transcript reading, expert calls, guidance pairing), `../metrics-definitions.md` (pull windows, metric definitions), `../valuation-conventions.md` (Section 5 prices and returns) and `../kpi-taxonomy.md` (which KPIs to look for).**

A thesis is only useful if it can be proven wrong. This skill turns a thesis into 3-6 pillars, each tied to specific reported series with a confirm threshold and a break threshold set in advance. Each quarter it scores the pillars against the numbers and appends the result to a permanent log. The thresholds are written down before the results arrive, so the thesis cannot be quietly reinterpreted afterward.

The first argument is the ticker. Any remaining text is the user's thesis in their own words.

## 1. Company Setup
Run the standard company setup (`../data-access.md` Section 1.2), then the ingestion gate in `../earnings-methods.md` Section 1. A quarter is scored only from ingested fundamentals: if the newest print is filed but not yet in Daloopa, tell the user and score through the latest ingested quarter.

## 2. Determine the Mode
The thesis state lives in `knowledge/{TICKER}/thesis.md`. Create the folder if needed. This skill writes only `thesis.md` there; the other files belong to `/knowledge-base` and are read for context, never modified (`../data-access.md` Section 6).

| Situation | Mode |
|---|---|
| No `thesis.md` | **Define** (Steps 3-4), then report. Nothing is scored in the run that sets the thresholds. |
| `thesis.md` exists and `last_scored_quarter` is earlier than `latest_calendar_quarter` | **Score** (Steps 5-8) |
| `thesis.md` exists and `last_scored_quarter` equals `latest_calendar_quarter` | Tell the user the latest quarter is already scored, rebuild the HTML scorecard from the log, and stop. Append nothing. |

If the user supplies new thesis text when a file exists, do not overwrite the file. Treat the text as a proposed revision (Step 8).

## 3. Define — Gather the Evidence Base
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from `latest_calendar_quarter` (`../metrics-definitions.md` Section 1). Run the year-to-date check in Section 2 of that file on the first cash-flow pull.
- Pull: revenue (total and by segment), gross and operating margin, diluted EPS; operating cash flow, capex, levered FCF; share count, buybacks, net debt (definitions in `../metrics-definitions.md`); guidance series; and the operating KPIs that drive this business, chosen with `../kpi-taxonomy.md`. If `knowledge/{TICKER}/kpis.md` exists, start from its series map.
- Record the exact series name and `series_id` for every candidate test metric. A pillar tied to a metric the company does not report cannot be scored.
- Read the latest earnings call transcript in full (`../earnings-methods.md` Section 7) for management's outlook, the drivers it emphasizes and the risks it names.
- **Expert calls (optional):** per `../earnings-methods.md` Section 8. They can inform which pillars matter. They are never a pillar's test metric.

## 4. Define — Structure the Thesis

**If the user supplied thesis text:** break it into pillars. Preserve the user's claims and direction; do not substitute your own view. Where a claim is too vague to test ("AI will be a tailwind"), convert it to the nearest measurable form ("data center revenue grows above 40% year over year") and list the conversion under "Interpretations" so the user can correct it. A claim no reported series can test is left out of the pillars and recorded under "Untestable claims". Set `status: active`.

**If the user supplied no thesis text:** draft a thesis from the data, in the direction the evidence supports. Set `status: draft`, put the draft notice at the top of the file, and say in your reply that it is a draft generated from data, not the user's view. A draft is not treated as the user's thesis by any other skill (`../data-access.md` Section 6). It becomes `active` only when the user confirms it or edits it; record that in the log as a dated "Thesis confirmed" entry.

**Pillar rules:**
- 3 to 6 pillars. Fewer than 3 is a single bet; more than 6 is not a focused thesis.
- Each pillar is one sentence stating a claim a number can contradict.
- Each pillar names 1-3 Daloopa series (exact name and `series_id`) that test it.
- **Confirm threshold:** the level or trend that shows the pillar is working, stated numerically ("NRR ≥ 115%", "gross margin up ≥ 50bps year over year", "segment growth ≥ 20% for two consecutive quarters").
- **Break threshold:** the level that shows it has failed. The gap between confirm and break is the Watch zone, and there must be one.
- Set thresholds from the trailing 8-quarter range and from what the thesis needs to be true. A confirm threshold the company cleared in every one of the last 8 quarters tests nothing.
- **For a short thesis, thresholds point the other way**: confirm is deterioration, break is improvement.

**Kill criteria:** 2-4 conditions that end the thesis outright (for example: two pillars Broken in the same quarter; one named pillar Broken for two consecutive quarters; a guidance cut below a stated level; a specific balance-sheet event).

Write `knowledge/{TICKER}/thesis.md` in exactly this format:

```markdown
---
ticker: {TICKER}
direction: long | short
status: active | draft
created: YYYY-MM-DD
baseline_quarter: YYYYQN
last_scored_quarter: YYYYQN
---

{If draft: **DRAFT — generated from data, not the user's view. Confirm or edit before relying on it.**}

# {Company Name} ({TICKER}) — Investment Thesis

**Thesis in one sentence:** {the claim}

## Pillars

### P1 — {short title}
- **Claim:** {one sentence}
- **Test metrics:** {series name} (series_id {id}); {series name} (series_id {id})
- **Polarity:** higher confirms | lower confirms
- **Confirm:** {numeric threshold}
- **Break:** {numeric threshold}

### P2 — ...

## Kill criteria
- K1: {condition}

## Interpretations
- {vague claim} → {measurable form used}

## Untestable claims
- {claim, and why no reported series tests it}

## Scorecard log
<!-- Append-only. One entry per quarter, in order. Never edit or delete prior entries. -->

### {YYYYQN} ({fiscal label}) — Baseline (not scored), recorded YYYY-MM-DD
- **P1 — {title}:** {metric} [{value}]({citation URL}) (confirm {X} / break {Y})
- **P2 — ...**
- **Note:** thresholds were set with this quarter in view, so it is the starting point, not a test.
```

Set both `baseline_quarter` and `last_scored_quarter` to `latest_calendar_quarter`. The first scored entry is the next quarter the company reports.

**No price is stored in the file.** Prices from `get_stock_prices` are adjusted and a stored figure goes stale after a split or dividend (`../valuation-conventions.md` Section 5). The file stores dates; returns are computed fresh on each run (Step 7).

After writing the file, go to Step 9 and produce the report in its baseline form.

## 5. Score — Pull the Data
- Read `thesis.md` in full. The **quarters to score** are every calendar quarter after `last_scored_quarter` through `latest_calendar_quarter`, in order. If the tracker was not run for a quarter, that quarter is still scored now: kill criteria that count consecutive quarters depend on an unbroken log.
- For each test metric, call `get_company_fundamentals` with the recorded `series_ids` over a 12-quarter pull window ending at `latest_calendar_quarter`, extended back if needed to cover the baseline quarter. If a `series_id` no longer returns data, re-run `discover_company_series` with the series name and note any change in the log entry.
- Context for the latest quarter: revenue, operating margin, EPS, levered FCF, current guidance.
- Read the latest earnings call transcript in full (`../earnings-methods.md` Section 7). For an earlier unscored quarter, read that quarter's transcript only if a pillar changed status in it.
- **Prices:** one `get_stock_prices` range from five trading days before `created` to today. Take the close on or before `created`, on or before each scoring date in the log, and the latest close.

## 6. Score Each Pillar
Score each unscored quarter in order, oldest first. For each pillar in each quarter:

| Status | Rule |
|---|---|
| **On track** | Meets or beats the confirm threshold |
| **Watch** | Between confirm and break; or meets confirm but has moved toward break for two consecutive quarters |
| **Broken** | At or beyond the break threshold |
| **Not scored** | A test metric was not disclosed for the quarter |

"Meets", "beats" and "toward break" follow the pillar's polarity, so the same table serves long and short theses.

Rules:
- Score against the thresholds as written. Do not adjust the score for one-time items: score as measured and add a note quantifying the distortion.
- A company that stops disclosing a KPI the thesis depends on is a warning in itself. Flag it.
- If a pillar's metrics disagree, the worse one sets the status.
- A threshold based on a computed value (growth, margin change) shows the calculation, marked "(calc.)", with its inputs cited.

Then check every kill criterion for each quarter, using the full log.

**Overall status** per quarter:
- **Intact**: no pillar Broken and at most one on Watch
- **Under pressure**: two or more on Watch, or one Broken
- **Broken**: any kill criterion triggered

## 7. Thesis Drift Check
Drift is when the reasons for holding the position change while the original reasons are failing. Check the latest quarter for:
- **Narrative shift:** set what management emphasized this quarter against the pillars. Is the company now pointing to metrics or businesses the thesis never relied on, while the pillar metrics go against the thesis or are no longer discussed? A full quarter-over-quarter language comparison belongs to `/call-diff`; note here only a change that bears on a pillar.
- **Goalpost moves:** has guidance or a long-term target tied to a pillar been changed, pushed out or redefined in a way that makes the pillar easier or harder to read? Compare guides only for the same target period (`../earnings-methods.md` Section 5).
- **Disclosure changes:** has a pillar's metric been discontinued, redefined or folded into a broader line?
- **Price versus pillars:** compute the stock's return since `created` and since the last scoring date from the adjusted closes pulled in Step 5 (`../valuation-conventions.md` Section 5), and convert it to the **position's** return: the same sign for a long, the opposite sign for a short. If the position is making money while its pillars are On track, the thesis is working. If the position is making money while its pillars are on Watch or Broken, it is working for reasons other than the thesis. If the pillars are On track and the position is losing money, the market disagrees with the thesis or has not yet noticed. Say which.

State a drift verdict: **None**, **Early signs**, or **Drift: the original thesis is no longer what is being held**. A position whose pillars are broken but whose story has been replaced by a new one is a new position that has not been underwritten.

## 8. Update the Thesis File
Append one entry per scored quarter to the end of `## Scorecard log`, oldest first:

```markdown
### {YYYYQN} ({fiscal label}) — scored YYYY-MM-DD
- **Overall:** Intact | Under pressure | Broken
- **P1 — {title}:** {On track | Watch | Broken | Not scored} — {metric} [{value}]({citation URL}) vs confirm {X} / break {Y} (prior: {value}, {status})
- **P2 — ...**
- **Kill criteria:** {none triggered | K# triggered: detail}
- **Drift:** {None | Early signs | Drift} — {one sentence} (latest quarter only; "not assessed" for a quarter scored late)
- **Notes:** {one-time items, disclosure changes, series changes; "scored late, on YYYY-MM-DD" where applicable}
```

Update `last_scored_quarter`. That field and the appended entries are the only edits allowed in Score mode.

**Hard rules for the file:**
- The log is append-only. Never rewrite, reorder or delete prior entries, including ones that now look wrong.
- Never change a pillar, a threshold or a kill criterion on your own. If the evidence suggests a pillar is obsolete or a threshold was badly set, or the user supplied new thesis text, **propose** the change in your reply with the reasoning. Apply it only after the user confirms, and record it in the log as a dated "Thesis revised" entry showing the old and new wording. The quarter in view when a threshold is revised is not re-scored against the new threshold.
- Loosening a threshold after it was breached is the behavior this skill exists to prevent. If you propose one, say explicitly that it loosens the test.

## 9. Save Report
Save to `reports/{TICKER}_thesis_tracker.html`, with the quarter tag `<meta name="daloopa-quarter" content="{last_scored_quarter}">` in the `<head>`. The file is rebuilt from the full log on every run, so one file holds the whole history. Write the HTML from `../report-template.html` per `../design-system.md`. Use fiscal period labels.

Report outline:
1. **Title and meta line**: "{Company} ({TICKER}) — Thesis Tracker", date, long or short, thesis created {date}, price and its date. A draft thesis carries a prominent DRAFT notice here.
2. **Bottom-line block**: the call gives the overall status and what it means for the position; the three bullets are the pillar readings that drive it, each cited against its threshold; the flip line names the reading next quarter that would change the status. In the baseline run, the call says the thesis is defined and names the pillar that starts closest to its break threshold.
3. **Thesis**: the one-sentence thesis and, in the first run, the interpretations and untestable claims.
4. **Scorecard — {latest quarter}**: one row per pillar: claim, test metric, latest value, confirm, break, status, prior status. Status cells shaded green (On track), gold (Watch), crimson (Broken). In the baseline run the status column reads "Baseline" and a column shows where each reading sits relative to its thresholds. One commentary block on what changed.
5. **Pillar history grid**: pillars as rows, every quarter in the log as columns, cells shaded by status, the baseline quarter marked, a final row for overall status. Quarters scored late are marked.
6. **Pillar detail**: per pillar, the test metrics over the 8 displayed quarters with year-over-year sub-rows and the thresholds as reference rows, the chart, and two or three sentences on trend and distance to the break threshold.
7. **Kill criteria**: criterion, status, evidence.
8. **Drift check**: the four checks and the verdict (scored runs only).
9. **Position versus thesis**: a table of each scoring date, the close on that date, the stock's return since creation, the position's return since creation, and that quarter's overall status. Footnote that prices are adjusted and recomputed on each run.
10. **Proposed changes** (only if any, each marked as awaiting confirmation) and **Expert views** (only if used).
11. **Next steps**, then the footer.

**Charts**, inline SVG built by script per `../design-system.md` (Charts in HTML Reports):
- **One per pillar**: bars for the pillar's primary test metric over the 8 displayed quarters, with horizontal reference lines at the confirm threshold (green) and the break threshold (crimson), each labelled.
- **Position versus thesis**: a line of the close at thesis creation and at each scoring date, each point colored by that quarter's overall status.

**Next steps.** Choose 2-3 from `../data-access.md` Section 7: for example `/earnings-review` for the full quarter behind a status change, `/call-diff` if drift shows in management's language, `/reverse-dcf` if the price and the pillars have diverged.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved and that the thesis state is in `knowledge/{TICKER}/thesis.md`. Then give the overall status, each pillar's status with the number behind it, any kill criterion triggered, the drift verdict, and how many quarters were scored in this run. After a Define run, say that the thresholds are set and the first scored quarter will be the next one reported; if the thesis is a draft, say so and ask the user to confirm or edit it. Report the score as measured: if a pillar is Broken, say Broken, without "mixed" and without management's framing. If the thesis is broken, say that the reason to hold the position no longer exists and the user needs to decide whether to exit or underwrite a new thesis.
