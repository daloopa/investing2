---
name: sotp
description: "Sum-of-the-parts valuation with segment multiples, conglomerate discount and stub analysis. Use when asked to value a multi-segment company by its parts or to assess a break-up. Don't use for single-segment companies, a whole-company DCF (dcf), or a summary across several valuation methods (football-field)."
argument-hint: TICKER
---

Build a sum-of-the-parts (SOTP) valuation for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below), `../metrics-definitions.md` (pull windows, EBITDA, reading filings) and `../kpi-taxonomy.md` (operating KPIs).**

SOTP values each business as if it traded separately, then compares the total with the market price. It is useful when segments differ enough in growth, margin or capital intensity that one blended multiple misprices the whole. `../valuation-conventions.md` ("Conventions") defines the share count, EV bridge and multiples; this skill applies them to the target and to every peer alike.

## 1. Setup, Applicability and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2).

**Segment discovery.** Use `discover_company_series` for the segment series (search "segment", then the names of the business lines once known), and read the segment note of the latest 10-K (`../metrics-definitions.md` Section 7). List the reportable segments exactly as the company reports them, with the name and definition of its segment profit measure.

- **Single reportable segment: stop.** Tell the user SOTP does not apply and suggest `/dcf` or `/comps`. Do not invent segments from product or geographic revenue lines that have no reported profit. Write no report.
- **Segment revenue but no segment profit:** continue, valuing those segments on EV/Sales only, and flag the lower confidence.

**Sector gate (Conventions §1), applied per segment:**
- An **operating segment** is valued as an enterprise value.
- A **financial segment** (lending, insurance, asset management, a captive finance arm) is valued as **equity**, on P/E or P/TBV of segment earnings or segment equity. Its funding debt and finance receivables are excluded from the consolidated bridge in Step 6, with the amounts stated.
- If **every** segment is financial, the whole SOTP is on an equity basis: there is no EV, no corporate-cost multiple on EBITDA, and no stub on EV. Say so.

## 2. Data Pull
**Display window: 8 quarters. Pull window: 12 quarters** back from `latest_calendar_quarter`. Check cash flow items for year-to-date reporting (`../metrics-definitions.md` Section 2).

- **Per segment:** revenue; segment profit; segment D&A, capex and assets where disclosed; segment KPIs from the `../kpi-taxonomy.md` row for that segment's business model
- **Consolidated:** revenue, operating income, D&A, stock-based compensation, net income; unallocated corporate costs, eliminations, and the company's reconciliation from total segment profit to consolidated operating income
- **Balance sheet (latest quarter-end):** every EV bridge item (Conventions §3); equity-method and other long-term investments; pension deficit; for a financial segment, its debt and finance receivables
- **Shares and price:** share-count inputs (Conventions §2) and the latest close (`../data-access.md` Section 1.7)

Compute LTM for every flow item. Reconcile in the script: segment revenue plus eliminations equals consolidated revenue, and segment profit less corporate costs equals consolidated operating income. If either is off by more than 1%, find the missing line before continuing.

## 3. Segment EBITDA and Allocations
Segment EBITDA is rarely reported. Build it and label every allocation as an estimate.

- **D&A:** use disclosed segment D&A. If not disclosed, allocate consolidated D&A by segment assets, else by segment capex, else by revenue, labelled "(est., allocated by {basis})".
- **Segment EBITDA** = segment operating income + segment D&A.
- **Stock-based compensation:** the definition of EBITDA in `../metrics-definitions.md` leaves SBC in as an expense. If the company's segment profit measure excludes SBC, allocate consolidated SBC by revenue and deduct it, so segment EBITDA is on the same basis as the peer EBITDA in Step 5. Show the before and after.
- **Corporate costs** stay on their own line. Do not spread them across segments.

Show a table per segment: LTM revenue, YoY growth, operating income and margin, D&A, EBITDA and margin, share of total revenue and of total EBITDA.

## 4. Pure-Play Peer Sets
`/comps` owns the company-level peer set (Conventions §9). SOTP needs something different, a pure-play set per segment, and states that this is a deviation and why.

For each segment choose 3-5 public companies whose business is predominantly that segment's activity:
- Find candidates from Daloopa, not from memory: look up one known pure play for the activity, take its `industry_id`, and list that industry with `discover_companies(industry_id=...)`. Reuse names from a fresh `/comps` sidecar where they fit.
- At least about 70% of a peer's revenue comes from the comparable activity, and its business model matches (subscription or transactional, asset-heavy or asset-light), not just the end market.
- Prefer comparable scale and growth; note when the only pure plays are much smaller or faster-growing.
- If no true pure play exists, say so, use the closest set and widen the range.

Give one line per peer on why it was chosen. A wrong peer set is the main way SOTP produces a wrong answer.

## 5. Peer Multiples
For every peer pull the last 4 quarters ending at the common calendar quarter (Conventions §4, calendarization): revenue, operating income, D&A, net income, diluted EPS, and the full set of bridge items and share inputs. Get all peer prices in one `get_stock_prices` call.

Compute each peer's EV and multiples exactly as in Conventions §3 and §4, **on the same bridge used for the target in Step 6**. A short bridge for peers and a full bridge for the target would understate the peer multiples and then deduct the target's extra claims a second time. Apply the NM and statistics rules there.

**Valuation metric per segment:**
- Profitable, mature operating segments: EV/EBITDA
- High-growth or loss-making segments: EV/Sales
- Capital-intensive segments whose D&A burden differs widely from peers: EV/EBIT
- Financial segments: P/E or P/TBV (equity basis)

**Range per segment:** low = peer 25th percentile; high = 75th percentile; base = the median, moved within that range for the segment's growth and margin relative to the peers, with the adjustment and reason stated. A segment does not earn a premium multiple because management calls it a growth business: its reported growth and margins must earn it. Add NTM multiples only with sourced consensus, in separate columns.

## 6. Value Each Part and Bridge to a Share Price
- **Operating segments:** segment EV (low, base, high) = LTM segment metric × multiple.
- **Financial segments:** segment equity value = LTM segment earnings × P/E, or segment equity × P/TBV. Added after the bridge, not before.
- **Corporate costs:** a negative value = LTM unallocated corporate expense × the blended base EV/EBITDA multiple (segment-EBITDA-weighted). A standalone segment would carry some of this cost itself; show the result with 100% and with 50% capitalized.
- **Non-operating assets and claims:** the Conventions §3 bridge in reverse, item for item, including the stated adjustments. Listed equity stakes at market value (shares held × price, with the filing cited for the count); unlisted and equity-method investments at carrying value, labelled; a tax haircut on any stake where a sale would trigger a material gain, with the rate stated. Debt and receivables belonging to a financial segment are excluded here because that segment was valued as equity.

Bridge, shown for low, base and high:
1. Sum of operating segment EVs
2. Less capitalized corporate costs = operating EV
3. Reverse bridge (Conventions §3) = equity value of the operating businesses
4. Plus equity value of financial segments = total equity value
5. Divided by diluted shares (Conventions §2, at the implied price) = SOTP value per share

## 7. Conglomerate Discount and Stub Analysis
**Discount.** `1 − latest close ÷ SOTP base value per share`. A negative figure means the stock trades above its parts. Also compare the consolidated LTM EV/EBITDA with the segment-EBITDA-weighted peer multiple.

**Stub.** "Current EV" is the company's EV from the Conventions §3 bridge at the latest close, the same bridge and the same exclusions as Step 6, less the equity value of any financial segments. For each operating segment in turn:
- `Stub value = current EV − (base EV of all other operating segments − capitalized corporate costs)`
- `Implied multiple = stub value ÷ that segment's LTM metric`

Report which segment the market is implicitly valuing at zero, below zero, or well below its peer range. Run the stub the way a skeptic would: value the highest-quality segment at its peer median and see what is left for the rest.

**Is the discount justified?** Not every discount is an opportunity. Check for shared costs a breakup would expose, tax leakage on a sale or spin, a record of redeploying cash from the strong segment into the weak one, intersegment revenue that would not survive separation, and a controlling holder or structure that makes separation unlikely.

Evidence comes from the segment note and Item 1 already read, then at most a few phrase searches, one phrase and one quarter per call (`../data-access.md` Section 8.3): "strategic review", "spin-off", "strategic alternatives", "intersegment".

**Expert calls (optional):** per `../data-access.md` Sections 1.8 and 8.4, for how dependent the segments are on each other and whether one could stand alone.

**Catalyst.** Name the specific event that would force the market to value the parts (spin, sale, partial IPO, better segment disclosure, activist involvement, the weak segment reaching breakeven), whether there is evidence it is in motion, and how long the discount has persisted. A discount with no catalyst can last indefinitely. Outside precedents follow `../data-access.md` Section 2.5.

## 8. Sensitivity
- **Multiple grid:** for the two largest segments, segment A's multiple in rows and segment B's in columns, each cell the SOTP value per share. Mark the base case and the current price.
- **Contribution table:** each part's base value per share and share of the total. If one segment is more than 70% of the value, say that this is in effect a single-business valuation and the multiple on that segment is the whole question.

## 9. Save Report and Sidecar
Write `reports/{TICKER}_sotp.html` from `../report-template.html` as described in `../design-system.md`, generated by a script from the pulled data.

Report outline:
1. Title "{Company} ({TICKER}) — Sum-of-the-Parts Valuation", meta line, bottom-line block. The call states SOTP value against the price and whether there is a real SOTP argument; the bullets are the mispriced segment, its stub multiple against peers, and the discount.
2. **Summary table:** SOTP value per share (low, base, high), current price, implied discount or premium.
3. **Segment financials (8 quarters plus LTM):** revenue, YoY growth, segment profit, margin and key KPIs per segment.
4. **Segment EBITDA build:** the Step 3 table with allocation bases, estimates labelled, and the reconciliation to consolidated.
5. **Peer sets and multiples:** one table per segment (peer, why chosen, EV, the chosen multiple, LTM growth, margin), with median, quartiles and `n`.
6. **Segment valuation:** each part's metric, LTM value, multiple (low, base, high), value, base value per share and share of total.
7. **Valuation bridge** for low, base and high. **Chart 1:** waterfall of the base bridge per share, with a line at the current price. **Chart 2:** range bar of low to high SOTP value with the base marked, against the current price.
8. **Conglomerate discount**, **stub analysis** table (segment, value of everything else, stub value, implied multiple, peer range), **is the discount justified**, **catalysts**.
9. **Sensitivity** grid as a heatmap table, contribution table, expert views if available, key assumptions and risks (peer selection, allocations, corporate-cost treatment, stake valuation).
10. **Next steps**, chosen from the findings: for example `/activism` if the discount has no catalyst, `/football-field`, `/comps`.

Write the sidecar `reports/{TICKER}_sotp.json` per Conventions §12, with one `methods` entry "SOTP" (low, base, high per share, `"basis": "minority, LTM"`), and under `assumptions` each part's metric, multiple and value, the corporate-cost treatment, and each segment's peer set.

Run the Final Checks in `../design-system.md` before saving. For this skill also assert in the script: the segment reconciliations in Step 2 hold; the bridge foots to the value per share at low, base and high; target and peer EVs use the same bridge items; the stub values plus the other parts sum to current EV.

Tell the user where the report and sidecar were saved. Summarize SOTP value against the current price, which segment the market is undervaluing or assigning no value, and whether a real catalyst exists. Be direct about weak points: if the discount depends on a generous multiple for one segment, or on allocations you had to estimate, say so. If the parts are worth no more than the whole, say there is no SOTP argument for the stock.
