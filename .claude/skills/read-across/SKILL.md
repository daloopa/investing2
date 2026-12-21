---
name: read-across
description: "Read-across from one company's latest results to its suppliers, customers and peers. Use when asked what a company's earnings mean for other companies. Don't use for analysis of the reporting company itself (earnings-review), a supply chain map without a results event (supply-chain), or a general sector comparison (industry)."
argument-hint: TICKER
---

Build a read-across analysis from the latest earnings report of the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (data access and citations), `../design-system.md` and `../report-template.html` (report format), `../earnings-methods.md` (ingestion gate, earnings dates, price reaction, guidance pairing, transcript reading), `../metrics-definitions.md` (pull windows, which filing sections to read) and `../kpi-taxonomy.md` (which KPIs to look for).**

When one company reports, it reveals information about the companies it buys from, sells to and competes with. This skill takes the reporter's results, guidance and commentary and turns them into a ranked list of implications for related companies: direction, magnitude, confidence, and the KPI to watch at each related company's next report. The names that have **not yet reported** this cycle are the actionable ones.

This skill owns outbound read-throughs (`../earnings-methods.md` Section 9). Other skills summarize in two or three lines and point here.

## 1. Company Setup and Ingestion Gate
Run the standard company setup for the reporter (`../data-access.md` Section 1.2). Then run the ingestion gate in `../earnings-methods.md` Section 1: confirm that the quarter being read across is in Daloopa, or work from the filed release with figures labelled "(per filing)", or stop.

The reporter's `latest_calendar_quarter` is the **reference quarter**. Record the filing date of its results release as the release date `D` (`../earnings-methods.md` Section 2).

## 2. Reporter's Results
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from the reference quarter (`../metrics-definitions.md` Section 1). If cash-flow items are pulled, run the year-to-date check in Section 2 of that file first.
- Pull: revenue, gross margin, operating income and margin, diluted EPS; **segment and geographic revenue** (every segment is a potential channel); and the series that transmit to other companies, chosen with `../kpi-taxonomy.md`:

| Signal | What to pull | Travels to |
|---|---|---|
| Demand | Backlog, bookings, book-to-bill, RPO, units, shipments, volumes | Peers, suppliers |
| Pricing | ASP, price / mix, take rate, ARPU | Peers, customers |
| Spending | Capex, purchase obligations, R&D, content spend | Suppliers |
| Inventory | Inventory by stage where disclosed, days of inventory, channel inventory | Suppliers |

- **Guidance:** pull the guidance series for the next quarter and full year, plus the prior quarter's guidance for the same target periods. Pair guidance with actuals, and classify raise / cut / maintain, by `../earnings-methods.md` Section 5.

For every series compute year-over-year growth and the change in growth versus the prior quarter (percentage points for growth, bps for ratios), labelled "(calc.)".

## 3. Reporter's Commentary
Read the reference quarter's earnings call transcript in full, and the results press release, by the method in `../earnings-methods.md` Section 7. Take from them what management said about end-market demand, supply and lead times, pricing and input costs, capex and spending plans, inventory and channel, competition and share, and any supplier, customer or competitor named.

Use the capped fallback searches in that section only for a specific phrase in the prior quarter (for example to confirm that a capex plan changed).

Distill **8-15 reporter datapoints**: discrete, sourced facts, each tagged with the channel it travels through (supplier / customer / peer) and its type (number / guidance change / commentary). Numbers outrank commentary.

**Expert calls (optional):** per `../earnings-methods.md` Section 8. Use them only to identify or weight relationships, labelled as expert opinion and cited per `../data-access.md` Section 1.8.

## 4. Identify the Related Set
Build the list from these sources, in this order:

1. **Knowledge base and prior work.** `knowledge/{TICKER}/supply-chain.md` and `industry.md` if present (names only; every figure is pulled fresh), and a `/supply-chain` or `/comps` output that passes the reuse rule (`../data-access.md` Section 7).
2. **The reporter's 10-K.** Read Item 1 and the concentrations or segment note (`../metrics-definitions.md` Section 7) for named suppliers, customers and competitors.
3. **Peers** from `discover_companies(industry_id=...)`, by the peer rules in `../data-access.md` Section 8.5. Reuse the `/comps` peer set where one is recorded.
4. **Named counterparties** from the Step 3 transcript.
5. **Web search**, only to fill a gap, under `../data-access.md` Sections 2.5 and 8.6. Attribute each relationship.

A relationship that rests only on reasoning about the business model, with no filing, transcript or permitted source naming it, is labelled "inferred relationship" and capped at Low confidence.

Classify each related company:

| Category | Definition | What transmits |
|---|---|---|
| **Supplier** | Sells inputs, equipment or services to the reporter | Reporter's capex, purchase commitments, inventory build or draw, unit volumes |
| **Customer** | Buys the reporter's output | Reporter's pricing, supply availability, lead times, product roadmap |
| **Peer** | Competes for the same end demand | Reporter's end-market growth, pricing, share commentary, guidance tone |

Look up each candidate with `discover_companies`, one name per lookup, checking the returned name. Keep those Daloopa covers: target **8-12 names**. List private or uncovered names under "Not covered" with one qualitative line each.

## 5. Related Company Exposure
For each covered related company:
- Pull 8 quarters (12 where a year-over-year rate is shown for all 8) of revenue, gross margin, the segment exposed to the reporter, and the KPI that mirrors the reporter's datapoint (reporter's capex ↔ supplier's equipment bookings or backlog; reporter's units ↔ supplier's shipments; reporter's ASP ↔ peer's ASP; reporter's inventory ↔ supplier's inventory and receivables). Use the comparable-company tools (`../data-access.md` Section 8.5) for the common lines.
- Its latest guidance for the upcoming period.
- **Disclosed concentration:** read the concentrations note or Item 1 of the related company's latest 10-K for any statement naming the reporter or giving a largest-customer percentage.

**Exposure sizing. Three cases, and no others:**

| Case | What to show |
|---|---|
| **Disclosed** — the related company (or the reporter) states the relationship's size | The disclosed figure, cited. A dollar translation is allowed: disclosed share × the related company's reported revenue, labelled "(calc.)". |
| **Not disclosed, relationship confirmed** | Direction, plus a range labelled "assumption" with its basis in one line (for example "assumed 5-15% of segment revenue; the company lists the reporter among its principal customers without a figure"). No point estimate, no dollar figure, no percentage of the related company's guide. Confidence capped at Medium. |
| **Inferred relationship** | "Exposure not disclosed". Direction only. Confidence Low. |

Never multiply a reporter spending line by a share you chose in order to produce a dollar impact.

**Reported status.** Determine from filing dates whether each related company has released results for the reference quarter (`../earnings-methods.md` Section 2), and label the status "per Daloopa coverage as of {date}".
- **Already reported:** the read is a cross-check. Does what it reported agree with the reporter's datapoints?
- **Not yet reported:** the actionable set. Give its next report date only if the company has announced it.

Batch the calls and run the related companies in parallel.

## 6. Price Reaction
One batched `get_stock_prices` range around the reporter's release date `D`, for the reporter and every covered related company. Compute each move by the convention in `../earnings-methods.md` Section 3, and state the convention in the report.
- Show each related name's move and its move relative to the median of the related set.
- **Contamination:** flag any related name whose own results release falls inside the window, and exclude it from the median. Its move is about its own print.

A related name that already moved in line with the read has less left. One that has not moved, or moved the other way, is where the read has the most value.

## 7. Build the Read-Across
For each related company, link specific reporter datapoints to its exposure and assign:
- **Direction:** Positive / Negative / Neutral / Mixed.
- **Magnitude:** High / Medium / Low, from the exposure case in Step 5 and the size of the reporter's surprise. Only a disclosed exposure can be High.
- **Confidence:** High (disclosed exposure and a hard number from the reporter) / Medium (confirmed relationship without a disclosed size, or commentary only) / Low (inferred relationship).
- **Mechanism:** one sentence on how the signal transmits, and the expected lag.
- **Watch item:** the specific KPI, by name, at the related company's next report, and the level that would confirm or refute the read.

**Discipline rules:**
- **Peers cut both ways.** A strong print is positive for a peer if the end market is growing, and negative if the reporter is taking share. Decide from the reporter's share commentary and both companies' growth over the last four quarters, and say which reading you chose and why.
- **Mind the lag and the inventory.** A supplier's revenue leads the reporter's capex and cost of revenue by weeks to quarters. If the reporter is drawing down component inventory, supplier demand is weaker than the reporter's sell-through implies, and the reverse.
- **Reported numbers win.** If a related name already reported and its numbers contradict the read, trust its numbers and explain the divergence (timing, mix, share).
- **Neutral is a valid answer.** Do not manufacture a call for every name.
- **Company-specific is not industry-wide.** An execution issue, a product cycle or a one-time item at the reporter does not read across to peers.

Rank by magnitude and confidence together, not-yet-reported names first within ties.

## 8. Save Report
Save to `reports/{TICKER}_read_across_{YYYYQn}.html`, where `{YYYYQn}` is the reference quarter, with the quarter tag in the `<head>` (`../earnings-methods.md` Section 10). Write the HTML from `../report-template.html` per `../design-system.md`. This report compares companies, so its cross-company tables use calendar labels; the reporter's own results table uses its fiscal labels.

Report outline:
1. **Title and meta line**: "{Company} ({TICKER}) — Earnings Read-Across", date, reference quarter (fiscal and calendar), release date, which documents were read in full.
2. **Bottom-line block**: the call is the single strongest read among not-yet-reported names (or that the print carries little information for anyone else); the three bullets are the cited reporter datapoints behind it; the flip line names what would change it.
3. **What {TICKER} reported**: one results table (headline, segments and the transmitting series, 8 quarters with year-over-year sub-rows) and one guidance table (item, target period, prior guide, current guide, change). One commentary block.
4. **Reporter datapoints**: a prose table (`class="text"`) of the 8-15 datapoints with type, channel and source.
5. **Ranked read-across**: one table: rank, company, relationship, exposure (disclosed figure / assumed range / not disclosed), direction, magnitude, confidence, status, price move, relative move, watch item. Contaminated moves are marked.
6. **Suppliers, Customers, Peers**: per company, the datapoints linked, the mechanism and lag, the exposure evidence with citation, and the watch item. Peers add the end-market versus share-shift reading.
7. **Cross-check: names that already reported**: what the read implies, what the company reported, agree or not.
8. **Expert views** (only if used), **Not covered**, and **Caveats** (assumed ranges, inferred relationships, lag assumptions).
9. **Next steps**, then the footer.

**Charts**, inline SVG built by script per `../design-system.md` (Charts in HTML Reports):
1. **Price reaction**: sorted horizontal bars of the move over the reaction window for the reporter and each related company, green or crimson by sign, not-yet-reported names marked, contaminated names shown in gray.
2. **The reporter's key transmitting metric** (for example capex or the relevant segment's revenue): bars for 8 quarters with a year-over-year growth line.

**Next steps.** Choose 2-3 from `../data-access.md` Section 7: for example `/earnings-prep` on the top not-yet-reported name, `/supply-chain` for the full relationship map, `/expert-synthesis` to test a low-confidence read.

Run the Final Checks in `../design-system.md` before saving.

Tell the user where the report was saved. Then give the two or three strongest reads among names that have not yet reported, each with direction, the datapoint behind it and the KPI to watch; any already-reported name whose results contradict the reporter; and where the price reaction suggests the market has or has not applied the read. A read built on an undisclosed exposure and management commentary is a hypothesis: label it that way. If the quarter carries little information for anyone else, say so.
