# Supply Chain Dashboard: Document Structure

Reference for the `/supply-chain` skill. Read it before writing any HTML (SKILL.md Step 8), together with `dashboard-css-js.md`. It lists every section of the page in order. The dashboard is **one scrolling page with detail overlays**: no tabs, no drill-down panels.

Shared rules are not repeated here: citations and firm attribution are in `../../data-access.md` (Sections 4 and 4.5), the bottom-line block and table conventions in `../../design-system.md`, metric definitions in `../../metrics-definitions.md`. Class names refer to the CSS in `dashboard-css-js.md`.

## Page order

| # | Section | Required |
|---|---|---|
| 1 | Toolbar (print button) | Always |
| 2 | Title and meta line | Always |
| 3 | Bottom-line block | Always |
| 4 | Target KPI bar | Always |
| 5 | Chain map (canvas) | Always |
| 6 | Supplier cards | Always; say "no supplier relationship could be sourced" if empty |
| 7 | Customer cards | Always; same rule |
| 8 | Inventory table | Only if at least two companies on the page report inventory |
| 9 | Upstream exposure (demand shock) | If at least one supplier is covered |
| 10 | Downstream exposure (supply disruption) | If at least one customer is covered |
| 11 | Concentration summary | Always |
| 12 | Data quality and sources | Always |
| 13 | Next steps | Always |
| 14 | Appendix: company detail sections | One per covered company |
| 15 | Overlay shell, then footer | Always |

A section that cannot be populated is replaced by one sentence saying what could not be sourced. Never fill it with unsourced cells.

## 1. Toolbar

`<div class="toolbar"><button type="button" id="print-btn">Download as PDF</button></div>`. It is hidden in print.

## 2. Title and meta line

`<h1>{Company Name} ({TICKER}) — Supply Chain Map</h1>`, then `<p class="meta">` with the date, the price and its date, and "LTM through {fiscal quarter}". Add "Prepared by {FIRM_NAME}" only if the user gave a firm name.

## 3. Bottom-line block

The standard `.bottom-line` block: one sentence on where the dependency and the leverage sit in this chain; three supporting figures, each cited or marked as an estimate with its basis; and what would change the view. Typical supports: the largest supplier's share of COGS, the largest customer's share of revenue, the supplier most dependent on the target.

## 4. Target KPI bar

`<div class="kpi-bar">` with six `.kpi-item` tiles, each a `.kpi-label` and a `.kpi-value`:

LTM revenue · LTM cost of revenue · LTM gross margin (calc.) · suppliers mapped (covered / named) · customers mapped (covered / named) · largest disclosed concentration (the single largest disclosed share on either side, with which side).

Reported values are citation links. Do not show a "top 5 = % of COGS" tile: estimated shares overlap (pass-through) and do not add.

## 5. Chain map

`<h2>Chain Map</h2>` then `<div id="network-wrap"><canvas id="network"></canvas></div>`, followed by a one-line legend as a `<p class="source">`: fill shade = importance to the target (HIGH, MED, LOW); dashed gray = named only (no Daloopa coverage or not researched); click a solid node for detail.

Five columns, left to right, with the target in the middle:

| Column | Contents |
|---|---|
| Tier 2 (names) | Suppliers of the tier-1 suppliers. Names only. |
| Tier 1 suppliers | Companies that sell directly to the target. |
| Target | |
| Customers | Companies or channels that buy directly from the target. |
| End markets (names) | Who the customers sell to. Names only. |

An empty column is simply not drawn.

## 6. Supplier cards

`<h2>Suppliers</h2>`, a sentence stating how many were found and how many have Daloopa coverage, then `<div class="card-grid">`.

A **covered** supplier is `<div class="card" data-detail="detail-{TICKER}">` containing:
- `.card-title`: name, ticker, and the importance badge (`<span class="badge high|med|low">`).
- `.card-sub`: what it supplies, specifically.
- a `<dl>` of facts: share of target COGS (disclosed, `~X% est.`, or "not disclosed"); share of its revenue from the target (same three states); sourcing (single / dual / multi, with "per 10-K" when the filing says it); LTM revenue in its reporting currency; LTM gross margin (calc.).

A **named-only** supplier (private, no Daloopa coverage, or beyond the cap) is `<div class="card uncovered">` with the name, a `<span class="badge na">no coverage</span>` badge, what it supplies, and the source of the relationship. It has no `data-detail` and no financials.

Sort covered suppliers by importance, then by share of COGS.

## 7. Customer cards

Same structure under `<h2>Customers</h2>`, with `class="card customer"`. Facts: share of target revenue (disclosed, estimate, or "not disclosed"); what the target supplies; input criticality (HIGH / MED / LOW with a one-phrase basis); switching cost (same); LTM revenue and gross margin. If the company sells to consumers through channels, the cards are the channels (carriers, retailers, distributors) and the end-markets column of the map carries "Consumers".

If the target discloses a concentration figure without naming the customer ("one customer accounted for 14% of revenue"), show a named-only card titled "Undisclosed customer A" with the figure and its citation.

## 8. Inventory table

`<h2>Inventory</h2>`. A numeric table with one row per company that reports inventory (target first, then suppliers, then customers):

Company · Role · Latest inventory (reporting currency, cited) · Inventory days (calc., `../../metrics-definitions.md`) · Days a year earlier · Change · Mix where disclosed.

- The mix cell holds `<div class="inv-bar">` with three `<span>` segments (`rm`, `wip`, `fg`) whose inline `width` percentages are the disclosed raw-material, work-in-process and finished-goods shares, plus the three percentages as text beneath. If the company does not disclose the split, the cell reads "not disclosed". Retailers, carriers, software and services companies have no meaningful split: leave them out of this column, or out of the table if they hold no inventory.
- Add a `<p class="source">` legend: navy = raw materials, steel blue = work in process, gold = finished goods.
- One commentary block, and only for what the data supports: a company's own inventory days rising or falling against a year earlier, and what that usually signals for that company. **Do not attribute a company's inventory to the target.** A customer's raw-material balance covers all of its suppliers, and a supplier's finished goods cover all of its customers.

## 9. Upstream exposure: a demand shock at the target

`<h2>Upstream Exposure</h2>`. A short narrative (two or three paragraphs: the most exposed suppliers and why, the diversified ones, what to monitor), then a matrix, sorted by overall exposure:

Supplier · Share of its revenue from target · Dependency · LTM gross margin · Inventory days vs. a year earlier · Can it replace the demand? · Overall

- Dependency and Overall cells carry the class `high`, `med` or `low` **and** the word.
- "Can it replace the demand?" is a qualitative judgment with its basis in a few words ("yes: top customer is 9% of revenue", "limited: custom part").
- Cells are "not disclosed" where no figure exists. No dollar "impact" is shown unless a filing states one.

## 10. Downstream exposure: a supply disruption at the target

`<h2>Downstream Exposure</h2>`. A short narrative (which customers could not substitute, which could, and who would get allocation priority), then a matrix:

Customer · Share of target revenue · Input criticality · Switching cost · Named alternatives · Overall

- Criticality, switching cost and Overall cells carry the class and the word, each with a basis.
- **There are no "revenue at risk" or "inventory buffer" columns.** Neither can be computed from the available data. If a filing or a cited expert call states one for a specific customer, put it in the narrative with its citation.

## 11. Concentration summary

`<h2>Concentration</h2>`. A prose table (`class="text"`) with one row per finding and three columns: finding, evidence (cited), why it matters. Cover, where the evidence exists: suppliers at or above the HIGH threshold; single-source dependencies the target's filings name; suppliers for which the target is a HIGH share of revenue; customers at or above the HIGH threshold; geographic concentration of manufacturing; and the asymmetries (who needs whom more). Thresholds are the single table in SKILL.md; do not introduce others here.

## 12. Data quality and sources

`<h2>Data Quality and Sources</h2>`. State: how many relationships are disclosed versus estimated; which estimates rest on a supplier-side disclosure and the method; the pass-through and currency caveats where they apply; which companies have no Daloopa coverage; which pages were not opened (search summary only); expert calls read, if any. Then the source list.

## 13. Next steps

The standard `<div class="next-steps">`, two or three skills chosen from what the map found.

## 14. Appendix: company detail sections

`<div id="appendix"><h2>Appendix: Company Detail</h2>` followed by one `<section class="detail" id="detail-{TICKER}">` per covered company. These are static HTML. On screen a section appears only in the overlay; in print they all print.

Each section contains, in order:

1. `<h3>{Name} ({TICKER}) — {Supplier | Customer}</h3>` and one sentence describing the business and what flows between it and the target.
2. **Relationship panel** (`<div class="rel-grid">`): for a supplier, share of target COGS, share of its revenue from the target, sourcing status, manufacturing geography; for a customer, share of target revenue, input criticality, switching cost, known alternatives. Every figure states "disclosed" with its citation or "est." with its method.
3. **Financial table**, 8 quarters, `class="wide"`, with the unit and reporting currency in the first header cell: revenue, gross profit, net income (cited), gross margin (calc.).
4. **Inventory table**, 8 quarters, only if the company reports inventory: total inventory (cited), inventory days (calc.), and the raw-material, work-in-process and finished-goods rows only if disclosed.
5. **One inline SVG chart** in `<figure class="chart">`: quarterly revenue bars with a gross-margin line (second axis, labelled). For a company whose inventory is the story, plot inventory days instead of revenue. Every plotted value is in the tables above it.
6. A `<p class="source">` line.

## 15. Overlay shell and footer

Immediately before the footer:

```html
<div id="overlay"><div id="overlay-panel"><button type="button" id="overlay-close" aria-label="Close">&times;</button></div></div>
```

Then the standard `<div class="footer">`, then the `<script>`.
