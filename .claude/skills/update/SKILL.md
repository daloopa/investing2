---
name: update
description: Refresh existing research note and Excel model with latest data
argument-hint: TICKER
---

Update existing coverage for the company specified by the user: $ARGUMENTS

**Before starting, read `../research-note/SKILL.md` and `../build-model/SKILL.md` (this skill re-runs their phases), `../earnings-methods.md` (ingestion gate, earnings dates, reaction window, the expectations bar, implied remainder) and `../data-access.md` (tools, citations, reuse).** This skill defines only how to detect a new quarter, what to refresh, and how to report what changed.

## Phase 1 — Load Existing Coverage

Look for:
- `reports/.tmp/{TICKER}_context.json` (research note context)
- `reports/.tmp/{TICKER}_model_context.json` (model context)

If neither exists, tell the user there is no coverage to update and to run `/initiate {TICKER}`, then stop.

Read the prior period coverage from the saved context: `data_through` and `periods` in the note context; `periods` in the model context. A context written by an earlier version of these skills may lack `data_through`: use the last entry of `periods`, or the latest period label in its financials table, and say you inferred it.

Copy both contexts to `reports/.tmp/{TICKER}_context_prev.json` and `reports/.tmp/{TICKER}_model_context_prev.json` before changing anything.

## Phase 2 — Is There a New Quarter?

Run the standard company setup (`../data-access.md` Section 1.2), then the ingestion gate in `../earnings-methods.md` Section 1.

| Situation | Action |
|---|---|
| `latest_calendar_quarter` is later than the saved `data_through` | Proceed. |
| It equals `data_through`, and a results release exists for a later quarter | The print is filed but not ingested. Tell the user, and offer `/earnings-flash {TICKER}` for a first read from the filing. Do not update the note and model from a filing alone: wait for structured data. Stop. |
| It equals `data_through`, and no later release exists | Tell the user coverage is current through that quarter. Stop, unless they ask for a price-only refresh (Phase 4 and the valuation sections only). |

## Phase 3 — Refresh the Data

Re-pull the full 12-quarter window, not just the new quarter, exactly as `/research-note` Phases B-D and `/build-model` Phase 2 specify (including the year-to-date check). This catches restatements and revisions to earlier quarters.

## Phase 4 — Market, Reaction, Peers, News

- Latest close and the multiples recomputed on the refreshed fundamentals (`../valuation-conventions.md`).
- The price reaction to the new print, with the release date taken from filing dates and the window defined in `../earnings-methods.md` Sections 2-3.
- Peer prices and multiples, for the same peer set as before unless there is a reason to change it; say if it changed.
- News and catalysts since the prior `date`, by the sourcing order in `/research-note` Phase H.

## Phase 5 — Re-run Projections and Valuation

Re-run `/build-model` Phase 4 and `/research-note` Phase G on the refreshed data, with the same method as before unless the new quarter invalidates it (say so if it does). Where full-year guidance changed, compute the implied remainder (`../earnings-methods.md` Section 6).

## Phase 6 — What Changed

Build the change summary yourself, with a script, keyed by period and metric. `infra/report_differ.py` is not suitable as the source of this summary: it compares lists by position, so when the 8-quarter window rolls forward it reports every cell as changed without saying which period moved. You may run it for a raw structural diff (`--old ..._prev.json --new ...`) and keep the output in `reports/.tmp/{TICKER}_diff.json`, but do not quote its counts.

From the previous and new contexts (note and model), produce:

1. **The new quarter**: each headline metric with its value, YoY and sequential change, and its verdict against guidance with the benchmark named (`../earnings-methods.md` Section 4). "Beat" and "miss" are never used for a year-over-year change, and "versus prior estimates" means the previous model's projection for this quarter: show that comparison as actual versus prior projection, by metric, from the model context.
2. **Revisions to earlier quarters**: for every period present in both contexts, any metric whose value differs, with old and new values. Label these as restatements or data revisions.
3. **Guidance**: raised, lowered or maintained for the same target period, and the implied remainder.
4. **Projections**: prior versus new, by projected year, for revenue, operating margin, EPS and unlevered FCF, with the reason for each change.
5. **Valuation**: prior versus new price, DCF implied price, peer-implied range and each bridge item.
6. **KPIs**: new datapoints, and any KPI that was dropped or redefined.

## Phase 7 — Update the Qualitative Sections

Read the new quarter's earnings call transcript in full (`../earnings-methods.md` Section 7), then update the thesis, risks, tensions and monitors where the quarter changes them. Use only expert calls dated since the prior update (`../data-access.md` Sections 1.8 and 8.4).

Revise the bottom line. If the quarter changes the call, say so in the call itself and in the change summary.

If `knowledge/{TICKER}/thesis.md` exists with `status: active`, note for each pillar whether the new KPIs moved toward its confirm or its break threshold. Do not edit that file: scoring belongs to `/thesis-tracker`.

## Phase 8 — Re-write the Outputs

Run the checks first (`/research-note` Phase K, `/build-model` Phase 6, and the agreement checks in `/initiate` if both outputs exist). Then:

- **Research note.** Overwrite `reports/.tmp/{TICKER}_context.json` (with the new `data_through` and `periods`) and rewrite `reports/{TICKER}_research_note.html` per `/research-note` Phase K. If a context from an earlier version lacks keys in the current checklist, fill them. If the prior note was a Word file, leave it in place, write the HTML note beside it, and tell the user the format changed.
- **Excel model.** Overwrite `reports/.tmp/{TICKER}_model_context.json` and the source list, and rebuild per `/build-model` Phase 7.

## Phase 9 — Report to the User

Give the change summary from Phase 6 in this order: the new quarter; the stock's reaction; guidance and implied remainder; revisions to earlier quarters; projection changes; valuation before and after; the call and whether it changed; thesis pillars that moved.

Then:
- **Files updated**, with paths, and the saved previous contexts.
- **Now stale.** Other outputs for this ticker in `reports/` whose sidecar or `daloopa-quarter` meta tag shows a quarter earlier than the new one (earnings outputs carry the quarter in the filename, `{TICKER}_{skill}_{YYYYQn}.html`). List them as candidates to re-run; do not reuse their figures.
- **Offer, do not run:** `/knowledge-base {TICKER} refresh` if a knowledge base exists; `/thesis-tracker {TICKER}` if a thesis exists; otherwise the 2-3 skills that fit what changed (`../data-access.md` Section 7), such as `/read-across`, `/call-diff` or `/guidance-tracker`.
