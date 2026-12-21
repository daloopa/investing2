---
name: earnings-flash
description: "Rapid first-read flash on a quarter that has just been reported: headline results against expectations and guidance, what moved, and what to ask. Use when asked for a quick take within hours of a print. Don't use for preparation before the company reports (earnings-prep), the full post-quarter deep dive (earnings-review), or a one-page company overview (tearsheet)."
argument-hint: TICKER
---

Generate a rapid earnings flash for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md`, `../design-system.md` (with `../report-template.html`), `../earnings-methods.md` and `../kpi-taxonomy.md`.**

This is the first read of a print: one screen that says what was reported, how it compares, what changed in guidance, and what to worry about. It is built for speed, so it reads one document, runs no searches, uses no expert calls and does no read-throughs. `/earnings-review` is the full analysis.

## 1. Setup and Ingestion Gate
Run the standard company setup (`../data-access.md` Section 1.2). To keep it quick, from `knowledge/{TICKER}/` read only `index.md` and `kpis.md` (the series map replaces discovery).

Then run the ingestion gate in `../earnings-methods.md` Section 1 before anything else. It decides which quarter this flash covers (call it **Q0**) and where the figures come from:
- **Ingested**: figures come from `get_company_fundamentals`, cited by `id`.
- **Filed but not yet ingested**: figures come from the results release, each labelled "(per filing)" with the document citation, and the report says at the top that structured data is pending.
- **Not available**: stop and tell the user, as the gate specifies.

If `reports/{TICKER}_earnings_prep_{Q0}.html` exists (check its `daloopa-quarter` tag), read its bar table and its three metrics with thresholds: the flash scores the print against them.

## 2. Pull the Numbers
**Display:** Q0, the prior quarter and the year-ago quarter. **Pull:** 6 quarters ending at Q0 (so year-over-year growth exists for both Q0 and the prior quarter).

- Revenue, gross profit, operating income, net income, diluted EPS
- Operating cash flow and capex (check for year-to-date reporting per `../metrics-definitions.md` Section 2 before computing FCF)
- Segment revenue
- The 3-5 operating KPIs that matter most for this business (`../kpi-taxonomy.md`, or the knowledge-base series map)
- Guidance series for two periods: the quarter before Q0 (it holds the guide **for** Q0) and Q0 (it holds the **new** guide). The filing convention and pairing rules are in `../earnings-methods.md` Section 5.

## 3. Read the Release
List Q0's documents with `discover_company_documents` and read the results press release in full with `get_document_content`. Read the call transcript too only if it is already available; do not wait for it and do not run `search_documents`. Take from the documents: new guidance and its wording, items management calls out as one-time, and any metric that was in the prior release and is missing from this one (read the prior release's metric list to check; `../earnings-methods.md` Section 7 says what can be concluded from what).

If no release is available, build the flash from fundamentals alone and say so at the top.

## 4. Price Reaction
Compute the reaction per `../earnings-methods.md` Sections 2 and 3 (release date from the filing date; state the convention). If the close after the release does not exist yet, write "reaction not yet available". Never estimate it.

## 5. Verdicts
Write three to five verdicts. Naming and vocabulary follow `../earnings-methods.md` Section 4 exactly:
- BEAT / MISS / IN-LINE only against a named benchmark, classified per Section 5.2: "BEAT vs guide (above the high end)", "MISS vs consensus ({source})". Use the guidance-implied bar only if the prep report or a fresh `/guidance-tracker` report supplies it.
- Comparisons with the prior year or quarter use UP / DOWN / ACCELERATED / DECELERATED.
- A guidance verdict (RAISED / CUT / MAINTAINED / INTRODUCED / WITHDRAWN) compares two guides for the **same target period** only.

Format: **VERDICT and benchmark | number, cited | one sentence of context.** For example: "**BEAT vs guide (above the high end) | Revenue $95.4bn, guide $89-93bn | first quarter above the range in a year, driven by iPhone**", or "**DECELERATED | Services +9.8% YoY from +12.1% | third straight quarter of slower growth**".

## 6. Save the Flash
Save to `reports/{TICKER}_earnings_flash_{Q0}.html`, where Q0 is the calendar quarter (`YYYYQn`), with `<meta name="daloopa-quarter" content="{Q0}">` in the head. Use the `<style>` block from `../report-template.html` unchanged. Target: one screen (`../earnings-methods.md` Section 10).

Contents, in order:
1. A banner: `<div style="background: #C0392B; color: white; text-align: center; padding: 8px 16px; font-weight: bold; letter-spacing: 2px; margin-bottom: 16px;">EARNINGS FLASH — FIRST READ</div>`, then `<p class="footnote">` with one line: first read only, and which documents it is based on.
2. Title "{TICKER} Earnings Flash — {fiscal label of Q0}" and the meta line.
3. **Bottom-line block. It is the flash**, not a summary on top of it: the call is the one-sentence verdict on the print (with the price reaction if available), the three bullets are the three most important verdicts from Step 5, and the flip line names what on the call or in the 10-Q would change this first read. Any remaining verdicts follow as a short list.
4. **Key numbers table**: rows are revenue, the key margin, EPS, FCF (calc.), segments and KPIs; columns are Q0, the year-ago quarter, YoY change, the prior quarter, and "vs guide" (the range and the classification, where a guide exists). One benchmark per column.
5. **Guidance**: one small table of each guided metric with the new guide, the prior guide for the same target period, and the change. The guide for next quarter has no prior value and is shown as "introduced". If a full-year guide exists, add one line stating the implied remainder (`../earnings-methods.md` Section 6).
6. **Flags**: up to three, each tied to a number: a guide cut or an implied cut, a dropped disclosure, cash flow diverging from earnings, a one-time item flattering the headline, a widening GAAP to non-GAAP gap. If there are none, write "No material flags on first read."
7. **Chart: at most one.** Draw it only if at least three guided metrics have a midpoint surprise: a sorted horizontal bar of midpoint surprise by metric, all against the same benchmark (the guide), in percent for amounts or as a separate bps panel for ratios. Otherwise no chart.
8. **Next steps**: always `/earnings-review {TICKER}`; `/read-across {TICKER}` for what the print means for suppliers, customers and peers; one more if the print calls for it (`/call-diff`, `/forensic`, `/thesis-tracker`).
9. Footer.

Run the Final Checks in `../design-system.md` before saving. Do them quickly but do not skip them: a wrong number in a first read is worse than a slow one.

Tell the user where the report was saved, which quarter it covers and whether the figures are from structured data or per filing, and give the call in one sentence.
