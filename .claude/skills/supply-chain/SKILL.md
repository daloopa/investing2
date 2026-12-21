---
name: supply-chain
description: "Interactive supply chain dashboard mapping a company's suppliers, customers and financial interdependencies. Use when asked who a company buys from and sells to, or how exposed it is to its supply chain. Don't use for the cost breakdown of one product (bom), the effect of a specific earnings report on related companies (read-across), or a peer comparison (industry)."
argument-hint: TICKER
---

Generate an interactive supply chain dashboard for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, source rules, reuse), `../design-system.md` (formatting, bottom line, final checks) and `../metrics-definitions.md` (metric definitions, pull windows, which filing sections to read).** This skill cites them and does not restate them.

This skill maps the companies on both sides of a target: who supplies it, who buys from it, how large each relationship is for each party, and where the dependency is one-sided. It works at the level of companies. Component-level costs for a specific product are owned by `/bom`; what one company's latest results imply for the others is owned by `/read-across`.

**What the public record supports.** Companies rarely name their suppliers or customers with figures. The disclosed facts are usually: customers above 10% of a company's revenue (often unnamed), single-source dependencies described in risk factors, and manufacturing partners named in the business section. Everything else is an estimate or a named relationship without a number. The dashboard keeps three states visibly separate everywhere: **disclosed** (cited), **estimate** (prefixed `~`, with its method), and **not disclosed**. It never shows a number in the third state.

## Output

A single self-contained HTML file, `reports/{TICKER}_supply_chain.html`, plus its data file `reports/{TICKER}_supply_chain.json`. It is one scrolling page with a clickable chain map and company cards that open detail overlays; the detail prints as an appendix.

Three reference files in `references/` are part of this skill:

| File | Contents | Read at |
|---|---|---|
| `references/data-assembly.md` | The JSON structure all research is assembled into, and the checks to assert | Step 6 |
| `references/document-structure.md` | Every page section, in order | Step 8 |
| `references/dashboard-css-js.md` | The dashboard CSS and the JavaScript, checked in a browser | Step 8 |

## Scope and stop rules

- **Covered companies: at most 5 suppliers and 5 customers**, chosen by importance to the target among those with Daloopa coverage. Only these get financials, a detail section and a row in the exposure matrices.
- **Named-only companies** appear as a card and a map node with the relationship and its source, and nothing else: companies without Daloopa coverage, private companies, and relationships beyond the cap.
- **Tier 2 and end markets are names only.** For each covered supplier, record up to three of its own suppliers that a source names; for each covered customer, who it sells to. Do not pull their financials.
- **Stop researching a side** when five covered companies are established, or when the sources in Steps 3 and 4 are exhausted. If fewer than two relationships can be sourced on a side, say so on the page and move on. Do not pad the list with companies that are plausible but unsourced.
- **Sector.** For a bank, insurer or other company with no physical or contracted supply chain, tell the user this skill does not apply and stop.

## Definitions used on the page

**Tier is depth in the chain, nothing else.** Tier 1 sells directly to the target. Tier 2 sells to a tier-1 supplier. Importance is a separate attribute.

**Importance and dependency: one threshold table.** Defaults, labelled as such on the page.

| Label | Supplier's importance to the target | Customer's importance to the target | A counterparty's dependency on the target |
|---|---|---|---|
| HIGH | ≥ 15% of target cost of revenue, or the target's filings call it a single source | ≥ 15% of target revenue | Target is > 20% of its revenue |
| MED | 5-15%, or few qualified alternatives | 5-15% | 10-20% |
| LOW | < 5% and multiple alternatives | < 5% | < 10% |

Where no share is known, importance is assigned from the qualitative evidence (single source, custom part, long qualification) and the basis is stated. Input criticality and switching cost for customers are qualitative HIGH / MED / LOW judgments, each with a few words of basis: HIGH means no drop-in alternative and a long requalification; LOW means a commodity with several qualified suppliers.

**Metrics** (LTM, gross margin, inventory days, net debt, currency handling) follow `../metrics-definitions.md`.

## 1. Company Setup

Run the standard company setup (`../data-access.md` Section 1.2). If `knowledge/{TICKER}/supply-chain.md` or `industry.md` exists, treat its relationships as leads to verify, never as a source of figures. Check `reports/` for a `/bom` output on this ticker and reuse its supplier list as leads under the reuse rule (`../data-access.md` Section 7).

Apply the sector rule above before pulling data.

## 2. Target Financials

Display window: 8 quarters. Pull window: 8 quarters (no YoY growth is shown; LTM figures are for the latest quarter only; inventory days a year earlier need the quarter four back, which is inside the window).

Pull revenue, cost of revenue, gross profit, net income and total inventory, plus the raw-material, work-in-process and finished-goods balances if the company reports them. Compute LTM revenue, LTM cost of revenue (the denominator for supplier shares), gross margin and inventory days.

## 3. Identify Suppliers

Work through these in order and stop when the stop rule is met.

1. **Read the target's filings** (`../metrics-definitions.md` Section 7): Item 1 (Business) and Item 1A of the latest 10-K for manufacturing partners, sourcing and single-source language, and the concentrations note. The latest earnings call transcript often names suppliers when supply is tight.
2. **Phrase searches**, only for what the sections did not answer, one phrase and one quarter per call, within the search budget in `../data-access.md` Section 8.3. Use filing wording: "single or limited sources", "outsourcing partners", "manufacturing purchase obligations", "sole-sourced".
3. **Expert calls (optional).** Call `get_expert_call_transcripts(company_id)` once for the target (`../data-access.md` Sections 1.8 and 8.4) and keep the result for Step 4. Relationships an expert names are leads to verify, not established facts.
4. **Web**, under `../data-access.md` Sections 2.5 and 8.6: company supplier lists and responsibility reports on the company's own site, and trade press relaying a named primary source. Do not run generic "key suppliers" queries.

Typical categories to check, as a prompt for what to look for and not a list of answers: contract manufacturing and assembly; the highest-value components or raw inputs; capital equipment; logistics; licensed intellectual property; and energy or commodities where they are a large share of cost.

For each supplier record what it supplies (specifically), the source of the relationship, and the sourcing status.

## 4. Identify Customers

1. **Read the target's filings**: the concentrations or segment note for customers above 10% of revenue, Item 1 for channels and end markets, and the revenue note for distribution arrangements.
2. **Phrase searches** for what remains: "accounted for more than 10%", "indirect distribution channels", "significant customer".
3. **Expert calls**: reuse the Step 3 result for named customers, share of wallet and switching.
4. **Web**, same rules.

If the target sells to consumers through channels, the customers are the channels. If it discloses a concentration figure without naming the customer, record it as an unnamed customer with the figure.

## 5. Size the Relationships and Pull Counterparty Data

Look up each company with its own `discover_companies` call and confirm the returned name. Counterparty prices and market caps are not needed: the page sizes relationships against revenue and cost of revenue.

**For each covered company**, pull the same 8 calendar quarters as the target: revenue, gross profit, net income, total inventory, and the inventory split if reported. Record the reporting currency and unit. Check the first cash-flow or inventory pull for the conventions in `../metrics-definitions.md` (Sections 2, 8 and 9).

**Share figures, in order of preference:**
1. **Disclosed by the target** (rare): cite it.
2. **Disclosed by the counterparty**: read the counterparty's own concentrations note for the share of its revenue from the target. Foreign filers often report a largest customer without naming it: record the figure, say the customer is unnamed, and treat the link to the target as an estimate unless a permitted source confirms it.
3. **Estimated share of target cost of revenue**: `supplier's disclosed share of its revenue from the target × supplier LTM revenue ÷ target LTM cost of revenue`, both in one currency. Show the arithmetic in the detail section and mark it `~` and "est.". State these caveats wherever such an estimate appears:
   - **Pass-through.** A contract manufacturer's revenue includes components it buys on the target's behalf, so its share overlaps the component suppliers' shares. Estimated shares are never summed.
   - **Not all of it is cost of revenue.** Some of what the target buys is capital equipment or operating expense.
   - **Currency and calendar.** Convert at a stated rate and date, and align both companies on the same four calendar quarters.
4. **Otherwise "not disclosed".** Do not derive a share from analyst commentary or from an unsourced web figure.

For customers, the mirror estimate (`target sales to the customer ÷ customer cost of revenue`) is shown only when the target discloses its sales to that customer.

**Inventory.** Report each company's own inventory and inventory days, and the split where disclosed. A change is read as that company's own signal (its finished goods building, its raw materials running down). It is never attributed to one counterparty.

## 6. Assemble

Read `references/data-assembly.md`. Build the JSON, run its checks, and save it to `reports/{TICKER}_supply_chain.json`. Process pulled data with a script (`../data-access.md` Section 8.1) so every figure keeps its `id`.

## 7. Analyze

- **Upstream exposure (a demand shock at the target).** For each covered supplier: dependency on the target, gross margin as a proxy for operating leverage, its own inventory days against a year earlier, and whether it could replace the demand. Assign an overall exposure with a stated basis.
- **Downstream exposure (a supply disruption at the target).** For each covered customer: its share of the target's revenue, input criticality, switching cost and named alternatives. Assign an overall exposure. Do not compute "revenue at risk" or an "inventory buffer": neither can be derived from this data.
- **Asymmetry.** Identify where one party needs the other far more than the reverse. That is where pricing power and allocation priority sit, and it is usually the finding the bottom line should lead with.
- **Bottom line** (`../design-system.md` Bottom Line Block): one sentence on where the dependency and the leverage sit, three supporting figures, and what would change the view.

These analyses are structural. What a specific company's latest results imply for the others belongs to `/read-across`.

## 8. Build the Dashboard

**Read `references/document-structure.md` and `references/dashboard-css-js.md` in full first.**

1. Copy the `<style>` block of `../report-template.html` verbatim and append the dashboard CSS.
2. Write every section in `references/document-structure.md`, in order, as static HTML generated by a script from the JSON, ending with Next steps (`../data-access.md` Section 7) and the footer. Reported figures are citation links; estimates carry `~`, "est." and their method; missing facts read "not disclosed".
3. Add the JavaScript from `references/dashboard-css-js.md` and fill `NET.nodes` and `NET.edges`.

**DOM safety.** JavaScript never writes HTML strings: no `innerHTML`, `outerHTML` or `document.write`. The supplied script only draws on the canvas and moves existing elements, so nothing needs to be constructed. If you add anything, use `createElement`, `textContent`, `setAttribute` and `appendChild`.

**Run the Final Checks in `../design-system.md` before saving.** For this dashboard, check 7 reads: the detail charts plot only values in their tables, and the chain map shows only relationships that appear on the cards. Also confirm:
- every figure is in one of the three states, and no cell holds an unsourced number;
- the exposure matrices have no "revenue at risk" or "inventory buffer" column;
- no disclosed share exceeds 100% and estimated cost-of-revenue shares are not summed anywhere;
- every card and map node with detail opens its section, and the print preview includes the appendix;
- no inline `font-size` and no font size outside the template's scale.

Save both files and tell the user where the HTML report was saved.

Summarize with a critical lens: the largest dependency on each side and whether it is disclosed or estimated; the most one-sided relationship and who holds the leverage; any single-source dependency the filings name; what the counterparties' own inventory trends say; and how much of the map rests on estimates or could not be sourced. If most relationships are named-only, say that the map is a list of relationships with little that can be sized, and that `/bom` or user-supplied procurement data would be needed to go further.
