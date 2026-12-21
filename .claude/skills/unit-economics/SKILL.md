---
name: unit-economics
description: "Bottoms-up unit economics decomposition for a public company: revenue and cost per unit, customer, store or subscriber, and contribution margin. Use when asked about unit economics, LTV/CAC, or per-unit profitability. Don't use for the component cost of one hardware product (bom), company-level margin trends in a quarter (earnings-review), or working capital (working-capital)."
argument-hint: TICKER
---

Perform a bottoms-up unit economics decomposition for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` and `../report-template.html` (report format), `../metrics-definitions.md` (unit-economics rules in Section 5, pull windows, year-to-date cash flows, filing sections), `../valuation-conventions.md` (share count and EV, for value per unit) and `../kpi-taxonomy.md` (KPIs and the revenue build by business model).** Those files define the metrics; this skill does not restate formulas.

The question this report answers: what is the unit of this business, what does one unit earn, and is that getting better or worse? **Report only what the disclosed data supports.** A per-unit figure built on an assumed churn rate or an inferred cohort is worse than a stated gap.

## 1. Setup
Run the standard company setup (`../data-access.md` Section 1.2), including the latest close.

## 2. Series Discovery and Archetype
Run `discover_company_series` without a period filter, using the keywords for the company's business model in `../kpi-taxonomy.md` plus the company's own terms (start from `knowledge/{TICKER}/kpis.md` if it exists). Read the series names returned: they show what the unit is and which unit-level KPIs exist.

Classify the business. The archetype sets the unit and the structure of the report:

| Series found | Archetype | Unit |
|---|---|---|
| ARR, net retention, customers, churn | SaaS / subscription | Customer or subscription |
| Store count, same-store sales, AUV, unit-level margin | Unit-based retail / restaurant | Store |
| GMV, take rate, orders, AOV, active buyers | Marketplace / e-commerce | Order |
| Subscribers, ARPU, churn | Consumer subscription | Subscriber |
| Units shipped, ASP | Hardware / manufacturing | Unit shipped |
| DAU / MAU, ARPU | Digital platform / advertising | User |
| Premiums, loss ratio, combined ratio, policies | Insurance | Policy, or dollar of premium |
| NIM, loans, deposits, provisions, charge-offs | Banking / lending | Dollar of earning assets |
| AUM, fee rate, flows | Asset management | Dollar of AUM |
| RevPAR, occupancy, ADR | Lodging | Available room night |
| ASMs, load factor, RASM, CASM | Airlines | Available seat mile |
| Production, realized price, unit cost | Commodity / E&P | Unit of production |

Handling the cases that do not fit:
- **Hybrid or multi-segment**: analyze the largest segment, or the one the user names, and cover the others in a short table.
- **Financials**: use the archetype's own build (spread and credit cost per dollar of assets; loss and expense ratio per dollar of premium). Do not force a customer or store framework onto them.
- **No unit data disclosed** (for example a company that stopped reporting units and ASPs): say so at the top, and decompose at the finest level reported (segment revenue and segment margin). Do not estimate units.
- **Pre-revenue**: cash burned per unit of progress and runway; skip profitability.

## 3. Data Pull
**Display window: 8 quarters. Pull window: 12 quarters**, so every displayed quarter has YoY growth (`../metrics-definitions.md` Section 1). Process with a script.

- The archetype's unit and price series: units, and the **independently reported** revenue per unit (ARPU, ASP, AUV, take rate) where the company reports one
- Total and segment revenue, cost of revenue, gross profit, operating income
- The cost lines the per-unit work needs: sales and marketing, R&D, G&A, and any variable-cost or unit-level margin series
- Customer flow disclosures where they exist: gross additions, churn or retention, cohort data
- For value per unit: the share-count, debt, cash and securities items for the EV bridge (`../valuation-conventions.md` Sections 2-3)

Run the year-to-date check on any cash-flow item used (`../metrics-definitions.md` Section 2).

## 4. Read the Filings
Read the latest earnings call transcript in full and Item 1 of the latest 10-K (`../metrics-definitions.md` Section 7) for how management defines the unit and each KPI, pricing actions, retention and expansion commentary, unit openings and ramp, and the cost levers. Note any KPI that was redefined or dropped, with the date. Use the remaining search budget only for a specific gap.

**Expert calls (optional)**: per `../data-access.md` Sections 1.8 and 8.4, for insider views on pricing power, churn, unit ramp and acquisition cost. Label as opinion and cite.

## 5. Analysis
All measures and their limits follow `../metrics-definitions.md` Section 5.

**a. Revenue build.** Show the build from `../kpi-taxonomy.md` for this archetype over 8 quarters, with YoY growth for each component. **Reconcile it to an independent figure**: units × reported ARPU or ASP against reported segment revenue, with the gap shown and explained. Where the company reports no independent price, compute revenue per unit as revenue ÷ units, label it "(calc.)", and state that no reconciliation is possible.

**b. Price / volume / mix.** Decompose the YoY revenue change for the latest quarter and the latest four quarters using the formulas in `../metrics-definitions.md` Section 5. Show the residual; do not force it to zero.

**c. Unit profitability.** The archetype's unit margin over 8 quarters: gross profit per unit, contribution margin per unit where variable costs are disclosed, unit-level or four-wall margin, combined ratio, spread less credit cost. Say plainly whether it is improving or deteriorating and by how much. For hardware, work from reported cost of revenue and units only: component-level costs belong to `/bom`.

**d. Acquisition and lifetime economics.** Only where gross additions and churn or retention are disclosed: CAC, LTV, LTV/CAC and payback. Otherwise show `S&M per net add (not CAC)` and stop there.

**e. Cohorts.** Include this section only if the company discloses cohort or vintage data (retention by cohort, comparable versus new units, loss curves by vintage). Otherwise omit it.

**f. Operating leverage.** Revenue growth against growth in each cost line, and the incremental margin (`Δ operating income ÷ Δ revenue`, LTM against prior LTM; NM when revenue declined). Which costs behave as fixed.

**g. Value per unit.** `EV ÷ units` (per subscriber, per store, per dollar of ARR), "(calc.)". Compare it with what a unit earns: the unit margin capitalized, or LTV where part d produced one. Is the market paying more for a unit than a unit delivers?

**h. Drivers.** The three to five metrics that matter most, ranked by sensitivity. For each: current level, range over the pull window, direction, and the P&L effect of a stated move (for example "100bps of net retention is about $X of ARR", with the arithmetic shown).

## 6. Save Report
Save to `reports/{TICKER}_unit_economics.html`, written from `../report-template.html` per `../design-system.md`. Generate it with a script.

**Charts** (inline SVG; each plots only values shown in a table):
1. **Volume and price**: 8 quarters of units as bars with revenue per unit as a line on a labelled second axis. If the story is one period's change, use the price / volume / mix waterfall from part b instead; it must foot.
2. **Unit margin trend**: the archetype's key unit margin over 8 quarters, each point labelled.

**Sections, in order:**
1. Title, meta line, **bottom-line block**: are unit economics improving, stable or deteriorating, and what drives it; three cited numbers (typically unit growth, revenue per unit, the unit margin); what would change the view. This is the only summary.
2. **The Unit**: two or three sentences defining the unit, the revenue build, and any disclosure gap.
3. **Revenue Build**: the 8-quarter table with YoY sub-rows, the reconciliation line, chart 1, and the price / volume / mix table.
4. **Unit Profitability**: the 8-quarter table and chart 2.
5. **Acquisition and Lifetime Economics**: per part d, either the full set or the single labelled proxy row.
6. **Cohorts**: only if disclosed.
7. **Operating Leverage**: the growth-versus-cost table and incremental margin.
8. **Value per Unit and Key Drivers**: parts g and h, with expert views if available.
9. **Next steps** (`../data-access.md` Section 7): for example `/bom` for the component costs behind a hardware margin, `/read-across` if a volume or pricing change reaches suppliers and customers, `/dcf` to turn the build into a valuation. Then the footer.

Commentary blocks only where a table or chart supports the call. Every derived metric shows its formula in the row label or source line. Citations, firm attribution and the reuse rule follow `../data-access.md` Sections 4, 4.5 and 7.

**Run the Final Checks in `../design-system.md` before saving.** In addition: the reconciliation in part a uses an independently reported figure or is stated as not possible; the price / volume / mix effects plus the residual equal the revenue change; no CAC, LTV or cohort figure rests on an undisclosed input.

Tell the user where the report was saved, and give the two or three findings that matter most for the investment case, including the main disclosure gap if there is one.
