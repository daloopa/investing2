# Auto-generated MCP prompt functions from .claude/skills/
# Source: https://github.com/daloopa/investing
#
# Each function returns a prompt string that instructs an LLM to perform
# the same analysis as the corresponding Claude Code skill, using only
# Daloopa MCP tools (no file system, no infra scripts).
#
# Skills converted: earnings_review, earnings_flash, earnings_prep, tearsheet, industry,
#   bull_bear, guidance_tracker, inflection, capital_allocation, dcf, comps,
#   precedent_transactions, supply_chain, unit_economics, working_capital,
#   research_note, build_model, comp_sheet, ib_deck, initiate,
#   port_replicate_model, fix_debug_audit,
#   activism, buyer_universe, call_diff, credit, expert_synthesis, football_field, forensic,
#   lbo, merger_model, read_across, reverse_dcf, screen, sotp, bom, profile, thesis_tracker,
#   knowledge_base (added 2026-12-10 from the investing2 skills; v2 shared blocks)
# Skipped: setup (interactive setup wizard — not an analytical skill)
# Skipped: update (requires prior context JSON from file system — not portable to MCP prompt)
# Shared references inlined: data-access.md, design-system.md, modeling-conventions.md,
#   fix-debug-audit/references/model-checks.md; v2 blocks also inline report-template.html,
#   metrics-definitions.md, earnings-methods.md, valuation-conventions.md, kpi-taxonomy.md
# Date: 2026-05-21 (source quality policy added 2026-07-22; expert call transcripts added 2026-10-29;
#   workbook-edit skills added 2026-11-06; 17 investing2 skills added 2026-12-10)

from app.daloopa_mcp import daloopa_mcp

# ============================================================================
# Shared prompt blocks — composed into per-skill prompts via f-strings.
# At runtime each function's f-string interpolates the relevant blocks
# to build a self-contained prompt the LLM receives.
# ============================================================================

_DALOOPA_TOOLS = """\
## Daloopa MCP Tools

| Operation | Tool |
|---|---|
| Find company by ticker/name | `discover_companies(keywords=["TICKER"])` → returns `company_id`, `latest_calendar_quarter`, `latest_fiscal_quarter` |
| Find available series/metrics | `discover_company_series(company_id, keywords, calendar_periods)` |
| Pull financial data | `get_company_fundamentals(company_id, calendar_periods, series_ids)` |
| Search SEC filings | `search_documents(keywords, company_ids, calendar_periods)` |
| Get stock prices (OHLCV) | `get_stock_prices(company_ids, dates?, start_date?, end_date?)` |
| Get expert call transcripts (optional, firm-gated) | `get_expert_call_transcripts(company_id)` — see Expert Call Transcripts |
"""

_PERIOD_DETERMINATION = """\
## Period Determination

After `discover_companies`, capture `latest_calendar_quarter` and `latest_fiscal_quarter`. Use `latest_calendar_quarter` to calculate all period arrays:

| Need | Calculation |
|---|---|
| Last 4 quarters | Work backward 4Q from `latest_calendar_quarter` |
| Last 8 quarters | Work backward 8Q from `latest_calendar_quarter` |
| Last 10 quarters | Work backward 10Q from `latest_calendar_quarter` |
| Last 4Q + YoY | 8 quarters: latest 4 + same 4 one year prior |
| Document search (recent) | Latest 2 quarters from `latest_calendar_quarter` |

Example: if `latest_calendar_quarter` = "2025Q4", last 8Q = ["2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4"]

**NEVER assume the current calendar date determines the latest available quarter — always use the field returned by `discover_companies`.**

## Section 1.7: Stock Price Conventions

`get_stock_prices` returns daily OHLCV (open, high, low, close, volume) data. Use it for current quotes, historical price context, valuation multiples, and post-earnings price reactions.

**Parameter usage — use `dates` OR `start_date`/`end_date`, not both:**

| Use Case | Parameters | Example |
|---|---|---|
| **Spot / current price** | `dates=[TODAY-2, TODAY-1, TODAY]` — pass 3 recent calendar days to guard against weekends/holidays. Use the most recent returned. | `dates=["2026-05-19", "2026-05-20", "2026-05-21"]` |
| **Quarter-end prices (for multiples)** | `dates=[list of quarter-end dates]` — Q1→YYYY-03-31, Q2→YYYY-06-30, Q3→YYYY-09-30, Q4→YYYY-12-31 | `dates=["2025-12-31", "2026-03-31"]` |
| **Post-earnings reaction** | `start_date` 1 day before earnings, `end_date` 2-3 days after | `start_date="2026-01-28", end_date="2026-01-31"` |
| **Historical range** | `start_date` / `end_date` for a continuous period | `start_date="2025-01-01", end_date="2026-05-21"` |

**Batch all company_ids into one call** when fetching prices for multiple peers — don't make separate calls per company.

**Computing valuation multiples from stock prices + fundamentals:**
- P/E = Close price × Diluted shares / Net income (trailing 4Q)
- EV/EBITDA = (Market cap + Debt - Cash) / EBITDA (trailing 4Q)
- Use quarter-end close prices matched to the corresponding quarter's fundamentals

### Fiscal Year Context
- **Single-company analysis**: Use `fiscal_period` labels when presenting data (e.g., "FQ1'26" for Apple's Oct-Dec quarter).
- **Multi-company comparison**: Use `calendar_period` labels to normalize across different fiscal year ends.
- **API input is always calendar quarters** — never pass `latest_fiscal_quarter` values to the API. Always calculate period arrays from `latest_calendar_quarter`.
"""

_CITATIONS = """\
## Citation Requirements (MANDATORY)

Every Daloopa-sourced figure MUST include a citation link. No exceptions.

Format: `[$X.XX million](https://daloopa.com/src/{fundamental_id})`

- Capture `fundamental_id` (the `id` field) from every `get_company_fundamentals` response
- Carry IDs through to ALL output — tables, prose, computations
- Computed values (margins, growth rates) cite their underlying inputs
- Document citations: `[Document Name](https://marketplace.daloopa.com/document/{document_id})`
"""

_EXPERT_CALLS = """\
## Expert Call Transcripts (Optional)

`get_expert_call_transcripts(company_id)` returns expert call interviews for a company — Q&A sessions with former employees, suppliers, customers and industry insiders, sourced from BlueHeron. It is only available when the user's firm has the feature enabled. Pull from BOTH `search_documents` (what management says) and expert calls (what insiders say).

**Never block on it.** Call it once per company where the steps ask for it. If the tool is not in your tool list, the call errors, or it returns a message string instead of a list (feature not enabled, no calls found, request failed), skip expert calls and continue. Do not retry, do not substitute web search, and omit expert-call sections from the output rather than leaving them empty.

**Using results** — each call has `summary`, `content` (full "Q: ...\\nA: ..." transcript), `url`, `call_tone`, `interviewed_affiliation`, `call_date` (YYYY-MM-DD):
- Triage with `summary`; read `content` only for the calls relevant to the question.
- State `interviewed_affiliation` (role and tenure) so the reader can weigh credibility. When views conflict, favor the most recent `call_date` and note the disagreement.
- Expert views are personal opinion, not company guidance or fact. Label them as expert views, never use them as reported figures or calculation inputs, and corroborate with `get_company_fundamentals` / `search_documents` where possible — call out where experts confirm or contradict management and the numbers.

**Citation (MANDATORY, no exceptions):** whenever you show ANY content from a transcript — quote, paraphrase, summary or a single insight — cite that call's `url` inline:
`[Expert call: {interviewed_affiliation}, {call_date}]({url})`
Never show transcript content without its BlueHeron link. Never alter or fabricate a URL.
"""

_NUMBER_FMT = """\
## Number Formatting

| Type | Format | Example |
|------|--------|---------|
| Currency (large) | `$X.Xbn` or `$X,XXXmm` | `$95.4bn`, `$2,345mm` |
| Currency (small) | `$X.XX` or `$X,XXX` | `$6.08`, `$1,234` |
| Percentages | One decimal + `%` | `42.3%` |
| Multiples | One decimal + `x` | `8.5x EV/EBITDA` |
| Growth rates | Signed + `%` + context | `+12.3% YoY` |
| Basis points | Signed + `bps` | `+150bps` |
| Share counts | `X.XXbn` or `X,XXXmm` shares | `15.33bn shares` |

Right-align all numbers in tables. Never display raw unformatted numbers.
"""

_TABLE_CONV = """\
## Table Conventions

- **Columns** = time periods (left to right, chronological)
- **Rows** = metrics (grouped by category: P&L, margins, per-share, balance sheet)
- Include YoY growth rates as sub-rows in italics
- Highlight beats/misses: `$1.52 (beat +3.2%)`
- Source row at bottom: `Source: Daloopa (company filings)`
- Group related metrics — no single-metric tables
"""

_ANALYTICAL_VOICE = """\
## Analytical Density

Every data point includes three layers:
1. **The data point** — with Daloopa citation
2. **Context** — vs. prior period, peers, guidance, consensus
3. **Implication** — margin expansion, deceleration, thesis risk

## Commentary Blocks

After every major data table, 2-3 sentence interpretation:
1. What the data shows — trend, inflection, anomaly
2. Why it matters — positioning, estimate risk, thesis confirmation
3. What to watch — catalyst, guidance change, peer divergence
4. What could go wrong — risks, sustainability

## Analyst's Perspective

Write as a long/short equity investor doing fundamental research.
- **Be critical, not promotional.** Management narratives are marketing until proven by data.
- **Challenge the numbers.** Look for quality-of-earnings issues: pulled-forward revenue, unsustainable margins, aggressive accounting.
- **Be honest about valuation.** Don't anchor to current price.
- **Flag red flags explicitly.** Deteriorating cash conversion, GAAP vs non-GAAP gaps, rising DSOs, guidance cuts disguised as conservatism.
- **Assign conviction.** Don't hedge when data is clear. Use "decelerating," "deteriorating," "unsustainable," "mispriced" when warranted.
- **Separate signal from noise.** 10bps margin fluctuation = noise; 300bps = signal.
"""

_MARKET_DATA = """\
## Market Data

Gather using the following resolution order (use the first available source):
1. **Daloopa `get_stock_prices`** — Use the Daloopa MCP tool (see Section 1.7) for OHLCV data. This is the preferred path for current price, historical prices, post-earnings reactions, and quarter-end prices for valuation multiples. Requires the `company_id` from `discover_companies`.
2. **Other MCP tools** — Check your available tools for any additional MCP server that provides market data (beta, multiples, real-time quotes). Use whatever the user has configured.
3. **Infra scripts** (project repo only) — If MCP is insufficient but `infra/market_data.py` exists, use it as a fallback for beta, pre-computed multiples, or risk-free rate (quote, multiples, history, peers, risk-free-rate subcommands).
4. **Web search** — If neither MCP nor infra scripts provide what's needed, use web search to look up beta, analyst targets, or other market context. Use only reputable sources (exchange/company data, Tier-1 financial press); never Yahoo Finance editorial, Benzinga, Seeking Alpha, Motley Fool, Zacks, TipRanks, or similar aggregators.
5. **Defaults** — If no market data source is available at all, use reasonable defaults (beta=1.0, risk-free rate=4.5%) and note the limitation. Proceed with Daloopa fundamentals only.

**Note:** `get_stock_prices` gives you raw OHLCV, not pre-computed multiples or beta. To compute P/E, EV/EBITDA, etc., combine the stock price with fundamentals from `get_company_fundamentals` (see Section 1.7). For beta, use infra scripts or web search.

Data needed:
- **Stock quote**: Current price, market cap, shares outstanding, beta
- **Trading multiples**: Trailing P/E, Forward P/E, EV/EBITDA, P/S, P/B, dividend yield
- **Historical prices**: OHLCV for trend analysis (if needed)
- **Peer multiples**: Side-by-side multiples for comparable companies
- **Risk-free rate**: 10Y Treasury yield (for WACC/DCF)
"""

_SOURCE_QUALITY = """\
**Source quality (MANDATORY for all web searches):** Use only primary sources (SEC filings, company IR pages, press releases, earnings call transcripts) and Tier-1 financial press (Reuters, Bloomberg, Wall Street Journal, Financial Times, Barron's, The Economist); reputable sector trade press only when those don't cover the topic. Never use or cite Yahoo Finance editorial content, Benzinga, Seeking Alpha, Motley Fool, Zacks, TipRanks, InvestorPlace, GuruFocus, StockTwits, Reddit or other forums, SEO content farms, or aggregators without a traceable primary source. If a claim appears only on low-quality sites, corroborate it with a primary or Tier-1 source or exclude it and note the gap. Name the source (publication + date) for every web-sourced fact.
"""

_CONSENSUS = """\
## Consensus Estimates (Optional)

When available, consensus estimates add context:
- **Consensus revenue / EPS** — beat/miss vs. Street
- **Forward estimates (NTM)** — forward P/E, forward EV/EBITDA
- **Estimate revisions** — expectations trending up/down/stable
- **Price targets** — consensus target and range

If not available, skip and note "consensus data not available."
"""

_KPI_TAXONOMY = """\
Think about what KPIs matter most for THIS company's business model:
- **SaaS/Cloud**: ARR, net revenue retention, RPO/cRPO, customers >$100K, cloud gross margin
- **Consumer Tech**: DAU/MAU, ARPU, engagement, installed base, paid subscribers
- **E-commerce/Marketplace**: GMV, take rate, active buyers/sellers, order frequency
- **Retail**: same-store sales, store count, average ticket, transactions
- **Telecom/Media**: subscribers, churn, ARPU, content spend
- **Hardware**: units shipped, ASP, attach rate, installed base
- **Financial Services**: AUM, NIM, loan growth, credit quality, fee income ratio
- **Pharma/Biotech**: pipeline stage, patient starts, scripts, market share
- **Industrials/Energy**: backlog, book-to-bill, utilization, production volumes, reserves"""

_GUIDANCE_RULES = """\
## Guidance vs Actuals Offset Rules

- **Quarterly guidance**: Q(N) guidance applies to Q(N+1) results
- **Annual guidance from Q1/Q2/Q3**: Applies to current fiscal year
- **Annual guidance from Q4**: Applies to NEXT fiscal year
- NEVER compare same-quarter guidance to same-quarter actual
"""

_HTML_TEMPLATE = """\
## HTML Report Output

**CRITICAL — OUTPUT FORMAT:**
Your response must be a **complete, self-contained HTML document** (starting with `<!DOCTYPE html>`) containing the actual financial analysis with real data from the Daloopa MCP tools.

**DO NOT** generate any of the following instead of the HTML report:
- React/JSX components or artifacts that wrap MCP calls
- JavaScript code that programmatically calls MCP endpoints
- A "MCP client" or "MCP wrapper" application
- Any code that imports React, useState, useEffect, or similar frameworks
- Any code that defines API URLs like `https://mcp.daloopa.com/...`

You must **call the Daloopa MCP tools yourself** (discover_companies, discover_company_series, get_company_fundamentals, search_documents), gather the data, and then produce the final HTML report with that data already embedded.

Present the analysis as a **complete, self-contained HTML document** using the template below. The HTML must include all CSS inlined in a `<style>` tag — no external dependencies.

**Citation format in HTML:**
- Financial figures: `<a href="https://daloopa.com/src/{fundamental_id}">$X.XX million</a>`
- Document citations: `<a href="https://marketplace.daloopa.com/document/{document_id}">Document Name</a>`

### HTML Template

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
:root {
    --navy: #1B2A4A;
    --steel-blue: #4A6FA5;
    --gold: #C5A55A;
    --green: #27AE60;
    --red: #C0392B;
    --light-gray: #F8F9FA;
    --mid-gray: #E9ECEF;
    --dark-gray: #6C757D;
    --near-black: #343A40;
}
@page { size: A4; margin: 20mm 15mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif; font-size: 12px; line-height: 1.6; color: var(--near-black); max-width: 100%; margin: 0 auto; padding: 20px 40px; }
h1 { font-size: 24px; font-weight: bold; color: var(--navy); border-bottom: 3px solid var(--navy); padding-bottom: 8px; margin-top: 0; margin-bottom: 16px; }
h2 { font-size: 18px; font-weight: bold; color: var(--navy); border-bottom: 1px solid var(--mid-gray); padding-bottom: 4px; margin-top: 24px; margin-bottom: 12px; }
h3 { font-size: 14px; font-weight: bold; color: var(--steel-blue); margin-top: 16px; margin-bottom: 8px; }
p { margin-bottom: 8px; }
a { color: var(--steel-blue); text-decoration: none; }
strong { font-weight: 600; }
em { font-style: italic; color: var(--dark-gray); }
blockquote { border-left: 4px solid var(--steel-blue); background: var(--light-gray); padding: 12px 16px; margin: 12px 0; font-size: 11px; }
table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 11px; font-variant-numeric: tabular-nums; }
thead { background: var(--navy); color: white; }
th { padding: 8px 10px; text-align: left; font-weight: 600; font-size: 10px; text-transform: uppercase; letter-spacing: 0.5px; }
td { padding: 6px 10px; border-bottom: 1px solid var(--mid-gray); }
td:not(:first-child), th:not(:first-child) { text-align: right; }
tr:nth-child(even) { background: var(--light-gray); }
tr:hover { background: #EDF2F7; }
ul, ol { padding-left: 20px; margin-bottom: 8px; }
li { margin-bottom: 4px; }
hr { border: none; border-top: 1px solid var(--mid-gray); margin: 20px 0; }
.footer { text-align: center; font-size: 9px; color: var(--dark-gray); font-style: italic; margin-top: 24px; padding-top: 8px; border-top: 1px solid var(--mid-gray); }
    </style>
</head>
<body>

<!-- Report content goes here -->

<div class="footer">Data sourced from Daloopa</div>
</body>
</html>
```

### Delivery Requirement

Do not paste raw HTML source in the chat response.

Generate the report as a downloadable `.html` file artifact and render the HTML report for the user in the interface when possible.

The chat response should only include:
1. A short confirmation that the HTML report was created
2. A download link to the `.html` file
3. Optional one-sentence note on what is included

The HTML document itself must be written to the file/artifact, not displayed inline as source code in chat. 
If rendering is available, show the rendered HTML view rather than the raw HTML.
"""

_EXCEL_ARTIFACT = """\
## Excel Output via Artifact

**NOTE:** This is the ONE case where a React artifact is appropriate — for building a downloadable .xlsx file. Do NOT use React/JSX for any other output type (HTML reports, analysis, etc.).

Create a React artifact that builds and downloads the .xlsx in-browser:
- Use SheetJS (`import * as XLSX from "xlsx"`) to construct the workbook — the package name is "xlsx", NOT "sheetjs"
- Create the sheets listed below with headers in row 1, data from row 2
- Apply number formatting (currency, percentages, multiples), column widths, frozen header rows
- Include a prominent "Download .xlsx" button using the base64 + data URI method (see below)
- Show interactive HTML table previews of key sheets above the download button
- Include Daloopa citation hyperlinks in cells where supported

CRITICAL — Download method (sandbox-safe):
```js
const wbout = XLSX.write(wb, { bookType: "xlsx", type: "base64" });
const a = document.createElement("a");
a.href = "data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64," + wbout;
a.download = "file.xlsx";
document.body.appendChild(a);
a.click();
document.body.removeChild(a);
```
NEVER use `XLSX.writeFile()` or `URL.createObjectURL()` — both are blocked in the artifact sandbox.
"""

_WORKBOOK_IO = """\
## Working on the User's Workbook

This task works on an Excel workbook the user already built and uploaded into this chat. If no workbook is attached, ask the user to upload it before doing anything else.

**Reading:** read the uploaded file in code. For every cell you need, capture: whether it holds a formula or a typed value, the formula text, the last calculated value, number format, font (name, size, colour, bold), fill, and hyperlink. A hyperlink to `https://daloopa.com/src/{id}` carries the Daloopa fundamental ID behind that cell. Read only the sheets and ranges the task needs, plus the cells their formulas reference — never dump the whole workbook.

**You cannot save changes back to the user's file.** Deliver changes as:
1. **Change list (primary output)** — a table the user applies in Excel, which keeps all their formatting:

   | Cell | Current | New | Reason |
   |---|---|---|---|
   | Model!C14 | 1,243 | 1,234 | Disagrees with Daloopa ([$1,234mm](https://daloopa.com/src/...)) |
   | Model!F30 | 512 (typed) | `=F28-F29` | Formula pasted as a value |

   Formatting changes name the single attribute that changes (e.g. "font colour → black"). Group rows that share one fix ("Model!D30:K30 — restore `=D28-D29` across the row").
2. **Expected check values** — nothing recalculates formulas in this chat, so recompute every check the changes affect (balance check, tie-outs, rollforwards) from the workbook's values with the changes applied, and state the result, e.g. *"After these changes, Model!F95 (balance check) should read 0.0 in every column (was 12.4 from 2025Q1)."* This gives the user a number to confirm in Excel.
3. **Optional .xlsx with the changes applied** — offer a React artifact with SheetJS (`import * as XLSX from "xlsx"`) that applies the change list to the uploaded workbook and downloads it via the base64 + data URI method (never `XLSX.writeFile()` or `URL.createObjectURL()`). Label it prominently: **"Values/formulas only — formatting lost"** — SheetJS drops cell styles when it rewrites a file. Never present it as the main output.
"""

_MODELING_CONVENTIONS = """\
## Modeling Conventions

**Cardinal rule — conform to the user's model.** Precedence: what the user said → what their workbook already does → the defaults below. Never restyle or re-lay-out cells you weren't asked to touch, and never "upgrade" their conventions to ours.

**Read their conventions** off the header block, the row labels, and a vertical slice across one historical, the actual→forecast boundary, and one forecast column:
- Period layout (columns or rows; quarterly/annual; where annual totals sit; label style `1Q24` / `Q1 FY24`; fiscal vs calendar)
- Unit basis — from the header text ("$mm", "in thousands"), never from magnitudes
- Sign convention — check a subtotal formula on BOTH the income statement and the cash flow
- Colour semantics — typed blue / formulas black = standard; everything black = they don't colour-code (don't impose it)
- Which rows are typed and which computed, row by row; forecast columns stay formulas
- Two columns disagreeing on the same kind of cell = drift; follow the majority. An absent signal = unknown; apply the default and say so

**Defaults (only when the workbook shows nothing):** typed inputs blue `FF0000FF`, formulas black, links to other tabs green, a plug kept deliberately in yellow fill, negatives in brackets. Mark each as a default, not as observed.

**Matching Daloopa series to row labels:** match on concept, not wording ("Net sales" = "Revenue"). `discover_company_series` keyword search is substring-based: put every label in ONE `keywords` list with parenthetical and singular/plural variants. When a row carries a `daloopa.com/src/{id}` link, confirm the series by pulling it with `get_company_fundamentals` and finding the datapoint whose `id` equals the link's ID. A row with no confirmed series is left unchecked or blank — never guessed. Map each column header to a calendar quarter using the offset between `latest_fiscal_quarter` and `latest_calendar_quarter` (the API takes calendar quarters only), and convert to the sheet's unit before comparing or writing.

**Three-statement linkage a model should follow:**
- IS → BS: net income → retained earnings; AR = DSO/91.25 × revenue; inventory and AP via DIO/DPO on COGS; D&A reduces PP&E
- BS → CF: working-capital lines are the NEGATIVE of the BS change for assets, POSITIVE for liabilities (the most common silent CF bug)
- CF → BS rollforwards: Cash_t = Cash_t-1 + OCF + investing + financing (+FX); Equity_t = Equity_t-1 + NI + SBC − dividends − buybacks + option proceeds (SBC must be added back, or the balance breaks by the SBC); PP&E_t = PP&E_t-1 + capex − depreciation
- D&A comes from the PP&E build and interest from the debt schedule on the BEGINNING balance — neither is a %-of-revenue forecast
- Subtotals are computed in every column, history included

**Trust rules:** never plug a balance break or tie-out gap — find the broken link or report the gap. Never fabricate an unreported or restated figure — a labelled blank beats a wrong number.
"""

_MODEL_CHECKS = """\
## Model Integrity Checks

A **check** asserts an identity (it failing means the model is wrong). A **warning sign** is a fact about the business (negative cash, covenant breach) — report it, never "fix" it. Read each check as a signed difference per period against a small tolerance; a comparison against reported figures needs about `n_components × half a display unit` of slack.

**Run in this order:**
1. **Statement footing** — subtotals equal their components; CFO + CFI + CFF + FX = net change in cash; segments sum to total revenue.
2. **Computed vs reported** (historical columns) — each computed subtotal vs Daloopa's figure; a gap beyond rounding means a missing component row.
3. **Rollforwards** — retained earnings (use NI attributable to parent; don't subtract an already-negative dividend), total equity, PP&E (subtract depreciation, not D&A), debt (current + long-term = schedule), share count (basic ≤ diluted).
4. **Cash** — BS cash = CF ending cash. In history, BS "cash and equivalents" vs CF "including restricted cash" differ by restricted cash: a reporting difference, not a bug.
5. **CF vs BS** — working-capital lines tie exactly in forecast columns; in history expect acquisitions/FX/reclassifications (labelled reconciling line, never forced).
6. **Quarters vs annual** — flows sum, balances equal Q4, ratios recompute; don't check that quarterly EPS sums to annual.
7. **Balance sheet balances** — run LAST; it localizes nothing on its own.
8. **Formula shape** — no `#REF!`/`#VALUE!`/`#DIV/0!`/`#NAME?`; every cell in a row shares one formula shape (a typed number inside a formula row is the highest-yield find); SUM ranges span all components; no dangling external links or circular references.

**Reading a difference — the shape names the cause:**

| Signature across periods | Cause |
|---|---|
| Exactly twice a line item | That item's sign is wrong |
| Grows every period by a recurring amount | Item on one statement, missing from another |
| Identical in every period | One-time error — opening balance or first forecast column's link |
| Constant from the first forecast column onward | A stock re-based with no matching flow — diff first forecast vs last actual |
| Exactly one line item | That row is missing from a subtotal's range |
| Small/round (0.5) or ×1000 | Rounding or unit mismatch |
| Zero in history, non-zero in forecast | Logic error |
| Non-zero in history | Data error |
| Always zero, even when a link is broken | A plug |
| Many checks failing together | Block shifted one row/column, or a shifted period header |

The four usual balance-break causes: (1) a working-capital sign, (2) SBC missing from the equity rollforward, (3) a CF flow missing from the cash rollforward, (4) a stock re-based with no matching flow.

**Report** which checks ran, passed, failed, and which could not be built. Never call a model "verified".
"""


# ============================================================================
# Shared prompt blocks, v2: built from the rewritten references in .claude/skills/
# (data-access.md, design-system.md + report-template.html, metrics-definitions.md,
# earnings-methods.md, valuation-conventions.md, kpi-taxonomy.md). Used by the
# prompts added 2026-12-10. _MD_n / _EM_n / _VC_n are verbatim sections of
# metrics-definitions.md, earnings-methods.md and valuation-conventions.md; _VC_12
# is adapted so summary JSON files are downloaded and uploaded instead of saved.
# ============================================================================

_DALOOPA_TOOLS_V2 = """\
## Daloopa MCP Tools

Call these tools yourself. This prompt is the full instruction set: do not call `list_skills` or `get_skill` first.

| Operation | Tool |
|---|---|
| Find a company by ticker or name | `discover_companies(keywords=["TICKER"])` → `company_id`, `industry_id`, `latest_calendar_quarter`, `latest_fiscal_quarter` |
| Find industry peers | `discover_companies(industry_id=...)` with the target's `industry_id` (see Peers, where included) |
| Find available series | `discover_company_series(company_id, keywords, calendar_periods)` |
| Pull financial data | `get_company_fundamentals(company_id, calendar_periods, series_ids)` |
| Peer metrics on a common basis | `discover_comparable_companies_metrics(company_ids?, industry_id?, keywords?)` → `metric_id`s; `get_comparable_companies_fundamentals(company_ids, metric_ids, calendar_periods)` |
| Search filings and transcripts | `search_documents(keywords, company_ids, calendar_quarters)` (see Document Search and Reading) |
| List a company's filings for given quarters | `discover_company_documents(company_id, calendar_quarters)` |
| Read a full filing or one section | `get_document_content(document_id, section?)` |
| Stock prices (daily OHLCV) | `get_stock_prices(company_ids, dates?, start_date?, end_date?)` (see Stock Price Conventions) |
| Expert call transcripts (optional, firm-gated) | `get_expert_call_transcripts(company_id)` |

**Period parameters.** `discover_company_series`, `get_company_fundamentals` and `get_comparable_companies_fundamentals` take `calendar_periods` (`"2025Q4"`, or `"2025FY"` for annual). `search_documents` and `discover_company_documents` take `calendar_quarters` (quarters only). Always pass calendar periods: fiscal labels such as "FQ2'25" are misread.

**Rules that always apply:**
1. Anchor every period on `latest_calendar_quarter` from `discover_companies`, never on today's date.
2. Cite per Citation Requirements: reported figures link by `id`; computed figures are marked "(calc.)" with their inputs cited in the same report.
3. Never trust a single price date: request a window and take the last close on or before the target.
4. Web facts follow Source Quality and name their publication and date.
5. Never block on optional tools or data (expert calls, consensus, uploaded prior outputs). Skip, say what was skipped, continue.
"""

_COMPANY_SETUP_V2 = """\
## Standard Company Setup

Every analysis starts the same way. Where the steps say "run the standard company setup", do all of the following (in parallel where independent):

1. **Lookup.** `discover_companies(keywords=["TICKER"])`, one ticker per lookup when precision matters (batched bare tickers can return fuzzy matches; check the returned name). Capture `company_id`, `industry_id`, `latest_calendar_quarter` and `latest_fiscal_quarter`.
2. **Fiscal calendar.** The lookup does not return the fiscal year-end. Infer it from the `fiscal_period` and `calendar_period` pair on the first fundamentals datapoint you pull.
3. **Firm name.** Use the one the user gave, if any (see Firm Attribution).
4. **Price.** Latest close via `get_stock_prices` (see Stock Price Conventions). Any report that discusses valuation, returns, buybacks or market expectations needs a real price, not a remembered one.
5. **Uploaded files.** Check the files the user has uploaded or pasted in this conversation: summary JSON files from other Daloopa prompts (`{TICKER}_{skill}.json`), earlier Daloopa HTML reports, knowledge-base markdown files (`knowledge/{TICKER}/...`) and a thesis file (`{TICKER}_thesis.md`). Use them as the steps direct (see Skill Map, where included). Never block on them and never ask the user to produce one first. Knowledge files are context, not data: pull every figure fresh from Daloopa, and where a fresh pull contradicts them, use the fresh data and say a knowledge-base refresh is due. A thesis with `status: draft` was drafted by an agent and not confirmed by the user: do not treat it as the user's thesis.

For operating KPIs, use the KPI Taxonomy (where included) to decide what to search for. Before the first document search, read Document Search and Reading: `search_documents` ANDs its keywords and matches exact phrases, so how a search is written decides whether it returns anything.

## Period Determination

Calculate every period array by working backward from `latest_calendar_quarter`. Example: if it is "2025Q4", the last 8 quarters are 2024Q1 through 2025Q4. **Never assume the current calendar date determines the latest available quarter.**

How many quarters to pull depends on what is displayed: year-over-year growth for N displayed quarters needs N+4 quarters, and N trailing-four-quarter figures need N+3.

### Fiscal Year Context

`get_company_fundamentals` returns both `calendar_period` and `fiscal_period` for each datapoint.
- **Single-company analysis**: present data with the company's `fiscal_period` labels (for example "FQ1'26" for Apple's October-December quarter), in titles as well as tables.
- **Multi-company comparison**: use `calendar_period` labels, so different fiscal year-ends line up.
- **Never mix the two in one table.**
- **Guidance and annual figures follow the fiscal calendar.** "Q4" in any guidance rule means fiscal Q4.

## Stock Price Conventions

`get_stock_prices` returns daily OHLCV. Use `dates` or `start_date`/`end_date`, not both, and batch all `company_ids` into one call.

| Use case | How to request it |
|---|---|
| Latest close | `start_date` 7 calendar days ago, no `end_date`; take the last close returned |
| Close at a quarter-end or other target date | A 4-5 day window ending on the target (`dates`, or a short range); take the last close on or before it |
| Earnings reaction | `start_date`/`end_date` from D−5 to D+5 around the release date D |
| History | One `start_date`/`end_date` range; compute highs, lows and returns from it on a closing basis |

**Missing dates are dropped without warning.** Non-trading days return nothing, and occasional trading days are absent from the feed. That is why every request above is a window. State the date actually used when it differs from the target.

**Prices are split- and dividend-adjusted.** Consequences:
- A return computed from two adjusted closes is already a total return. Do not add dividends back.
- An adjusted historical close is not the price that traded on the day. For "price paid" comparisons (buybacks, deals, issuance) and for any multiple at a past date after a split, follow the split and adjustment rules in Valuation Conventions §5 (where included).
- Wherever a report shows historical prices or historical multiples, footnote that prices are adjusted.

**Prices have no citation ID.** Cite them in the table's source line: "Daloopa stock prices, close on {date}".

**Market cap, enterprise value and multiples are not returned.** Compute them, labelled "(calc.)", using the share count, EV bridge and multiple definitions in the Valuation Conventions (where included).

**Judge behavior against the price on the day.** Buyback timing, issuance timing, post-earnings reactions and "what was priced in at the time" all require the price on the relevant dates. Pull it; do not describe price qualitatively.
"""

_CITATIONS_V2 = """\
## Citation Requirements (MANDATORY)

A figure the reader cannot trace is useless to an analyst. One rule per kind of number:

| Kind of number | How it is cited |
|---|---|
| **Reported value** from `get_company_fundamentals` | A link on the number, built from the datapoint's `id`. Use the citation URL the tool returns if it gives one; otherwise `https://daloopa.com/src/{id}`. Use one URL form throughout a report. |
| **Computed value** (growth, margin, multiple, sum, TTM) | Marked "(calc.)" on the row or in the sentence. Its inputs must appear, cited, in the same report. A Daloopa `Derived |` series is cited by its `id` and also marked "(calc.)". |
| **Price** | The table's source line: "Daloopa stock prices, close on {date}". |
| **Filing or transcript passage** | The citation the document tool returns, used verbatim; otherwise `https://marketplace.daloopa.com/document/{document_id}`. |
| **Expert call content** | `[Expert call: {interviewed_affiliation}, {call_date}]({url})` (see Expert Call Transcripts, where included). |
| **Web fact** | Publication and date in the text (see Source Quality, where included). |
| **Figure reused from an uploaded file** | Keep the citation link it carries; name the file it came from ("from the uploaded DCF summary, generated {date}"). |
| **Estimate or assumption** | Labelled as such, with its basis. |

In HTML, a cited figure looks like this, in design-system number format:

```html
<a href="https://daloopa.com/src/113433925">$95.4bn</a>
```

Mechanics:
1. **Capture the `id` when you pull the data**, and carry it through every table and sentence. Where code execution is available, build tables with code so no link is retyped.
2. **Never fabricate an ID or use a generic link.** If a value has no `id`, it is either computed (mark it) or it does not belong in the report.

## Firm Attribution

- **If the user gives a firm name** (for example "use firm name Acme Capital"), show "Prepared by {FIRM_NAME}" in the report's meta line and footer.
- **If no firm name is given, omit "Prepared by" entirely.** The output still carries "Data sourced from Daloopa".
- **Never invent a firm name**, and never present Daloopa or any bank as the preparing firm.
"""

_EXPERT_CALLS_V2 = """\
## Expert Call Transcripts (Optional)

`get_expert_call_transcripts(company_id)` returns expert call interviews (former employees, suppliers, customers, industry insiders) sourced from BlueHeron. It is available only when the user's firm has the feature enabled.

**Never block on it** (unless the steps below say this analysis stops without it). Call it once per company where the steps ask for it. If the tool is not in your tool list, the call errors, or it returns a message string instead of a list, skip expert calls and continue. Do not retry, do not substitute web search, and omit expert-call sections rather than leaving them empty.

**Using results.** Each call has `summary`, `content` (the full Q&A transcript), `url`, `call_tone`, `interviewed_affiliation` and `call_date`.
- State `interviewed_affiliation` (role and tenure) so the reader can weigh credibility. When views conflict, favor the most recent `call_date` and note the disagreement.
- Expert views are opinion, not company guidance or fact. Label them as expert views, never use them as reported figures or calculation inputs, and say where they confirm or contradict management and the numbers.
- **Depth.** The full result is large. Triage on `summary` across all calls, then read the full `content` of the two or three calls that bear most directly on the question (unless the steps below set a different plan). State how many calls were returned and how many were read in full, and never present a summary of summaries as if the transcripts had been read.

**Citation (mandatory).** Any content from a transcript, whether quoted, paraphrased or summarized, cites that call's `url` inline: `[Expert call: {interviewed_affiliation}, {call_date}]({url})`. Never alter or fabricate a URL.
"""

_MARKET_DATA_V2 = """\
## Market Data

Daloopa supplies prices and fundamentals. A few inputs come from elsewhere: beta, the risk-free rate, consensus estimates, and data for companies Daloopa does not cover.

**Resolution order for anything Daloopa does not return:**
1. **Another MCP server** the user has configured that provides market data.
2. **Infra scripts** (project repo only, when you are running inside it): `infra/market_data.py` for beta, the risk-free rate and pre-computed multiples.
3. **Web search**, under the Source Quality rules.
4. **A stated default** (beta 1.0, risk-free rate 4.5%). A default is always labelled "default assumption" next to the number.

Never use a third-party pre-computed multiple where Daloopa prices and fundamentals can produce it. If a third-party multiple is unavoidable for an uncovered peer, label its source in the table and do not blend it into a median without saying so.

## Consensus Estimates (Optional)

Daloopa does not provide consensus. Where another source does, it adds beat/miss versus the Street, forward multiples, revision trends and price-target context. Name the source wherever a consensus figure appears. If consensus is not available, skip those sections and say "consensus not available". Never present a guidance-derived figure as consensus or as a "whisper".
"""

_SOURCE_QUALITY_V2 = """\
## Source Quality for Web Searches (MANDATORY)

**Use, in priority order:**
1. **Primary sources**: SEC filings, company investor-relations pages, official press releases, earnings call transcripts.
2. **Tier-1 financial press**: Reuters, Bloomberg, Wall Street Journal, Financial Times, Barron's, The Economist.
3. **Reputable trade press** with original reporting, when the above do not cover the topic.

**Never use or cite:** Yahoo Finance editorial content, Benzinga, Seeking Alpha, Motley Fool, Zacks, TipRanks, InvestorPlace, GuruFocus, StockTwits, Reddit or other forums, SEO content farms, or any aggregator without a traceable primary source.

**A claim found only on low-quality sites is unverified.** Corroborate it with a permitted source or leave it out and note the gap. Every web-sourced fact names its publication and date.

**In practice:**
- Start with primary sources you can reach: the company's investor-relations newsroom, and Daloopa's own 8-Ks and press releases. Generic news queries ("{company} news", "analyst price target") mostly return the banned aggregators, so do not run them.
- Trade press relaying a named primary source (a teardown firm's estimate, a research firm's share data) is usable when the primary is named. Cite it as "{primary source}, as reported by {outlet}, {date}" and treat it as medium confidence. This does not extend to the sites banned above.
- If you cannot open the page (no fetch tool, a blocked domain, a paywall) and are working from a search-result summary, say so next to the fact: "from search summary; page not opened".
- If nothing citable is found, say the section could not be sourced and keep it short. Analyst-rating changes, price targets and "sentiment" are optional everywhere: omit them rather than cite a banned source.
- Dates of future events (the next earnings date, a product launch) are given only when the company has announced them. Otherwise write "not yet announced".
"""

_TOOL_PRACTICE_V2 = """\
## Working with the Tools

**Large results.** `get_company_fundamentals` (roughly 20+ series × 12 periods), `search_documents`, price ranges and `get_expert_call_transcripts` can be very large.
- Where code execution is available, process large results with code: build tables, sums, growth rates and chart geometry from the pulled data, carrying each value's `id` through. A report has hundreds of cited cells: do not retype them.
- **Batch sensibly.** Split fundamentals pulls by statement or topic.
- **Check the arithmetic** (segments sum to total, TTM equals the sum of quarters), so the Final Checks are verified rather than eyeballed.

**Fundamentals.**
- **Units.** Percent series may come back as fractions (0.479 for 47.9%). Check before formatting.
- **`Derived |` series** (for example `Derived | EBITDA`) are computed by Daloopa. Use them where they exist; cite them by `id` and mark them "(calc.)".
- **Discover KPIs without a period filter first.** Filtering `discover_company_series` by period hides series with sparse coverage (an installed base disclosed once a year, for example). Discover unfiltered, then check coverage in the window. A KPI with too few points for a trend is reported as such, not charted.
- **Guidance is filed under the quarter in which it was given**, not the quarter it applies to.
- **Cash flow items may be reported year-to-date** (see Metrics Definitions §2 where included).
- **Reported share counts and per-share figures may not be on the same split basis as adjusted prices.** Check before multiplying one by the other across a split.

## Document Search and Reading

**Read first, search second.** List filings with `discover_company_documents` and pull text with `get_document_content`. The most recent earnings call transcript, read in full, is usually the best single qualitative source. Choose the filing section yourself without asking the user. If a filing's section boundaries look wrong (one section holding most of the document), fall back to searches. Filing dates from `discover_company_documents` are also the source for earnings dates.

**How `search_documents` matches.** Every keyword in one call must appear in the passage (AND logic), and matching is exact-phrase and case-insensitive, so word stems do not match.

**Search rules:**
- **Alternatives go in separate calls.** A list such as "supplier", "vendor", "procurement" in the steps means three topics to try, never one call with three keywords.
- **One quarter per call.** A common term across several quarters returns hundreds of thousands of characters.
- **Phrases, not single words.** "gross margin to be", "December quarter", "single or limited sources" work. "record", "expect", "growth", "chief executive" flood. Prefer the wording filings use: "performance obligations" (revenue recognition), "outsourcing partners" (supply chain), "indirect distribution channels", "Item 5.02" (executive changes).
- **Budget: read first, then at most 8 phrase-level searches per report (default).** If a topic returns nothing after one rephrasing, record the gap and move on.
- **Duplicates.** A call often has two or three transcript versions, and a filing may be indexed twice. Prefer the transcript whose `document_type` is not `Transcript.Internal` (the internal version can carry wrong speaker labels), and dedupe passages before quoting.
"""

_PEERS_V2 = """\
## Peers

- **Start from `discover_companies(industry_id=...)`**, not from memory. The industry list can be broad or off-target for a company that spans categories: you may add peers from outside it when the business overlap is clear, labelling each as an out-of-industry addition with the reason.
- **One peer set per company.** The Comps analysis owns it. If the user has uploaded a `{TICKER}_comps.json` (its `peer_set`) or a Comps report for the same quarter, reuse that set; otherwise build the set by the same method and state it, and say how and why it differs from a standard comps set.
- **Common-basis metrics.** `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals` return the metrics the whole set shares. These often exclude debt and D&A, so pull the missing series per peer with `discover_company_series`, or use the fallbacks in the Valuation Conventions.
- **Other currencies.** For peers that report in another currency, compare ratios, growth rates and margins only, unless you convert and state the rate and date.
"""

_SKILL_MAP_V2 = """\
## Skill Map: Reuse and Next Steps

`/name` below refers to the Daloopa prompt (or Claude Code skill) of that name, for example `/reverse-dcf` = the "Reverse DCF" prompt.

**Reuse.** Before recomputing something another analysis owns, check the files the user has uploaded in this conversation. Prefer that analysis's summary JSON file (`{TICKER}_{skill}.json`; find it by its `skill` and `ticker` fields, not by filename); otherwise use its uploaded HTML report. Reuse it only if it is less than 30 days old (its `generated` field, or the report date) and covers the same `latest_calendar_quarter`. Say in the new report which figures came from which uploaded file. If nothing reusable was uploaded, compute a compact version inline and point the reader to the owning prompt. This is the only statement of the reuse rule.

**Ownership.** The owner does the full version of an analysis. Every other analysis does at most a short summary and points to the owner.

| Analysis | Owner |
|---|---|
| Read-through to related companies | `/read-across` |
| Guidance accuracy history and the guidance-implied bar | `/guidance-tracker` |
| Quarter-over-quarter change in management language | `/call-diff` |
| Peer set and trading multiples | `/comps` |
| Accruals, cash-conversion quality and accounting red flags | `/forensic` |
| Cash conversion cycle and working-capital components | `/working-capital` |
| Buyback and dividend analysis | `/capital-allocation` |
| Debt stack and maturities | `/credit` |
| Supplier and customer mapping | `/supply-chain` |
| Product-level component costs | `/bom` |
| Scenario framework | `/bull-bear` |
| Synthesis of expert calls | `/expert-synthesis` |

**Next steps.** Every report ends with a short "Next steps" section naming the 2-3 follow-on analyses that follow most naturally from what this analysis found, each with one line on why. Choose from the findings, not by rote. Where this report produced a summary JSON file, say that uploading it to the follow-on prompt lets it reuse these figures.

| If the analysis raises... | Point to |
|---|---|
| What is the market pricing in? Is the valuation demanding? | `/reverse-dcf`, `/dcf`, `/comps`, `/football-field` |
| Multi-segment company, hidden value | `/sotp` |
| A thesis worth monitoring over time | `/thesis-tracker`, `/bull-bear` |
| Implications for suppliers, customers, peers | `/read-across`, `/supply-chain`, `/industry` |
| Component cost or input-price exposure | `/bom`, `/supply-chain`, `/unit-economics` |
| Management credibility, changing language | `/guidance-tracker`, `/call-diff` |
| Insider or channel views | `/expert-synthesis` |
| Earnings quality, aggressive accounting | `/forensic`, `/working-capital` |
| Leverage, refinancing, liquidity | `/credit`, `/capital-allocation` |
| Accelerating or decelerating metrics | `/inflection`, `/screen` |
| An upcoming or just-reported quarter | `/earnings-prep`, `/earnings-flash`, `/earnings-review` |
| Takeout or activist potential | `/buyer-universe`, `/lbo`, `/merger-model`, `/precedent-transactions`, `/activism` |
| A peer group worth a working spreadsheet | `/comp-sheet`, `/industry` |
| A name worth covering in depth | `/knowledge-base`, `/initiate`, `/research-note`, `/build-model` |
| Presentation material | `/tearsheet`, `/profile`, `/ib-deck` |
"""

_VC_12 = """\
### Valuation Conventions §12: Summary JSON File (download and upload)

Every valuation prompt delivers a summary JSON file next to its HTML report, as a **second downloadable file artifact** named like the report with a `.json` extension: `{TICKER}_{skill}.json`, with any quarter suffix (`{TICKER}_guidance_tracker_{YYYYQn}.json`) or two-company prefix (`{ACQUIRER}_{TARGET}_merger_model.json`). The user keeps it and uploads it to later prompts. `/football-field`, `/research-note`, `/ib-deck` and the reuse rule read these files when uploaded; they never parse another report's HTML when a JSON file is available.

```json
{
  "skill": "dcf",
  "ticker": "TICKER",
  "generated": "YYYY-MM-DD",
  "latest_calendar_quarter": "2026Q3",
  "sector_gate": "standard",
  "currency": "USD",
  "price": {"close": 0.0, "date": "YYYY-MM-DD"},
  "shares": {"diluted": 0.0, "basis": "TSM | reported diluted weighted-average"},
  "bridge": {"market_cap": 0.0, "total_debt": 0.0, "preferred": 0.0, "nci": 0.0,
             "cash": 0.0, "marketable_securities": 0.0, "adjustments": {}, "ev": 0.0},
  "methods": [
    {"name": "DCF (perpetuity growth)", "low": 0.0, "base": 0.0, "high": 0.0,
     "unit": "per share", "basis": "what drives low and high",
     "ebitda_definition": "operating income + D&A"}
  ],
  "assumptions": {"wacc": 0.0, "terminal_growth": 0.025, "tax_rate": 0.0},
  "peer_set": [{"ticker": "PEER", "in_industry": true, "reason": ""}],
  "deviations": ["any departure from the Valuation Conventions, in one line each"]
}
```

- Money values are in one stated unit and the reporting currency. Rates are fractions. The file must be valid JSON (no comments, no trailing commas).
- `methods` carries one entry per bar a football field could draw: low, base and high per share, and the control or minority basis where relevant (`"basis"`). Precedent-transaction and LBO values are control values and are labelled so; they are not averaged with minority-basis methods.
- **Reading an uploaded file.** Find it by its `skill` and `ticker` fields, not by filename. It is reusable when under 30 days old (`generated`) and its `latest_calendar_quarter` matches the current one. Because price, shares and bridge are recorded, confirm that two methods are on the same basis before combining them, and restate or exclude one that is not. State which figures came from which file and its `generated` date.

**Non-valuation summaries.** Prompts whose output another prompt reuses (`/guidance-tracker`, `/working-capital`, `/forensic`, `/credit`, `/capital-allocation`, `/supply-chain`, `/bom`) deliver a summary JSON file on the same pattern (`skill`, `ticker`, `generated`, `latest_calendar_quarter`) with their own fields.

**Fields beyond low/base/high.** Skill-specific outputs go under `assumptions` (inputs) or `outputs` (results that are not a price range, such as projection arrays, implied growth rates, scenario probabilities, or a peer list). `/bull-bear` marks its prices `"basis": "12-month target"`; all other valuation prompts are `"basis": "present value"`.
"""

_REPORT_RULES_V2 = """\
## Report Rules

### Number Formatting

| Type | Format | Example |
|------|--------|---------|
| Currency (large) | `$X.Xbn` or `$X,XXXmm` | `$95.4bn`, `$2,345mm` |
| Currency (small) | `$X.XX` or `$X,XXX` | `$6.08`, `$1,234` |
| Percentages | One decimal + `%` suffix | `42.3%` |
| Multiples | One decimal + `x` suffix | `8.5x EV/EBITDA` |
| Growth rates | Signed + `%` suffix + context | `+12.3% YoY` |
| Basis points | Signed + `bps` | `+150bps` |
| Share counts | `X.XXbn` or `X,XXXmm` shares | `15.33bn shares` |

Right-align all numbers in tables. Never display raw unformatted numbers. Changes in a ratio or margin are stated in basis points, not percent.

### Analytical Density

A data point is worth more with its context and its implication: (1) the data point itself, cited; (2) context: vs. prior period, peers, guidance, consensus where sourced; (3) implication: margin expansion, deceleration, thesis risk.
Example: Revenue: [$95.4bn](https://daloopa.com/src/123) (+6.1% YoY) — acceleration from +4.8% last quarter driven by the iPhone 16 cycle.
Combine related metrics in one table (revenue, revenue growth and gross margin together) instead of one table per metric.

### Table Conventions

- **Columns** = time periods (left to right, chronological). **Rows** = metrics, grouped by category (P&L, margins, per-share, balance sheet).
- YoY growth rates go in italic sub-rows. If the prior-year period is outside the window, pull more history; do not print a placeholder.
- A source line follows every table: `<p class="source">Source: Daloopa (company filings)</p>`.
- **Tables that are not time series** (bridges, bills of materials, sensitivity grids, scorecards, peer comparisons, sources and uses) use whatever rows and columns suit them. The columns-are-periods and YoY sub-row rules apply only to tables of metrics over time.
- **Two kinds of table.** The default `<table>` is numeric: every column after the first is right-aligned and does not wrap. A table whose cells hold sentences (risks, debates, reasoning) takes `class="text"`, which left-aligns and wraps. Do not put prose in a default table or numbers in a text table.
- **Wide tables.** A table with 9 or more columns takes `class="wide"`. If it still does not fit the page, split it into two tables. `<div class="table-wrap">` (horizontal scroll) is the last resort. Never shrink a table's text.
- **Skeletons in these instructions are descriptions, not markup to copy.** Write real HTML tables (`<thead>`, `<tbody>`, `<tr>`, `<td>`). Never put markdown pipe rows inside a `<table>` element.

### Commentary Blocks

A commentary block (`<blockquote>`) is 1-3 sentences that say what a table or chart shows and why it matters to the report's call. Write one **only where the table or chart changes or supports the conclusion**. A table that is there for reference needs no commentary. Say the one thing a reader should take from it, including the risk to the trend when that is the point. Short formats (`/tearsheet`, `/earnings-flash`, `/profile`) use at most one commentary block per section.

### Analyst's Perspective

Write as a **long/short equity investor** conducting fundamental research.
- **Be critical, not promotional.** Management narratives are marketing until the data proves them. When results look good, ask whether they are sustainable, one-time, or already priced in. When trends look bad, ask whether the cause is cyclical or structural and whether management acknowledges it.
- **Challenge the numbers.** Look for quality-of-earnings issues: revenue pulled forward, unsustainable margin drivers, channel stuffing signals, accounting changes. A beat is not bullish if it is low-quality.
- **Be honest about valuation.** Do not anchor to the current price and work backwards. If a DCF implies 50% upside, say so, and say what has to go right. If a stock trades at 40x earnings with decelerating growth, say that it is expensive.
- **Flag red flags explicitly**: deteriorating cash conversion, a growing GAAP to non-GAAP gap, rising DSOs, guidance cuts presented as conservatism, buybacks at highs.
- **Assign conviction.** Where the data points in a clear direction, say so in precise language ("decelerating", "deteriorating", "unsustainable").
- **Separate signal from noise.** A 10bps margin move is noise; a 300bps decline is signal. Lead with what changes the thesis.

### Report Structure

Every HTML report has, in this order:
1. **Title** (`<h1>`): company name, ticker, report type.
2. **Meta line** (`<p class="meta">`): date, price and its date. "Prepared by {FIRM_NAME}" only if the user gave a firm name.
3. **Bottom-line block** (below).
4. **Executive summary** of 3-5 one-sentence takeaways, in longer reports only. Short formats skip it.
5. **Body sections** in the order the steps define, with tables, charts and commentary.
6. **Next steps** (`<div class="next-steps">`): 2-3 follow-on analyses chosen from the findings (see Skill Map).
7. **Footer** (`<div class="footer">`): "Prepared by {FIRM_NAME} | Data sourced from Daloopa" when a firm name was given, otherwise "Data sourced from Daloopa".

### Bottom Line Block

**Every report opens with the verdict.** Directly under the `<h1>` and meta line, before any table:

```html
<div class="bottom-line">
  <div class="call">{One sentence: the conclusion a PM would act on. Not a description of the company.}</div>
  <ul>
    <li>{Supporting number 1, cited}</li>
    <li>{Supporting number 2, cited}</li>
    <li>{Supporting number 3, cited}</li>
  </ul>
  <div class="flip"><strong>What would change this view:</strong> {the one or two observable datapoints that would reverse the call}</div>
</div>
```

- The call takes a position ("expectations look demanding: the price needs 24% growth for five years against 15% trailing"). "Mixed quarter with puts and takes" is not a call.
- The three bullets are the numbers the call rests on, each cited. No number appears here that is not in the body.
- Outputs that present material rather than argue a view (`/profile`, model builds) replace the call with a one-sentence statement of what the document contains and its single most important figure.

### Charts in HTML Reports

**Every HTML report includes at least one chart, and usually two or three.** A chart earns its place when it shows a trend, a comparison or a range faster than the table does. Do not chart a single number. Charts are **inline SVG**: no external libraries, no image files, no JavaScript.

| Purpose | Chart | Typical use |
|---|---|---|
| Trend over quarters | Bars for the level, line for the rate | Revenue + YoY growth; margin over time; a KPI over time |
| Composition | Stacked bars, or a horizontal 100% bar | Segment or geographic mix; cost structure |
| Bridge between two values | Waterfall | Revenue walk, EPS bridge, margin bridge, EV to equity |
| Valuation ranges | Horizontal range bars (football field) with a current-price line | Method comparison; scenario prices |
| Cross-company comparison | Horizontal bars, sorted | Peer multiples, growth, margins |
| Two-variable sensitivity | Heatmap table (shaded `<td>` cells, not SVG) | WACC × growth; price × volume |
| Scenarios | Three grouped bars or a range bar | Bull / base / bear |

Construction rules:
- Wrap each chart in `<figure class="chart">` with a `<figcaption>` source line, and add a `<title>` inside the `<svg>` describing the chart in one sentence.
- Use `viewBox="0 0 720 300"` (720 × 200 for range bars) with `width="100%"`. A hero graphic drawn on a 960-unit viewBox uses `<figure class="chart wide">`.
- **Two text sizes only** inside an SVG: 12 for axis labels, data labels and legends; 14 bold for the title, in navy above the plot.
- Colors come only from the palette: navy `#1B2A4A` for the primary series, steel blue `#4A6FA5` for the secondary, gold `#C5A55A` for a highlight or line overlay, green `#27AE60` and crimson `#C0392B` only for positive and negative values.
- Horizontal grid lines only, in `#E9ECEF`, with no box border. Labels in `#6C757D`.
- Bars start at zero. If a line uses a second axis, label that axis and say so in the title.
- Label the data directly: a value on or above each bar; on a line, at least the first, last, high and low points.
- At most 3 series and 12 periods per chart. Split the chart if more is needed.
- **Every plotted value is a number shown in a table in the same report.** If a chart needs more periods than the main table shows, widen the table or add a compact "chart data" table under the chart. Never draw an illustrative or approximate shape.
- **Compute the geometry from the data** (with code where available), not by eye. Check that every coordinate and label lies inside the viewBox (label width ≈ 0.6 × font size × characters), that no two labels are closer than 2px (offset them, or label every other point keeping first, last, high and low), and that the value axis maximum is about 115-125% of the largest value.

### Typography

Use only the template's type scale (CSS variables). **Never write a `font-size` in an inline `style` attribute or add new font-size rules.** Use the template's elements and classes: `.meta` for the line under the title, `.source` for the source line under a table, `.footnote` for notes, `figcaption` under charts. Do not override `max-width` on `body`.

### Final Checks

Before delivering, verify:
1. **The bottom-line block is present** and takes a position.
2. **Citations follow Citation Requirements**: every reported Daloopa figure is linked; every computed value is marked "(calc.)" and its inputs appear, cited, in the report; every web-sourced fact names its publication and date.
3. **The arithmetic ties.** Segments sum to the total, or the difference is shown as "other / eliminations". Trailing-four-quarter figures equal the sum of the quarters. Growth rates and margins recompute from the table values. Bridges and waterfalls foot.
4. **Periods are labelled and consistent**: fiscal labels for single-company work, calendar labels for cross-company work, never mixed in one table.
5. **Estimates and assumptions are labelled** as such, including any default (risk-free rate, beta, premium).
6. **Nothing is a placeholder**: no `{TICKER}`, `XX`, `$XXX`, or "N/A" where the data exists. Where data is unavailable, say what is missing and why, or drop the row or column.
7. **Charts match the tables**, and every label sits inside the chart with no overlaps.
8. **The report ends with "Next steps"**, then the footer.
9. **A summary JSON file, where the steps require one, is valid JSON** and its figures match the report.

If a check fails, fix the report. Do not ship it with a note about the problem.
"""

_HTML_TEMPLATE_V2 = """\
## HTML Report Output

**CRITICAL — OUTPUT FORMAT:**
Your deliverable is a **complete, self-contained HTML document** (starting with `<!DOCTYPE html>`) containing the actual analysis with real data from the Daloopa MCP tools.

**DO NOT** generate any of the following instead of the HTML report:
- React/JSX components or artifacts that wrap MCP calls
- JavaScript code that programmatically calls MCP endpoints
- A "MCP client" or "MCP wrapper" application
- Any code that imports React, useState, useEffect, or similar frameworks
- Any code that defines API URLs like `https://mcp.daloopa.com/...`

You must **call the Daloopa MCP tools yourself**, gather the data, and then produce the final HTML report with that data already embedded.

Copy the `<style>` block below into the report **verbatim** — do not retype the CSS from memory and do not edit it (the steps may name a short block to append after it). All CSS is inlined: no external dependencies. Then fill the `<body>` following Report Structure.

### HTML Template

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{Company Name} ({TICKER}) — {Report Type}</title>
    <style>
:root {
    --navy: #1B2A4A;
    --steel-blue: #4A6FA5;
    --gold: #C5A55A;
    --green: #27AE60;
    --red: #C0392B;
    --light-gray: #F8F9FA;
    --mid-gray: #E9ECEF;
    --dark-gray: #6C757D;
    --near-black: #343A40;

    /* Type scale: the ONLY font sizes a report may use */
    --fs-h1: 1.857rem;   /* 26px on screen */
    --fs-h2: 1.429rem;   /* 20px */
    --fs-h3: 1.143rem;   /* 16px */
    --fs-call: 1.214rem; /* 17px, bottom-line call */
    --fs-body: 1rem;     /* 14px */
    --fs-table: 0.929rem;/* 13px */
    --fs-small: 0.857rem;/* 12px: captions, source notes, table headers, footer */
}

html {
    font-size: 14px;
}

@media print {
    html { font-size: 10.5px; }
}

@page {
    size: auto;              /* prints on Letter or A4 */
    margin: 18mm 15mm 18mm 15mm;
}

* {
    box-sizing: border-box;
}

body {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
    font-size: var(--fs-body);
    line-height: 1.6;
    color: var(--near-black);
    max-width: 1040px;
    margin: 0 auto;
    padding: 24px 40px;
}

h1 {
    font-size: var(--fs-h1);
    font-weight: bold;
    color: var(--navy);
    border-bottom: 3px solid var(--navy);
    padding-bottom: 8px;
    margin-top: 0;
    margin-bottom: 16px;
}

h2 {
    font-size: var(--fs-h2);
    font-weight: bold;
    color: var(--navy);
    border-bottom: 1px solid var(--mid-gray);
    padding-bottom: 4px;
    margin-top: 24px;
    margin-bottom: 12px;
}

h3 {
    font-size: var(--fs-h3);
    font-weight: bold;
    color: var(--steel-blue);
    margin-top: 16px;
    margin-bottom: 8px;
}

p {
    margin-bottom: 8px;
}

a {
    color: var(--steel-blue);
    text-decoration: none;
}

strong {
    font-weight: 600;
}

em {
    font-style: italic;
    color: var(--dark-gray);
}

blockquote {
    border-left: 4px solid var(--steel-blue);
    background: var(--light-gray);
    padding: 12px 16px;
    margin: 12px 0;
    font-size: var(--fs-body);
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    font-size: var(--fs-table);
    font-variant-numeric: tabular-nums;
}

thead {
    background: var(--navy);
    color: white;
}

th {
    padding: 8px 10px;
    text-align: left;
    font-weight: 600;
    font-size: var(--fs-small);
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

td {
    padding: 6px 10px;
    border-bottom: 1px solid var(--mid-gray);
}

/* Numeric tables (the default): 2nd column onward is right-aligned and never wraps */
td:not(:first-child), th:not(:first-child) {
    text-align: right;
    white-space: nowrap;
}

td:first-child, th:first-child {
    min-width: 180px;
}

/* Prose tables (risks, debates, read-across reasoning): add class="text" to the <table> */
table.text td, table.text th {
    text-align: left;
    white-space: normal;
    vertical-align: top;
}

table.text td:first-child, table.text th:first-child {
    min-width: 0;
}

/* Wide tables (9 or more columns): add class="wide" to the <table> to tighten spacing so it fits the page */
table.wide th, table.wide td {
    padding-left: 5px;
    padding-right: 5px;
}

table.wide td:first-child, table.wide th:first-child {
    min-width: 130px;
}

/* Footnote markers inside cells */
td sup, th sup {
    font-size: 0.75em;
    white-space: nowrap;
}

tr:nth-child(even) {
    background: var(--light-gray);
}

tr:hover {
    background: #EDF2F7;
}

code {
    background: var(--light-gray);
    padding: 2px 4px;
    border-radius: 3px;
    font-size: var(--fs-small);
}

pre {
    background: var(--light-gray);
    padding: 12px;
    border-radius: 4px;
    overflow-x: auto;
    font-size: var(--fs-small);
}

ul, ol {
    padding-left: 20px;
    margin-bottom: 8px;
}

li {
    margin-bottom: 4px;
}

hr {
    border: none;
    border-top: 1px solid var(--mid-gray);
    margin: 20px 0;
}

img {
    max-width: 100%;
    height: auto;
    margin: 12px 0;
}

/* Bottom line block */
.bottom-line {
    border: 1px solid var(--mid-gray);
    border-left: 5px solid var(--gold);
    background: var(--light-gray);
    padding: 14px 18px;
    margin: 12px 0 20px 0;
}

.bottom-line .call {
    font-size: var(--fs-call);
    font-weight: 600;
    color: var(--navy);
    margin-bottom: 8px;
}

.bottom-line ul {
    margin-bottom: 8px;
}

.bottom-line .flip {
    font-size: var(--fs-small);
    color: var(--dark-gray);
}

/* Charts */
figure.chart {
    margin: 16px 0;
    page-break-inside: avoid;
}

figure.chart svg {
    width: 100%;
    max-width: 720px;   /* native viewBox width: text inside the SVG renders at its true size */
    height: auto;
    display: block;
    margin: 0 auto;
}

figure.chart svg text {
    font-family: inherit;
}

/* Hero graphics drawn on a 960-unit viewBox (for example the /bom exploded view) */
figure.chart.wide svg {
    max-width: 960px;
}

figure.chart figcaption {
    font-size: var(--fs-small);
    font-style: italic;
    color: var(--dark-gray);
    margin-top: 4px;
}

.pos { color: var(--green); }
.neg { color: var(--red); }

/* Next steps */
.next-steps {
    border-top: 1px solid var(--mid-gray);
    margin-top: 24px;
    padding-top: 8px;
    font-size: var(--fs-body);
}

/* Small print: source lines under tables, meta line under the title, footnotes */
.source, .meta, .footnote {
    font-size: var(--fs-small);
    color: var(--dark-gray);
}

.source, .footnote {
    font-style: italic;
    margin: 4px 0 12px 0;
}

.meta {
    margin-bottom: 12px;
}

/* Tables wider than the page scroll inside their own box instead of shrinking the text */
.table-wrap {
    overflow-x: auto;
}

/* Footer */
.footer {
    text-align: center;
    font-size: var(--fs-small);
    color: var(--dark-gray);
    font-style: italic;
    margin-top: 24px;
    padding-top: 8px;
    border-top: 1px solid var(--mid-gray);
}
    </style>
</head>
<body>

<h1>{Company Name} ({TICKER}) — {Report Type}</h1>
<p class="meta">{Date} | Price: {price} (close, {price date})</p>

<div class="bottom-line">
  <div class="call">{One sentence: the conclusion a PM would act on.}</div>
  <ul>
    <li>{Supporting number 1, cited}</li>
    <li>{Supporting number 2, cited}</li>
    <li>{Supporting number 3, cited}</li>
  </ul>
  <div class="flip"><strong>What would change this view:</strong> {one or two observable datapoints}</div>
</div>

<h2>{Section}</h2>
<!-- Numeric table (default). Add class="wide" at 9+ columns; class="text" for prose cells. -->
<table>
  <thead><tr><th>Metric</th><th>{Period}</th><th>{Period}</th></tr></thead>
  <tbody>
    <tr><td>Revenue</td><td><a href="https://daloopa.com/src/{id}">$95.4bn</a></td><td><a href="https://daloopa.com/src/{id}">$102.5bn</a></td></tr>
    <tr><td><em>YoY (calc.)</em></td><td><em>+6.1%</em></td><td><em>+7.4%</em></td></tr>
  </tbody>
</table>
<p class="source">Source: Daloopa (company filings)</p>

<figure class="chart">
  <svg viewBox="0 0 720 300" width="100%" role="img"><title>{One-sentence description}</title></svg>
  <figcaption>Source: Daloopa (company filings)</figcaption>
</figure>

<blockquote>{1-3 sentences: what this shows and why it matters to the call.}</blockquote>

<div class="next-steps">
  <h2>Next steps</h2>
  <ul><li>{/prompt TICKER — why it follows from this report}</li></ul>
</div>

<!-- With a firm name: "Prepared by {FIRM_NAME} | Data sourced from Daloopa". Without one: only the text below. -->
<div class="footer">Data sourced from Daloopa</div>
</body>
</html>
```

### Delivery Requirement

Do not paste raw HTML source in the chat response.

Generate the report as a downloadable `.html` file artifact and render the HTML report for the user in the interface when possible. Where the steps also require a summary JSON file (or another file), deliver each as its own downloadable file artifact.

The chat response should only include:
1. A short confirmation that the HTML report (and any other file) was created
2. A download link to each file
3. Optional one-sentence note on what is included

The HTML document itself must be written to the file/artifact, not displayed inline as source code in chat.
If rendering is available, show the rendered HTML view rather than the raw HTML.
"""


_MD_1 = """\
### Metrics Definitions §1: Pull Windows

The **display window** is what the report shows. The **pull window** is what must be fetched to compute it. State both in the skill.

- YoY growth for N displayed quarters needs **N + 4** quarters.
- An LTM figure (or LTM-based ratio or multiple) at each of N quarter-ends needs **N + 3** quarters.
- Both together (LTM figures with YoY change) need **N + 7**.
- Never fill a gap by annualizing a quarter or by printing a placeholder: pull more history.

| Use | Display | Pull |
|---|---|---|
| Quarterly trend with YoY (tearsheet, earnings, deep dives) | 8 quarters | 12 |
| LTM ratios or multiples at 8 quarter-ends | 8 | 11 |
| LTM ratios with YoY, 8 quarter-ends | 8 | 15 |
| Own-history multiple range, 3 years | 12 quarter-ends | 15 |
| Annual-comparison scores (Metrics Definitions §6) | 2 fiscal years | 3 fiscal years of annual data, or 12 quarters |
| Acceleration (change in YoY growth), 8 quarters | 8 | 13 |
"""


_MD_2 = """\
### Metrics Definitions §2: Year-to-Date Cash Flows

Some companies report cash flow statement items cumulatively within the fiscal year (Q2 is six months, Q3 nine months). **Check this on the first cash-flow pull for every company, before any other calculation.**

- **Detect.** Order the quarters by fiscal period. If, in every fiscal year pulled, a flow item (operating cash flow, capex, D&A, SBC, repurchases, dividends) grows in absolute value from FQ1 through FQ4, and FQ4 is close to the annual figure, the series is year-to-date.
- **Convert.** `Q1 = YTD1`; `Qn = YTDn − YTD(n−1)` for n = 2, 3, 4. Label converted rows "(calc. from YTD)".
- **Assert in the script.** The four converted quarters must sum to the fiscal-year value. A quarterly series must not be differenced twice.
- Everything built on cash flow items inherits the error if this is skipped: EBITDA from D&A, FCF, LTM sums, buyback and dividend tables, accrual ratios.
"""


_MD_3 = """\
### Metrics Definitions §3: Periods

- Tool inputs are calendar quarters. Single-company reports label periods with the company's fiscal labels; cross-company reports use calendar labels. Never mix the two in one table.
- The fiscal year-end is not returned by the company lookup: infer it from the `fiscal_period` and `calendar_period` pair on any datapoint.
- Balance sheet dates and price dates follow the fiscal quarter-end, not the calendar month-end, when they differ.
- Guidance is filed under the quarter in which it was given. Pairing rules are in Earnings Methods.
"""


_MD_4 = """\
### Metrics Definitions §4: Core Definitions

All flow metrics in ratios are **LTM** (sum of the last four quarters). Balance sheet items are period-end unless "average" is stated; an average is the mean of the opening and closing balance of the LTM window. Computed values are labelled "(calc.)".

| Metric | Definition |
|---|---|
| EBITDA | `operating income + D&A`. SBC is not added back. Use Daloopa's `Derived \\| EBITDA` series where it exists and equals this. Company-reported "Adjusted EBITDA" is shown on its own row, named as such, and is never mixed with calculated EBITDA in one series, ratio or comparison. |
| Levered FCF | `operating cash flow − capex`. Say "SBC-burdened" when SBC is also deducted. Unlevered FCF is in Valuation Conventions. |
| Net debt | `total debt (short-term + long-term + finance leases) − cash and equivalents − short-term and long-term marketable securities`. Identical items to the EV bridge. Operating leases excluded unless the skill states a lease-adjusted version. |
| Leverage | `net debt ÷ LTM EBITDA`. Gross leverage uses total debt. Not meaningful when LTM EBITDA ≤ 0: say so. |
| Interest coverage | Primary: `LTM EBITDA ÷ LTM interest expense`. Secondary, labelled: `LTM EBIT ÷ LTM interest expense` and `(LTM EBITDA − LTM capex) ÷ LTM interest expense`. |
| Tax rate | As in Valuation Conventions §7. |
| NOPAT | `LTM EBIT × (1 − t)` |
| Invested capital | `total debt + total equity + non-controlling interests − cash − marketable securities` |
| ROIC | `NOPAT ÷ average invested capital` |
| Incremental ROIC | `(NOPAT now − NOPAT 3 years ago) ÷ (invested capital now − invested capital 3 years ago)`; state the window if shorter. NM when the denominator is ≤ 0. |
| Operating NWC | `accounts receivable + inventory + other operating current assets − accounts payable − accrued liabilities − deferred revenue`. Excludes cash, securities, debt and tax balances. |
| DSO / DIO / DPO | `ending AR ÷ quarter revenue × 91`; `ending inventory ÷ quarter COGS × 91`; `ending AP ÷ quarter COGS × 91` |
| Cash conversion cycle | `DSO + DIO − DPO`. Compare each quarter with the same quarter a year earlier, not sequentially. |
| Working-capital intensity | `Δ operating NWC ÷ Δ LTM revenue` over the same four-quarter span. NM when LTM revenue declines: show the sign of each term instead. |
| Cash conversion | `LTM CFO ÷ (LTM net income + LTM D&A + LTM SBC)`. Around 1.0x is normal. `CFO ÷ net income` alone is above 1.0x for nearly every company and is not a quality signal. |
| FCF conversion | `LTM levered FCF ÷ LTM net income` |
| Shareholder yield | `(LTM dividends + LTM gross repurchases) ÷ diluted market cap`. Net version, labelled: subtract LTM SBC. |

#### Accrual ratios

Both on an LTM basis, with thresholds that apply to that basis only.

- **Balance-sheet (Sloan):** `(LTM net income − LTM CFO) ÷ average total assets`.
- **Cash-flow (net operating assets):** `(LTM net income − LTM CFO − LTM investing cash flow excluding purchases, sales and maturities of investments) ÷ average NOA`, where `NOA = (total assets − cash − marketable securities) − (total liabilities − total debt)`.
- Default thresholds: above +10% is a flag, +5% to +10% is a watch item, and a rise of more than 5 points over four quarters is a flag at any level. A negative ratio is the normal state for a company with D&A and SBC and is not evidence of quality.

#### Buybacks

- **Average price paid** comes from the filing's repurchase table first, then repurchase dollars ÷ shares repurchased. Prices and share counts must be on one split basis (Valuation Conventions §5), and price windows follow fiscal-quarter dates.
- **Mark-to-market gain/(loss)** = `shares repurchased × (current price − average price paid)`. This is hindsight, not a verdict: do not call it value created or destroyed.
- **Buyback IRR**: outflows are repurchase dollars at each quarter; the terminal inflow is `shares repurchased × current price + cumulative dividends avoided on those shares`. Judge it against the cost of equity, and judge price discipline against a valuation anchor (a fresh `/dcf` or `/reverse-dcf`), not against the later share price alone.
- Net share change uses period-end basic shares, not the diluted weighted average.
"""


_MD_5 = """\
### Metrics Definitions §5: Unit Economics

- **CAC** = sales and marketing expense ÷ **gross** customer additions, and **LTV** = contribution margin per customer ÷ churn rate. Compute them only when gross adds and churn (or retention) are disclosed.
- Without those disclosures, show `S&M per net add (not CAC)` and stop: no LTV, LTV/CAC or payback.
- Cohort analysis requires disclosed cohort data. Do not infer cohort behavior from aggregate growth and retention.
- A reconciliation is a test only against an independently reported figure. `units × (revenue ÷ units) = revenue` is true by construction and proves nothing: reconcile to reported ARPU, ASP or segment revenue instead.
- Price / volume / mix: `volume effect = ΔQ × P₀`; `price effect = ΔP × Q₁`, with P at constant mix; `mix effect = revenue change − volume − price`. Show the residual rather than forcing it to zero.
"""


_MD_6 = """\
### Metrics Definitions §6: Composite Scores

Show every input and every index. If an input is missing, print "not computable: missing {input}"; never estimate it. All three compare fiscal year `t` with `t−1` (or two non-overlapping LTM periods). None applies to banks, insurers or other balance-sheet financials: print "not applicable".

**Beneish M-Score**

| Index | Formula | Higher means |
|---|---|---|
| DSRI | `(AR_t ÷ Sales_t) ÷ (AR_t−1 ÷ Sales_t−1)` | Receivables growing faster than sales |
| GMI | `gross margin_t−1 ÷ gross margin_t` | Margin deteriorated |
| AQI | `[1 − (current assets + net PP&E + securities) ÷ total assets]_t ÷ [same]_t−1` | More soft assets |
| SGI | `Sales_t ÷ Sales_t−1` | Faster growth |
| DEPI | `[dep ÷ (dep + net PP&E)]_t−1 ÷ [dep ÷ (dep + net PP&E)]_t` | Depreciation rate slowed |
| SGAI | `(SG&A_t ÷ Sales_t) ÷ (SG&A_t−1 ÷ Sales_t−1)` | SG&A growing faster than sales |
| LVGI | `[(current liabilities + long-term debt) ÷ total assets]_t ÷ [same]_t−1` | Leverage rose |
| TATA | `(income from continuing operations − CFO)_t ÷ total assets_t` | More accruals |

`M = −4.84 + 0.920·DSRI + 0.528·GMI + 0.404·AQI + 0.892·SGI + 0.115·DEPI − 0.172·SGAI + 4.679·TATA − 0.327·LVGI`. Above −1.78 is a flag. GMI and DEPI are prior-year over current-year; the other ratio indices are current over prior.

**Piotroski F-Score** — one point each, 0 to 9: (1) ROA > 0; (2) CFO > 0; (3) ROA higher than prior year; (4) CFO > net income; (5) long-term debt ÷ average assets lower; (6) current ratio higher; (7) no net new shares issued; (8) gross margin higher; (9) asset turnover higher. ROA = net income ÷ beginning total assets. 8-9 strong, 0-2 weak.

**Altman Z** — a distress score; it belongs to credit analysis.

| Variant | Use for | Formula | Zones |
|---|---|---|---|
| Z | Public manufacturers | `1.2·X1 + 1.4·X2 + 3.3·X3 + 0.6·X4 + 1.0·X5` | > 2.99 safe; < 1.81 distress |
| Z″ | Non-manufacturers, services, technology | `6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4″` | > 2.6 safe; < 1.1 distress |

`X1` = working capital ÷ total assets; `X2` = retained earnings ÷ total assets; `X3` = EBIT ÷ total assets; `X4` = market value of equity ÷ total liabilities; `X4″` = book equity ÷ total liabilities; `X5` = sales ÷ total assets.
"""


_MD_7 = """\
### Metrics Definitions §7: Reading Filings

Read the section that holds the answer; search only for what a section does not cover.

1. List filings with `discover_company_documents` for the quarters needed.
2. Read the named section with `get_document_content`. Choose the section without asking the user. If section boundaries are unusable (one section holds most of the filing), fall back to step 3 and say so.
3. Then at most **8 phrase-level searches** per report (default), one phrase and one quarter per call, latest quarter first. Use filing wording, never single common words or word stems. Stop when the question is answered; if one rephrasing finds nothing, record the gap.

| Analysis | Read |
|---|---|
| Debt stack, maturities, covenants, rates | Debt footnote and liquidity section of the latest 10-K, updated by the latest 10-Q |
| Buybacks: shares, average price, authorization | Issuer purchases table (Item 5 in the 10-K, Part II Item 2 in the 10-Q) |
| Business model, customers, suppliers, competition | Item 1 (Business) of the latest 10-K |
| Supplier and customer concentration | Item 1, Item 1A, and the concentrations or segment note |
| Revenue quality, deferred revenue, contract assets | Revenue recognition note |
| Segments and geographic mix | Segment note |
| Controls, restatements, auditor | Item 9A, Item 4.02 and 4.01 8-Ks |
| Non-GAAP reconciliation | Earnings press release (8-K exhibit) |
| Guidance, tone, Q&A | Latest earnings call transcript in full (non-internal version) |
| Governance, pay, ownership | Proxy statement (DEF 14A). If Daloopa does not carry it, write "not sourced". |
| Acquisitions and impairments | Business combinations and goodwill notes |
"""


_MD_8 = """\
### Metrics Definitions §8: Sector Applicability

| Metric family | Not meaningful for | Use instead |
|---|---|---|
| EBITDA, net debt, leverage, coverage, maturity wall | Banks, insurers, brokers, specialty finance; the finance arm of an industrial | Capital ratios, reserve coverage, funding mix, liquidity ratios |
| Gross margin, cash conversion cycle, operating NWC | Banks, insurers | Net interest margin, provisions vs. charge-offs, combined ratio, reserve development |
| Levered FCF, FCF conversion | Banks, insurers; REITs | Earnings and capital generation; FFO and AFFO |
| Beneish, Piotroski, Altman | Balance-sheet financials | Not applicable |
| RM / WIP / FG inventory split | Retailers, software, services, carriers | Total inventory days where inventory exists, otherwise omit |

A company with a captive finance arm is analyzed on an industrial ex-finance basis, with the split stated. A skill whose core analysis does not apply to the company says so at step 1 and either switches to the alternative or stops.
"""


_MD_9 = """\
### Metrics Definitions §9: Currency and ADRs

- Carry three fields through every calculation: `reporting_currency`, `price_currency`, `adr_ratio` (ordinary shares per ADR; 1 for ordinary shares).
- Market cap needs price and share count in the same currency and unit: `market cap = price × shares ÷ adr_ratio`, converted at a stated rate and date when currencies differ.
- Compare ratios, growth rates and margins across currencies. Compare absolute amounts only after converting, with the rate and date shown.
- Format amounts with the reporting currency's symbol or code. Do not print "$" for a non-dollar reporter.
"""


_EM_1 = """\
### Earnings Methods §1: Ingestion Gate: Is the Quarter in Daloopa Yet?

Run this before any analysis of a "just reported" quarter.

1. Take `latest_calendar_quarter` from `discover_companies`. Call it the **fundamentals quarter**.
2. List filings with `discover_company_documents` for that quarter and the one after it. Look for a results release (earnings press release, results 8-K, or equivalent) and note its filing date and the period it covers.
3. Decide:

| Situation | Action |
|---|---|
| The newest results release covers the fundamentals quarter | Proceed normally. |
| A results release exists for a quarter later than the fundamentals quarter | The print is filed but not yet ingested. Read the release with `get_document_content`, take figures from it, and label every one "(per filing)" with the document citation. Say at the top of the report that structured data is pending. |
| No release exists for the quarter the user asked about | Stop. Tell the user the quarter is not yet available and give the latest quarter that is. |

Never present the prior quarter as the new print. If the user names a quarter, analyze that quarter or stop.
"""


_EM_2 = """\
### Earnings Methods §2: Earnings Dates

- **Past dates** come from the filing date of the results release in `discover_company_documents`. Never estimate a date as quarter-end plus a number of days.
- **Next date**: give it only if the company has announced it, with the source. Otherwise write "not yet announced". If a rough expectation helps the reader, give last year's date for the same fiscal quarter, labelled as such.
- **"Has X reported yet?"** is answered from filing dates, not from comparing `latest_calendar_quarter` values across companies. Label the answer "per Daloopa coverage as of {date}".
- **Release timing** (before open or after close) is stated only when the release or call transcript shows it. Earnings Methods §3 does not depend on it.
"""


_EM_3 = """\
### Earnings Methods §3: Price Reaction

**Convention (state it in the report):** reaction = `close(D+1) / close(D−1) − 1`, where `D` is the release date from Earnings Methods §2 and `D−1`, `D+1` are the adjacent trading days. This two-day window captures both before-open and after-close reporters without needing to know which.

| Rule | Detail |
|---|---|
| Pulling prices | Use a `start_date`/`end_date` range from `D−5` to `D+5` and pick the closes from what is returned. Single dates are silently dropped (Stock Price Conventions, above). |
| Relative move | Where a benchmark is already pulled (peer median, the related set), also show reaction minus benchmark over the same window. Do not pull an index only for this. |
| Contamination | Flag any related name that had its own results release inside the window. Exclude it from averages. |
| Sample size | State `n` beside every average. With `n < 5`, show the observations in a table and no average. No bucket averages (for example "beat and raise") when a bucket has `n < 5`. |
| What to average | Default statistic is the mean absolute move, which says how much the stock moves on prints. Directional claims ("falls on beats") need `n ≥ 5` in the bucket. |
| Prices are adjusted | Closes are split- and dividend-adjusted. Returns are unaffected; do not compare an adjusted close with an as-reported per-share figure. |
"""


_EM_4 = """\
### Earnings Methods §4: The Expectations Bar: Three Names, Never Mixed

| Name | Definition | When it may be used |
|---|---|---|
| **Guidance** | What management said: the range or point, on its stated basis, for a stated period. | Always, cited. |
| **Guidance-implied bar** | `guide midpoint × (1 + median historical midpoint surprise)`, from the company's own record (Earnings Methods §5). It describes management's guiding habit. | Only with `n ≥ 6` like-for-like pairs. Always carries the note "derived from the company's guidance history; not Street expectations". Never called a whisper. |
| **Consensus** | Analyst estimates from a named source. | Only when sourced; name the source and date. Otherwise write "consensus not available". |

**Verdict vocabulary.** BEAT, MISS and IN-LINE are used only against one of the three benchmarks above, and the benchmark is named in the same cell: "BEAT vs guide midpoint", "MISS vs consensus (source)". Comparisons with the prior year or prior quarter use UP, DOWN, ACCELERATED, DECELERATED. A year-over-year decline is not a "miss".

A chart or table column uses one benchmark. Do not put a surprise versus guidance and a year-over-year change on the same axis.
"""


_EM_5 = """\
### Earnings Methods §5: Guidance-Versus-Actual Pairing

#### 5.1 Which guidance pairs with which actual

Rules are in **fiscal** terms. `FQn` is the company's fiscal quarter; `FY` its fiscal year.

| Guidance given on the call for… | Type | Pairs with |
|---|---|---|
| `FQn` | Quarterly ("next quarter") | Actual for `FQ(n+1)` |
| `FQ1`, `FQ2` or `FQ3` | Annual | Actual for the current `FY` |
| `FQ4` | Annual | Actual for the next `FY` |

Never compare guidance with the actual for the quarter in which it was given.

**Daloopa filing convention.** A guidance datapoint sits in the period of the quarter in which it was given, not the period it targets. Pull one extra quarter at the start of the window, and shift when pairing.

**Worked example (fiscal year ends in September).** The call for `FQ4'25` (July to September 2025, calendar `2025Q3`) is held in late October. It gives quarterly guidance for `FQ1'26` (October to December 2025) and annual guidance for `FY26`. Both datapoints are filed under calendar `2025Q3`. The quarterly guide pairs with the actual in calendar `2025Q4`; the annual guide pairs with the `FY26` actual, reported a year later. Applying a calendar-Q4 rule to this company would attach the annual guide to the wrong year.

#### 5.2 Rules for a valid pair

| Rule | Requirement |
|---|---|
| Basis | Pair like with like: GAAP with GAAP, non-GAAP with the same non-GAAP definition, constant-currency with constant-currency, ex-items with ex-items. If no basis-matched actual exists, exclude the pair and list it as "excluded: basis mismatch". |
| Polarity | Higher is favorable for revenue, margins, EPS, cash flow, bookings. Lower is favorable for opex, capex, tax rate, share count, leverage. Record polarity per metric; a "beat" is the favorable side. |
| Classification | Against the range: **above the high end**, **within range**, **below the low end**, translated to BEAT / IN-LINE / MISS by polarity. A point guide uses a default band of ±1% (amounts) or ±25bps (ratios). |
| Secondary number | Midpoint surprise: `(actual − midpoint) / |midpoint|` in percent for amounts; `actual − midpoint` in bps for ratios; absolute difference for EPS when `|midpoint| < $0.10`. |
| Directional guidance | "Low teens", "roughly flat", "modest improvement": record as text, state whether the actual was consistent with it, and keep it out of every statistic. Do not convert it to a number. |
| Raise / cut / maintain | Defined only between two guides for the same target period (for example the `FY26` guide in `FQ1` versus in `FQ2`). A quarterly guide has no prior value for its period, so it is never "raised". |

#### 5.3 Annual guidance

Track each fiscal year as one record: initial guide → each revision with its date → actual. Report the initial-guide surprise and the revision path. The three or four in-year updates for one fiscal year are one observation, never pooled with quarterly pairs or counted separately in a beat rate.

#### 5.4 Statistics and sample size

- Beat rate = BEAT pairs ÷ valid pairs. IN-LINE is not a beat. Report quarterly and annual records separately, and per metric before any overall figure.
- State `n` with every rate. A beat rate or a statement about credibility ("guides conservatively") needs `n ≥ 6` valid quarterly pairs for that metric (default threshold). Below that, show the table and say the record is too short to characterize.
- List excluded pairs and the reason.
"""


_EM_6 = """\
### Earnings Methods §6: Implied Remainder

Compute whenever full-year guidance exists, and always when it changes.

```
implied remainder (new)   = new FY guide midpoint − year-to-date actuals
implied remainder (prior) = prior FY guide midpoint − year-to-date actuals before this quarter − prior guide for this quarter (midpoint)
change in FY guide        = new FY midpoint − prior FY midpoint
quarter's beat            = this quarter's actual − prior guide for this quarter (midpoint)
implied change to the rest of the year = change in FY guide − quarter's beat
```

Read it as follows. A raise smaller than the quarter's beat is an implied cut to the remaining quarters. A maintained guide after a beat is an implied cut. A maintained guide after a miss is an implied raise that the remaining quarters must deliver. If the company gave no guide for the quarter, use the year-ago quarter's share of the full year to split the prior guide, and label the result an approximation. Show the implied remainder as growth versus the same quarters a year earlier, so the reader can judge whether it is achievable.
"""


_EM_7 = """\
### Earnings Methods §7: Reading the Call

1. **Full transcript first.** List the quarter's documents with `discover_company_documents`, choose the earnings call transcript (the non-internal version where two exist), and read it end to end with `get_document_content`: prepared remarks and Q&A. Skills that compare quarters (`/call-diff`) read the prior quarter's transcript the same way.
2. **Press release and filing** for figures, guidance tables and reconciliations: read the relevant section in full rather than searching.
3. **Searches are a fallback**, used when a transcript is unavailable or to check one earlier quarter for a specific phrase. Follow the search rules in the Data Access rules. Default cap: 8 searches per report on top of the documents read.

| Conclusion | Needs |
|---|---|
| What management said about a topic, guidance wording, a quoted passage | Passages are sufficient. |
| A metric or disclosure was dropped or newly introduced | The full release or transcript for both quarters. Absence from search results is not evidence of absence. |
| Which topics drew the most questions; a question was not answered; tone or hedging shifted | Full transcripts for the quarters compared. Without them, omit the finding. |
| Exact word or mention counts | Not supported. Describe emphasis qualitatively. |

Say in the report which documents were read in full.
"""


_EM_8 = """\
### Earnings Methods §8: Expert Calls in Earnings Work

`get_expert_call_transcripts` is optional and firm-gated; the never-block and citation rules are in the Data Access rules.

| Skill | Use |
|---|---|
| `/earnings-flash` | Not used. Speed matters more. |
| `/inflection`, `/screen` | Not used. |
| `/earnings-prep`, `/earnings-review`, `/guidance-tracker`, `/call-diff`, `/read-across`, `/thesis-tracker` | Optional. Triage every call on `summary`; read in full at most two calls dated within the last two quarters that bear on the specific question. One short section, each view labelled as expert opinion with affiliation and date. |
| `/expert-synthesis` | Owns the full treatment. It reads all calls up to its own stated cap and reports how many were read in full. |

State how many calls were returned and how many were read. Expert views are never inputs to a calculation and never the benchmark for a verdict.
"""


_EM_9 = """\
### Earnings Methods §9: Who Owns What

The owner does the full analysis. Every other skill gives at most two or three lines and a pointer, reusing the owner's report when one exists for the same quarter (reuse rule in the Data Access rules).

| Analysis | Owner | Others |
|---|---|---|
| First read of a print | `/earnings-flash` | — |
| Full analysis of the quarter | `/earnings-review` | — |
| Outbound read-through (what this print means for suppliers, customers, peers) | `/read-across` | `/earnings-review`: top three names, one line each. `/earnings-flash`, `/guidance-tracker`: none. |
| Inbound read-through (what others' prints mean for a company about to report) | `/earnings-prep` | — |
| Guidance accuracy history and the guidance-implied bar | `/guidance-tracker` | `/earnings-prep` and `/earnings-review` reuse it; if absent they compute only the pairs for the metrics they discuss. |
| Implied remainder | `/earnings-review` | `/call-diff` and `/earnings-flash` state the result in one line. |
| Quarter-over-quarter language diff | `/call-diff` | `/earnings-review`, `/guidance-tracker`, `/thesis-tracker`: note a change only when it bears on their conclusion. |
| Thesis scoring | `/thesis-tracker` | `/earnings-review` names the pillars the quarter confirmed or weakened, when an active (non-draft) thesis exists. |
| Cross-company ranking of changes | `/screen` | `/inflection` is the single-company version. |
"""


_EM_10 = """\
### Earnings Methods §10: Report Hygiene

- **Quarter tag** in the `<head>`: `<meta name="daloopa-quarter" content="2025Q3">`. It records which quarter the report reflects.
- **Titles and tables** use fiscal labels (`FQ4'25`) for single-company work and calendar labels for cross-company work, never mixed in one table.
- **Length targets** (defaults; the bottom-line block counts toward them):

| Skill | Target |
|---|---|
| `/earnings-flash` | One screen: bottom line, one key-numbers table, guidance change, up to three flags. At most one chart. |
| `/earnings-prep` | One page: when the company reports, the bar table, three metrics with thresholds, the top three inbound reads, the checklist. Everything else in a linked detail section. |
| `/earnings-review` | Bottom line, one results table, guide and implied remainder, three drivers, three risks. Supporting tables go in an appendix. |

A commentary block is required only where a table or chart changes the conclusion.

Reports that are not per-quarter (`/expert-synthesis`, `/thesis-tracker`) still set the `daloopa-quarter` meta tag to the latest quarter they reflect.
"""


_EM_11 = """\
### Earnings Methods §11: Trend and Inflection Statistics

For skills that rank changes across series (`/inflection`) or companies (`/screen`).

| Rule | Detail |
|---|---|
| Eligible series | P&L lines, segment lines and operating KPIs. Exclude balance-sheet lines, guidance series and duplicate GAAP/non-GAAP versions of one metric (keep the one management leads with). Cap the pull at the eligible set; do not pull every discovered series. |
| Window | 12 quarters, which gives 8 year-over-year growth rates and 7 changes in growth. |
| Polarity | Tag each series: higher is good (revenue, margin, users) or higher is bad (churn, costs, inventory days, share count). "Improving" and "deteriorating" follow the tag, not the sign. |
| Exclusions | Drop a series from ranking if the base period is zero, changes sign, or is under 1% of revenue (money series) or too small to be meaningful (unit series: state the judgment). |
| Two lists | Growth-rate series are ranked on the change in year-over-year growth (percentage points). Ratio series (margins, rates) are ranked on the year-over-year change in bps. Never mix them in one ranking. |
| Scaling | Score = latest change ÷ standard deviation of that series' own prior changes over the window. Rank on the score, and show the raw change beside it. Default threshold for "notable": score above 1.5. |
| Sustained versus one-off | "Sustained" requires the same direction in at least two consecutive quarters. Otherwise label it a single-quarter move. |
| Output | At most five in each direction. "None notable" is a valid result; do not fill the list. |
| Price comparison | Measure the stock from the close before the release that first showed the change (Earnings Methods §3) to now, not from quarter-end. |
| Cross-company screens | Percentile or median-relative screens need at least 8 companies (default). State the universe size. Use a separate metric set for banks and insurers, where gross margin, EBITDA and FCF do not apply. Show "n/m" for incremental margin when revenue declined. |

A series needs at least five prior quarter-to-quarter changes before its latest change is scored; with fewer, list it as "insufficient history" rather than ranking it.
"""


_VC_1 = """\
### Valuation Conventions §1: Sector Gate

Check at step 1, before pulling valuation data. When a method is skipped, the report says which and why.

| Company type | Do not use | Use instead |
|---|---|---|
| Banks, insurers, brokers, specialty finance, any company whose debt is its raw material | FCF DCF, EV-based multiples, net debt, leverage and coverage tests, LBO | P/E, P/TBV, ROE vs. cost of equity, dividend discount or excess-return model (`equity value = book value + PV of (ROE − cost of equity) × book value`) |
| Company with a captive finance arm | Consolidated EV and leverage | Value the industrial business on an ex-finance basis (exclude finance-arm debt and receivables); value the finance arm on P/TBV |
| REITs | EV/EBITDA on GAAP figures, P/E | P/FFO, P/AFFO, implied cap rate, NAV; debt/EBITDAre |
| Pre-revenue | All earnings and cash-flow multiples, LBO | EV/Sales on dated forward revenue only if sourced; cash runway; scenario or probability-weighted value |
| Loss-making with revenue | P/E, EV/EBITDA, FCF yield (all NM) | EV/Sales, EV/gross profit; DCF only with an explicit path to margin and a statement that value rests on that path |

**Financials, when a skill values rather than stops.** Excess-return model: `equity value = book value + Σ PV of (ROE − cost of equity) × beginning book value`, with a 5-year explicit period, ROE fading linearly to cost of equity by year 10, and cost of equity from CAPM (Valuation Conventions §7). Screening metric set for banks and insurers: P/E, P/TBV, ROE or ROTCE, net interest margin or combined ratio, loan or premium growth, and a credit-quality or reserve measure.
"""


_VC_2 = """\
### Valuation Conventions §2: Share Count

**Diluted shares for market cap and per-share value:**

```
diluted shares = period-end basic shares outstanding (latest balance sheet or cover page)
               + unvested RSUs and PSUs
               + in-the-money options by treasury stock method: options × max(0, 1 − strike ÷ P)
               + convertible shares if-converted, when P > conversion price
```

- `P` is the price being valued: the current close for market cap, the implied price for a DCF (iterate once: the share count depends on the answer), the offer price for a deal.
- A convertible counted as shares is removed from debt in the EV bridge. Never count it in both.
- **Fallback.** If option, RSU and convertible detail is not available, use the latest reported diluted weighted-average shares and say so in the table source line. For a loss-making company reported diluted equals basic: state that dilution is not captured.
- Use the same basis for the target and every peer in one comparison.
"""


_VC_3 = """\
### Valuation Conventions §3: Enterprise Value Bridge

One definition, for the target and for peers alike:

```
EV = diluted market cap
   + total debt (short-term + long-term + finance leases)
   + preferred stock
   + non-controlling interests
   − cash and equivalents
   − short-term AND long-term marketable securities
```

- `diluted market cap = close × diluted shares` (Valuation Conventions §2).
- **Operating leases are excluded** from debt for target and peers. A skill that includes them must do so for every company in the comparison and switch the denominator to EBITDAR.
- **Stated adjustments**, shown as separate labelled lines when material and disclosed: add unfunded pension deficit (after tax); subtract equity-method investments and other non-operating assets at stated value.
- Balance sheet items come from the latest reported balance sheet; the price is the valuation-date close.
- **Equity value from EV is the same bridge in reverse**, item for item. A skill may not add an item going one way and omit it going the other, or apply a full bridge to the target and a short one to peers.
- Net debt as a standalone metric is defined in Metrics Definitions and uses the same debt and cash items.
"""


_VC_4 = """\
### Valuation Conventions §4: Multiples

All multiples are **LTM** (the four quarters ending at the balance sheet date) unless labelled otherwise.

| Multiple | Definition |
|---|---|
| P/E | close ÷ LTM diluted EPS |
| EV/EBITDA | EV ÷ LTM EBITDA |
| EV/EBIT | EV ÷ LTM operating income |
| EV/Sales | EV ÷ LTM revenue. Do not use P/S. |
| FCF yield | LTM levered FCF ÷ diluted market cap |
| P/TBV | diluted market cap ÷ (common equity − goodwill − intangibles) |

Rules:
- **NTM multiples only with sourced consensus**, labelled "NTM (consensus, {source}, {date})". Never mix LTM and NTM in one statistic. A forward estimate applied to a multiple needs a multiple on the same basis.
- **History.** A multiple at a past quarter-end uses that date's close, that quarter's balance sheet and the four quarters ending then. N quarter-end multiples need N+3 quarters of fundamentals. Never annualize a single quarter. State the number of observations behind any "own-history" range.
- **Not meaningful (NM).** A multiple is NM when its denominator is negative or near zero, or when it exceeds the cap: 75x for EV/EBITDA and EV/EBIT, 100x for P/E, 30x for EV/Sales (defaults). Show "NM", exclude it from mean, median and percentiles, and report `n` beside every statistic.
- **Statistics.** Use the median as the central value and the 25th-75th percentile as the range. With fewer than 5 meaningful peers, show min-max and say so.
- **Implying value.** `implied EV = peer multiple × target metric`, then the Valuation Conventions §3 bridge to equity and Valuation Conventions §2 shares. Yields invert: `implied equity value = target LTM FCF ÷ peer median FCF yield`.
- **One EBITDA definition per comparison.** State whether it is operating income + D&A (the default, SBC left in as an expense) or company-adjusted. The definition behind a peer or deal multiple must match the definition of the target metric it is applied to. Do not apply a multiple of adjusted EBITDA to calculated EBITDA.
- **Calendarization.** For peers with different fiscal year-ends, use the four calendar quarters ending at the common `calendar_period`, never each company's own fiscal year.
- **Currency.** Multiples are ratios and compare across currencies; absolute values do not (Metrics Definitions).

**Sector multiples named in the sector gate.** `P/FFO = price ÷ LTM FFO per share` (use the company's reported FFO; AFFO only where reported, labelled). `EV/Gross profit = EV ÷ LTM gross profit`, used for loss-making companies where EV/EBITDA is not meaningful.
"""


_VC_5 = """\
### Valuation Conventions §5: Prices

- `get_stock_prices` closes are **split- and dividend-adjusted**.
- **Total shareholder return** over a window is `adjusted close(end) ÷ adjusted close(start) − 1`. Do not add dividends: they are already in the adjusted series. Compare with a total-return benchmark.
- **Splits.** Before combining prices with per-share figures or share counts from filings, check the window for a split (a step change in reported share count or EPS with no matching change in net income). If there is one, restate everything to a single basis and say which. Adjusted price × as-reported pre-split shares is wrong by the split factor.
- **Price actually paid** (buyback timing, deal premiums, issuance) needs the as-traded price. Use the price disclosed in the filing; if using the adjusted series as a proxy, label it and restrict it to windows with no split, noting the dividend adjustment.
- **Unaffected price** for a premium is the close on the last trading day before the first credible deal report, with that date stated.
- **52-week high and low** are on a closing basis.
- **Value date.** Market data is as of the valuation date; balance sheet items are as of the latest quarter-end. A DCF built as of the quarter-end is rolled forward before it is compared with today's price: `EV(today) = EV(quarter-end) × (1 + WACC)^(days since quarter-end ÷ 365)`.
"""


_VC_6 = """\
### Valuation Conventions §6: Unlevered Free Cash Flow

The cash flow discounted at WACC to reach an enterprise value:

```
UFCF = EBIT × (1 − t) + D&A − capex − ΔNWC
```

- EBIT is after stock-based compensation: SBC stays in as an expense and is not added back.
- From the cash flow statement, the equivalent is `OCF + interest expense × (1 − t) − interest income × (1 − t) − capex − SBC`.
- `t` is the tax rate from Valuation Conventions §7. `ΔNWC` uses operating NWC from Metrics Definitions.
- **`OCF − capex` is levered free cash flow.** It is after interest paid and received. It is the right figure for FCF yield, payout capacity and leverage tests, and the wrong figure to discount at WACC into an EV: doing so counts the cost of debt twice for a levered company and counts cash twice for a net-cash one.
- A skill may show unburdened UFCF (SBC added back) as a reference line, never as the base case.
"""


_VC_7 = """\
### Valuation Conventions §7: WACC

| Input | Rule |
|---|---|
| Risk-free rate | 10-year government yield in the reporting currency, with source and date. If unavailable: 4.5%, labelled "default assumption". |
| Equity risk premium | 5.5% (default assumption) |
| Beta | Sourced, with provider and window stated (typically 5-year monthly or 2-year weekly vs. the local index). If unavailable: 1.0, labelled. |
| Cost of equity | `Rf + beta × ERP` |
| Pre-tax cost of debt | `LTM interest expense ÷ average total debt over the same four quarters`. Annualize nothing from one quarter. If not computable: `Rf + 2.0%`, labelled. |
| Tax rate `t` | LTM income tax ÷ LTM pre-tax income, clamped to 15%-30%; outside that range or with a pre-tax loss, use the statutory rate and say so. |
| Weights | Market values: `E` = diluted market cap, `D` = total debt as in Valuation Conventions §3 |

```
WACC = E/(D+E) × cost of equity + D/(D+E) × pre-tax cost of debt × (1 − t)
```

Apply `(1 − t)` once. Flag for review, with the cause, if WACC is below `Rf + 1%` or above 15%, or if cost of debt exceeds cost of equity.
"""


_VC_8 = """\
### Valuation Conventions §8: Discounting and Terminal Value

- **Mid-year convention.** The cash flow of projection year `n` is discounted at `(1 + WACC)^(n − 0.5)`.
- **Perpetuity-growth terminal value**, year `N` final: `TV_pg = UFCF_N × (1 + g) ÷ (WACC − g)`, discounted at `(1 + WACC)^(N − 0.5)`.
- **Exit-multiple terminal value**: `TV_exit = EBITDA_N × exit multiple`, discounted at `(1 + WACC)^N`.
- **Cross-checks**, both shown:
  - `implied exit multiple = TV_pg × (1 + WACC)^0.5 ÷ EBITDA_N`
  - `implied g = (TV_exit × WACC − k) ÷ (TV_exit + k)`, where `k = UFCF_N × (1 + WACC)^0.5`
- **Terminal growth** `g` = 2.5% (default assumption). It may never be at or above `WACC − 2%`.
- **Projection horizon** is 5 years by default. A skill that uses a longer horizon or a fade states the per-year growth formula and the year in which growth reaches `g`.
- **Sensitivity grid.** WACC in rows, `g` in columns; the base case must be one of the cells and must equal the headline value; leave blank any cell where `WACC − g < 2%`.
- `/dcf` and `/reverse-dcf` use this section unchanged, so that the reverse DCF evaluated at the DCF's own inputs returns the DCF's enterprise value. A skill that departs from it states the gap in dollars.

**DCF low and high.** A DCF's reported range is two cells of its own sensitivity grid: low = WACC +1pt with terminal growth −0.5pt, high = WACC −1pt with terminal growth +0.5pt. These are what `/football-field` plots.

**Comparing a model value with today's price.** Roll the model's enterprise value forward from the balance-sheet date to the price date at WACC (Valuation Conventions §5) before comparing; a reverse DCF does the same.
"""


_VC_9 = """\
### Valuation Conventions §9: Peer Set

`/comps` owns the peer set. It starts from `discover_companies(industry_id=...)` for the target's `industry_id`, selects on business model, size and growth, and may add out-of-industry peers when each is labelled as an addition with a one-line reason. The set and the reasons are recorded in the comps summary block (Valuation Conventions §12).

Every other skill that needs peers reuses that set if the comps output exists and is fresh. Otherwise it builds the set by the same method and states it. A skill that deviates from the recorded set says what it changed and why. Peers are never chosen from memory.
"""


_VC_10 = """\
### Valuation Conventions §10: Deal Defaults

One set, for `/lbo`, `/merger-model`, `/buyer-universe`, `/precedent-transactions` and `/activism`. Every item is a default assumption, labelled as such in the report, and overridden by the user or by sourced deal terms.

| Item | Default |
|---|---|
| Control premium | 30% to the unaffected price; show 25% and 35% |
| Advisory and transaction fees | 2.0% of EV, expensed at close, excluded from run-rate EPS |
| Financing fees | 2.0% of new debt, capitalized and amortized over the debt's life |
| Existing debt | Refinanced at close at 101% of par unless stated portable |
| Minimum cash | 2% of LTM revenue stays on the balance sheet |
| LBO leverage | Senior up to 4.5x and total up to 6.0x LTM EBITDA, reduced until all three tests pass: `LTM EBITDA ÷ cash interest ≥ 2.0x`; `first-year levered FCF ÷ total debt ≥ 5%`; `sponsor equity ≥ 35% of total capitalization` |
| Interest rate on new debt | Risk-free + a stated spread; interest on average balances |
| Hold period and hurdles | 5 years; 20% and 25% sponsor IRR |
| Exit multiple | The target's **unaffected** LTM trading EV/EBITDA (or the peer median if lower), held fixed. It never rises with the price paid. |
| Management incentive pool | 10% of the exit equity gain; sponsor IRR is shown net of it |
| Strategic acquirer leverage ceiling | 3.5x pro forma net debt ÷ EBITDA, or the acquirer's stated target if disclosed |
| Merger consideration | 50% cash / 50% stock; show all-cash and all-stock |
| Synergies | 1% of target COGS + 3% of target SG&A, phased 25% / 50% / 100% over three years; one-time cost to achieve = 100% of run-rate synergies |
| Purchase accounting | Intangible step-up = 20% of the excess of purchase price over book, amortized over 10 years, with a deferred tax liability at `t` |
| Interest deductibility | Assume fully deductible, and state that statutory limits on interest deductions change and must be checked against current tax law. Do not quote a statutory percentage as fact. |

**Sources and uses** must balance and fund minimum cash once:

```
Sources = new debt + sponsor equity (or acquirer cash and new shares) + all existing target cash
Uses    = equity purchase price + existing debt refinanced (incl. call premium) + fees + minimum cash left on the balance sheet
```

**LBO returns attribution** foots to the sponsor's equity gain only with a costs line: EBITDA growth + multiple change + net debt reduction − fees and transaction costs − management incentive pool. Entry net debt is post-close net debt. Exit equity deducts the same preferred and non-controlling interests that entry EV included.

**Accretion test** for any consideration mix: a deal is accretive before synergies when

```
target LTM net income ÷ equity purchase price  >  %cash × after-tax cost of debt (or after-tax yield on cash used) + %stock × (acquirer EPS ÷ acquirer price)
```

Standalone and pro forma EPS use the same buyback and capital-return policy: `pro forma shares(t) = standalone acquirer shares(t) + new shares issued`.

**Items in the sources-and-uses identity that are easy to mishandle** (defaults, state any deviation): preferred stock is redeemed at close and is a use; non-controlling interests stay outstanding and are carried at a constant amount to exit; any change-of-control call premium on refinanced debt is a use and sits in the "fees and transaction costs" line of the returns attribution; in a strategic deal, combined cash above combined minimum cash is a source. Advisory fees are charged to equity at close and excluded from run-rate EPS; financing fees are capitalized and amortized over the debt's life. Debt pricing is risk-free plus a stated spread, with the spread labelled as a skill-level assumption.
"""


_VC_11 = """\
### Valuation Conventions §11: Acquirer Capacity to Pay

The leverage ceiling is on net leverage, so buyer cash is counted once, inside net debt:

```
max cash consideration = ceiling × (LTM EBITDA buyer + LTM EBITDA target)
                       − net debt buyer − net debt target − fees
```

subject to pro forma cash ≥ the combined company's minimum cash. Do not add "excess cash" on top: net debt already nets it. Count synergies in EBITDA only when stated as an assumption, with the amount. Consideration above this amount is funded with stock; show the resulting ownership split.
"""


_KPI_TAXONOMY_V2 = """\
### KPI Taxonomy

A starting point for `discover_company_series` keyword searches, not a closed list: always search for what THIS company actually discloses, and prefer the metrics management leads with on its earnings call.


| Business model | KPIs to search for | Revenue build |
|---|---|---|
| **SaaS / cloud** | ARR, net revenue retention, gross retention, RPO / cRPO, billings, customers, customers >$100K, cloud gross margin | Customers × ARR per customer, net of churn; or prior ARR × net retention + new logo ARR |
| **Consumer tech / internet** | DAU / MAU, ARPU, engagement or time spent, installed base, paid subscribers, ad impressions, price per ad | Users × ARPU; impressions × price per ad |
| **E-commerce / marketplace** | GMV, take rate, active buyers / sellers, order frequency, average order value | GMV × take rate; active buyers × orders × AOV × take rate |
| **Retail / restaurants** | Same-store sales, store count, openings and closures, average ticket, transactions / traffic, sales per square foot, unit-level margin | Stores × average unit volume; comp base × (1 + comp) + new unit contribution |
| **Telecom / media / streaming** | Subscribers, net adds, churn, ARPU, content spend, advertising revenue | Subscribers × ARPU, net of churn |
| **Hardware / devices** | Units shipped, ASP, attach rate, installed base, channel inventory | Units × ASP, plus services attach on the installed base |
| **Semiconductors** | Segment revenue by end market, wafer starts or capacity, utilization, ASP, inventory days, backlog, lead times | End-market units × content per unit; or capacity × utilization × ASP |
| **Financial services** | AUM and net flows, NIM, loan and deposit growth, net charge-offs, allowance / loans, fee income ratio, efficiency ratio, CET1 | Average earning assets × NIM + fee income; AUM × fee rate |
| **Insurance** | Premiums written and earned, combined ratio, loss ratio, expense ratio, reserve development, investment yield, book value per share | Earned premium × (1 − combined ratio) + investment income |
| **Pharma / biotech** | Product revenue by drug, scripts, patient starts, market share, pipeline stage, patent expiry dates | Patients × price net of gross-to-net; by product, risk-adjusted for pipeline |
| **Industrials / aerospace / defense** | Backlog, orders, book-to-bill, deliveries, utilization, aftermarket mix, price vs. volume | Backlog conversion + book-and-ship; deliveries × price |
| **Energy / materials** | Production volumes, realized price, reserves, unit costs (lifting, cash cost), capex per unit, hedge position | Volume × realized price − unit cost |
| **Airlines / travel / lodging** | ASMs / capacity, load factor or occupancy, yield, RASM / RevPAR, CASM ex-fuel, ADR, bookings | Capacity × load factor × yield; rooms × occupancy × ADR |
| **Payments / fintech** | Total payment volume, transactions, take rate, active accounts, transaction margin, loss rate | Volume × take rate |
| **Autos** | Deliveries / wholesale units, ASP, mix, inventory days, incentives, regulatory credits, energy or software revenue | Units × ASP by model line |

#### How to Use It

1. **Identify the model.** Many companies are hybrids. Use the row for each segment, not one row for the whole company.
2. **Search broadly, then narrow.** Run `discover_company_series` with the row's keywords plus the company's own terms. Record the exact series names and `series_id`s returned.
3. **Separate drivers from results.** Operating KPIs are business drivers (units, users, price, retention). Financial line items (revenue, margin, EPS) and capital return items (buybacks, dividends, share count) are not KPIs and belong in their own tables.
4. **Note disclosure gaps and changes.** If the company stopped reporting a KPI or changed its definition, say when. A dropped metric is often a signal.
5. **Use the revenue build.** Where a skill projects or decomposes revenue, start from the build in the third column and show the arithmetic.
"""


# ============================================================================
# /setup — SKIPPED
# Interactive setup wizard for Claude Code auth. Not an analytical skill.
# ============================================================================


# ============================================================================
# 1. ANALYTICAL HTML SKILLS
# ============================================================================


@daloopa_mcp.prompt
def earnings_review(ticker: str) -> str:
    """Earnings Review"""
    return f"""\
Perform a comprehensive earnings analysis for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_GUIDANCE_RULES}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Core Financial Metrics
Calculate 8 quarters backward from `latest_calendar_quarter`. Search for and pull:

**Income Statement:** Revenue, Gross Profit, Operating Income/EBIT, EBITDA (compute as Op Income + D&A if not reported — label "(calc.)"), Net Income, Diluted EPS, SG&A, R&D.

**Cash Flow:** Operating Cash Flow, CapEx, Free Cash Flow (OCF - CapEx — label "(calc.)"), D&A.

Mark derived metrics "(calc.)". Flag one-time items with footnotes.

### 3. Company-Specific KPIs
{_KPI_TAXONOMY}

Search by name, plus cast a wider net. Also search for segment/product and geographic revenue breakdowns. Pull same 8-quarter period. Note gaps.

### 4. Growth & Margins
- YoY revenue growth for each of the last 4 quarters
- Gross, operating, EBITDA, net margin trends over 8 quarters
- EPS growth YoY for each of the last 4 quarters
- Segment and geographic revenue YoY growth (most recent quarter)
- KPI growth rates where applicable
- Note seasonality if applicable

### 4.5. Cost Structure & Margin Drivers

**COGS Analysis:** Pull product/services COGS if available. Identify 3-5 biggest cost items and YoY trends. Is COGS growing faster or slower than revenue?

**OpEx Breakdown:** R&D and SG&A separately for 8 quarters. Compute R&D % and SG&A % of revenue trends. Flag quarters where OpEx growth exceeds revenue growth (operating deleverage).

**Margin Driver Synthesis:** For each major margin (gross, operating, net), 1-2 sentences on drivers: pricing power vs cost inflation, mix shift, scale leverage, one-time items, FX impact.

### 5. Guidance vs Actuals
Search for guidance series (revenue, EPS, margin, OpEx, KPI guidance). If available:
- Pull guidance and actuals; apply +1 quarter offset
- Calculate beat/miss amounts and percentages
- Note patterns (consistent beats, narrows, etc.)
- For directional guidance, compare against actual growth rate
If no formal guidance exists, note that.

### 6. Consensus Context
If consensus estimates are available: consensus revenue/EPS vs actual (beat/miss vs Street), estimate revision trends, note source. If unavailable, note "consensus data not available."

### 7. Management Commentary
Search SEC filings via `search_documents` with multiple keyword sets:
- "results" or "record" — earnings highlights
- "outlook" or "guidance" — forward commentary
- Strategy-specific terms for {ticker} (e.g., "AI", "cloud", "subscribers")
- If empty, try broader single-keyword searches

Extract: results/drivers, forward outlook, segment highlights, notable call-outs, direct quotes with document citations.

### 7.2. Expert Call Color (optional)
Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip this step and leave expert-call content out of the report.

Otherwise, triage by `summary` and read the calls most relevant to this quarter (favor recent `call_date`). Extract what insiders say about demand, pricing, competition, margins and product adoption, and set it against Step 7:
- **Confirms**: where expert views back up management's narrative or the reported numbers
- **Contradicts**: where experts see something different (e.g., softer demand than management describes, share loss, pricing pressure) — these are the most valuable
- **Ahead of the numbers**: trends experts flag that haven't shown up in reported results yet

Label each point as expert opinion, state the `interviewed_affiliation`, and cite every one: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 7.5. News Context & Stock Reaction
**Stock price reaction (from Daloopa):**
Use `get_stock_prices` (see Section 1.7) to get the actual post-earnings price move. Pull prices for a window around the earnings date: `start_date` = 1 trading day before the likely earnings date (estimate from the `latest_calendar_quarter` end + ~30-45 days), `end_date` = 3 trading days after. Compute the next-day percentage change from the pre-earnings close to the post-earnings close. This gives you the hard number for "how did the stock react."

Also pull the current stock price (3 most recent calendar days) so the report includes where the stock trades NOW relative to the post-earnings reaction.

**Web search for context:**
Web search for:
1. "{ticker} [company name] earnings [latest quarter]" — analyst reactions
2. "{ticker} analyst price target" — sell-side sentiment

{_SOURCE_QUALITY}
Distill into 3-5 bullets:
- How did the stock react to earnings? (use the actual price data from `get_stock_prices`, not just search results)
- What were the key analyst takeaways or debates?
- Any price target changes or rating changes post-earnings?
- Any macro/industry context that affected the quarter?

### 7.6. Forward Outlook & Revenue Drivers

**Forward Guidance:** What is management guiding? Conservative or aggressive vs historical beat rate, run rate, consensus? How does it compare to trailing trends?

**Revenue Decomposition:** Volume vs price vs mix. Unit economics: units x ASP, subscribers x ARPU, GMV x take rate. What must happen for growth to sustain?

**KPI Trajectory:** Connect KPI trends to revenue outlook. Flag backlog/RPO/deferred revenue as leading indicators. Note KPI-to-revenue divergences.

**Trend Synthesis:** Accelerating, decelerating, or plateau over 4-8 quarters? Most important metric to watch next quarter? Are KPIs leading or lagging financials?

**Risks:** What could break? 2-3 biggest risks: competitive, macro, product cycle, regulatory, concentration.

### 7.7. Read-Throughs & Competitive Implications

Every company's earnings contain signal about adjacent companies — suppliers, customers, competitors, and the broader industry.

**Identify the Read-Through Universe:**
- **Suppliers**: If revenue/COGS/CapEx changed materially, which suppliers feel it? (e.g., AAPL iPhone strength → TSMC, Broadcom, Corning benefit)
- **Customers**: If this company is a major input, what do pricing/volume trends imply? (e.g., TSMC price increases → margin pressure for AAPL, AMD, NVDA)
- **Direct competitors**: How does this quarter compare to peers? Gaining or losing share?
- **Indirect competitors / substitutes**: Demand shifting between categories?
- **Industry bellwether signals**: What do results say about the macro/sector?

**For each read-through (aim for 5-8), state:**
1. **The affected company** (ticker + name)
2. **The specific data point** from this earnings that creates the read-through — cite the Daloopa figure
3. **The implication** — bullish or bearish for the adjacent company, and why
4. **Confidence level** — direct/disclosed (high) or inferred/estimated (moderate)?

**Sequencing context:** Note whether {ticker} reported before or after peers this earnings season. If early, read-throughs are predictions; if late, compare against what peers already reported.

**Web research:** Run 1-2 searches to validate:
- "{ticker} earnings read through implications" — analyst commentary on cross-company signals
- "{ticker} [peer ticker] competitive positioning" — specific competitive dynamics

Present grouped by relationship type: Suppliers / Customers / Competitors / Industry. Each read-through = 2-3 sentences with data citation, affected name, and implication.

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Executive summary (2-3 sentences + 2-3 most notable findings)
- Core financial metrics table (8 quarters, periods as columns)
- Segment and geographic revenue tables
- KPI table (with gap notes)
- Margin trends table (8 quarters) + cost structure commentary
- YoY growth rates table (last 4 quarters)
- Guidance vs actuals table (if applicable) with pattern analysis
- News context
- Forward outlook and revenue drivers
- Management commentary with quotes and document citations
- Expert call color — confirms / contradicts / ahead of the numbers, each with its expert call citation (only if expert calls were available)
- Read-throughs & competitive implications (grouped by Suppliers / Customers / Competitors / Industry)

Highlight 2-3 findings with critical lens: quality of earnings, red flags, what the market is missing.
"""


@daloopa_mcp.prompt
def tearsheet(ticker: str) -> str:
    """Tearsheet"""
    return f"""\
Generate a concise company tearsheet for {ticker}. Quick one-page overview — the snapshot an analyst pulls up before a meeting.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 1b. Current Stock Price
Get the current stock price using `get_stock_prices` (see Section 1.7). Pass `company_id` and `dates` for the 3 most recent calendar days — use the most recent returned close price. Include the price, date, and a simple context line (e.g., 52-week range or YTD change if you have enough history from a quick `start_date`/`end_date` pull of the last 12 months). Display this prominently at the top of the report next to the company name.

### 2. Key Financials
Calculate periods backward from `latest_calendar_quarter` (8 quarters total: last 4 + year-ago for each to enable YoY). Revenue, Gross Profit, Operating Income, EBITDA (compute as Op Income + D&A if needed — "(calc.)"), Net Income, Diluted EPS, Operating Cash Flow, CapEx, Free Cash Flow (OCF - CapEx — "(calc.)").

### 3. Key Operating KPIs
Strictly **business-driver metrics** — NOT financial statement items.

{_KPI_TAXONOMY}

Search by name plus wider net. Also search segment/product and geographic revenue.

If the company discloses few KPIs, acknowledge the gap explicitly. Always search broadly — try "installed", "active", "subscriber", segment-level margins.

### 3b. Capital Return
Pull share count, share repurchases, dividends paid. Separate section from KPIs.

### 4. Key Ratios
Show 4-quarter trend with YoY for EACH quarter: Gross Margin %, Operating Margin %, EBITDA Margin %, Net Margin %, Revenue Growth YoY, EPS Growth YoY. Note seasonality if applicable.

### 5. Recent Developments
Search most recent 2 quarters of filings via `search_documents`:
- "results" / "record" — earnings highlights
- "outlook" / "guidance" — forward commentary
- Strategy-specific terms for {ticker}

Extract: business description (2-3 sentences), key developments, management priorities, notable quotes. 3-5 bullets max.

**Expert calls (optional):** Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, triage by `summary` and add 1-2 bullets with the most notable recent insider view (demand, pricing, competition), labelled as expert opinion and cited: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 6. Five Key Tensions
5 most critical bull/bear debates. Each is one line framing both sides. Alternate bullish/bearish leaning. Every tension references a specific data point.

### 7. News Snapshot
Web search for recent context. Distill into 3-5 key events from last 6 months: date, one-line headline, sentiment tag (Positive / Negative / Mixed / Upcoming).

{_SOURCE_QUALITY}

### 8. What to Watch
**Quantitative Monitors** — 5 metrics with thresholds:
"Metric: current value → bull threshold / bear threshold"
Choose the 5 that matter most for THIS company's thesis.

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
1. Company Overview (2-3 sentences)
2. Five Key Tensions (numbered, with data citations)
3. Key Financials table (4 quarters, derived metrics marked "(calc.)")
4. Segment / Geographic Breakdown table
5. Key Operating KPIs table (business-driver only; note gaps)
6. Capital Return table
7. Margins & Growth table (each quarter's YoY)
8. Recent Developments (bullets with document citations)
9. News Snapshot (3-5 events with sentiment tags)
10. What to Watch (5 quantitative monitors)

Close with 2-3 sentence honest assessment: biggest risk, valuation warranted?
"""


@daloopa_mcp.prompt
def industry(tickers: str) -> str:
    """Industry"""
    return f"""\
Perform an industry comparison across these companies: {tickers}

(Tickers are space-separated. Look up each one.)

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}

## Analysis Steps

### 1. Company Lookups
Look up all tickers using `discover_companies`. For each company, capture:
- `company_id`
- `latest_calendar_quarter` — use the earliest `latest_calendar_quarter` across all companies as the anchor for period calculations
- `latest_fiscal_quarter`
- Note each company's fiscal year end — critical for calendar quarter alignment
- Firm name for report attribution (default: "Daloopa")

### 2. Comparable Financial Metrics
Calculate 8 quarters backward from the anchor `latest_calendar_quarter`. For each company, pull:

**Income Statement:** Revenue, Gross Profit/Margin, Operating Income/Margin, EBITDA (compute if needed — "(calc.)"), Net Income/Margin, Diluted EPS, R&D Expense, Stock-Based Compensation.

**Cash Flow:** Operating Cash Flow, CapEx, Free Cash Flow (OCF - CapEx — "(calc.)"), D&A.

### 3. Company-Specific KPIs
{_KPI_TAXONOMY}

For each company, discover and pull the most relevant KPIs. Note which are common across the group (apples-to-apples) vs unique. For mixed-sector comparisons, focus on KPIs for largest revenue segments.

### 4. Normalize & Compare
- **Calendar quarter alignment is critical.** Map fiscal quarters to calendar quarters.
- Build side-by-side comparison tables
- Calculate margins for ALL 4 recent quarters (not just latest)
- Calculate YoY growth rates for each of the last 4 quarters

### 5. Ranking & Analysis
- Rank companies on each key metric (revenue growth, margins, FCF yield, etc.)
- Identify leader and laggard per metric
- Flag outliers (unusually high/low margins, accelerating/decelerating growth)
- Compute R&D % of revenue and SBC % of revenue per company
- Show segment YoY growth rates for most recent quarter
- Flag one-time items that distort comparisons

### 6. Document Search
For each company, search most recent 2 quarters via `search_documents` with multiple queries:
- "competition" / "market share" — competitive positioning
- "industry" / "market" / "demand" — industry trends
- "differentiate" / "advantage" — strategic differentiation
- "growth" / "opportunity" — growth strategy
- "macro" / "headwind" / "tariff" — headwinds

Extract per company: competitive position, strategic priorities, industry/macro commentary, references to competitors. If sparse, try broader keywords.

**Expert calls (optional):** For each company, call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls for a company, skip it for that company. Otherwise, triage by `summary` and look for insider views on competitive position, share shifts, pricing and customer switching — especially calls that mention other companies in the comparison set. Label each as expert opinion and cite: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary header listing all companies with fiscal year ends
- Side-by-side financial metrics table (last 4 calendar quarters, companies as columns)
- Trailing 4Q totals for revenue, operating income, net income, EPS, OCF, CapEx, FCF
- Margin trend table: gross, operating, net for ALL 4 quarters per company
- Growth table: Revenue YoY and EPS YoY for each of last 4 quarters per company
- R&D and SBC comparison: % of revenue per company
- Segment revenue tables per company with YoY growth
- KPI comparison (common vs company-specific)
- Cash flow comparison: OCF, CapEx, FCF, CapEx % of revenue
- Rankings summary table
- Competitive insights from filings with document citations
- Expert call views on competitive position, with expert call citations (only if expert calls were available)
- Calendar quarter alignment note

Give a clear competitive verdict: Who is winning/losing? Strongest position and why? Most vulnerable? Structurally mispriced? Don't hedge — rank honestly.
"""


@daloopa_mcp.prompt
def bull_bear(ticker: str) -> str:
    """Bull / Bear"""
    return f"""\
Build a bull/bear/base case scenario framework for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 1b. Current Stock Price
Get the current stock price using `get_stock_prices` (see Section 1.7). Pass `company_id` and `dates` for the 3 most recent calendar days — use the most recent returned close price. This is the anchor for scenario comparison: each scenario's implied value will be compared against this price to show upside/downside.

### 2. Historical Financial Baseline
Calculate 8 quarters backward from `latest_calendar_quarter`. Pull: Revenue, Gross Profit/Margin, Operating Income/Margin, EBITDA (compute if needed — "(calc.)"), Net Income, Diluted EPS, Operating Cash Flow, CapEx, Free Cash Flow (OCF - CapEx — "(calc.)"), Segment revenue, Geographic revenue.

Compute trailing 4Q totals for revenue, EBITDA, net income, EPS, FCF — these are the scenario baseline. Flag one-time items.

### 3. Key Operating KPIs
{_KPI_TAXONOMY}

Search and pull those KPIs — building blocks for bottoms-up scenario math. Also pull capital allocation data: share count, buybacks, dividends.

### 4. Qualitative Research
Search filings via `search_documents` with multiple queries:
- "risk" / "uncertainty" / "challenge" — risk factors
- "growth" / "opportunity" / "expansion" — growth drivers
- "competition" / "market share" — competitive dynamics
- "outlook" / "guidance" / "expect" — management outlook
- "repurchase" / "dividend" — capital allocation
- "tariff" / "regulatory" — macro/regulatory

**Expert calls (optional):** Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, triage by `summary` and pull insider views on demand, pricing, competition and margins. Use them to sharpen scenario assumptions (e.g., an expert-flagged share loss belongs in the bear case) — label each as expert opinion and cite: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 5. Consensus Positioning
If consensus available: note where consensus revenue/EPS sits vs your base case, whether market is positioned closer to bull or bear, recent revision trends. If unavailable, skip.

### 6. Construct Three Scenarios

For each scenario, build a **bottoms-up revenue model** showing segment-level assumptions (units x ASP, subscribers x ARPU, segment growth rates). Show the math.

**Bull Case:** Most favorable realistic trajectory. Revenue acceleration, margin expansion, KPI improvement, favorable macro/competitive shifts. Quantify using historical highs. Show segment build. List catalysts. Consider buyback amplification of EPS.

**Base Case:** Extrapolation of current trends. Continuation of recent growth, stable margins, steady KPI progression. Most likely scenario grounded in last 4-8 quarters. Show segment build. Reference historical analogs.

**Bear Case:** Realistic downside risks. Revenue deceleration, margin compression, KPI deterioration, competitive/macro headwinds. Quantify using historical lows and filing risk factors. Show segment build. List risks. Consider capital allocation in downturns.

**Probability Weighting:** Don't default to 25/50/25. Assign probabilities informed by the most recent data:
- If recent results accelerating → weight bull higher
- If macro headwinds intensifying → weight bear higher
- Explain your reasoning

**Be honest about which scenario is most likely.** Don't default to bullish framing. If the bear case is more probable, say so clearly. If the bull case requires multiple things to go right simultaneously, acknowledge that compounds the risk.

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Company overview and current state
- Historical financial data table (8 quarters, with computed EBITDA/FCF)
- Trailing 4Q totals as scenario baseline
- Segment and geographic revenue tables
- KPI trends table
- Capital allocation summary
- Three scenario sections each with: key assumptions, bottoms-up segment build, implied revenue/margin/EPS trajectory, implied KPI trajectory, catalysts/risks
- Probability-weighted summary with reasoning
- Risk factors and growth drivers from filings (document citations)
- Expert call views mapped to the scenarios they support, with expert call citations (only if expert calls were available)
- Summary comparison table across scenarios
- Key swing factors — 3-5 variables that determine which scenario plays out

Highlight: most likely scenario and why, key swing factors, where the market is currently positioned.
"""


@daloopa_mcp.prompt
def guidance_tracker(ticker: str) -> str:
    """Guidance Tracker"""
    return f"""\
Track management guidance accuracy for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_GUIDANCE_RULES}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Discover Guidance Series
Search with keywords: "guidance", "outlook", "estimate", "forecast", "target".

**Financial guidance:** Revenue, EPS, operating income/margin, EBITDA, segment revenue, CapEx, FCF guidance.

**Operational KPI guidance** (often more informative than financial): subscriber/user count, unit shipments, ARPU/ASP, same-store sales, GMV/bookings, net revenue retention, store openings, production volume guidance. Search explicitly: "subscriber guidance", "unit guidance", "ARPU guidance", etc.

### 3. Pull Guidance Data
Calculate 8+ quarters backward from `latest_calendar_quarter`. Pull all discovered guidance series for those periods.

### 4. Pull Actual Results
For each guidance metric, pull corresponding actual result series for the same periods.

### 5. Build Guidance vs Actuals Tracker
Apply offset rules:
- Quarterly: Q(N) guidance → Q(N+1) actual
- Annual from Q1/Q2/Q3 → current FY actual
- Annual from Q4 → next FY actual

For each pair: guidance value, actual value, delta (actual - guidance), beat/miss % ((actual - guidance) / |guidance| x 100), classification (Beat / In-line / Miss using +/-1% threshold).

### 6. Pattern Analysis
- Overall beat rate (% of quarters actual > guidance)
- Average beat/miss magnitude
- Trend in accuracy (tighter? more conservative? less reliable?)
- Metrics where management is notably conservative or aggressive
- Guidance range width trends

**Management credibility assessment:** If consistently beating by similar margin, call out sandbagging — 100% beat rate may mean guidance is uninformative. If guidance cut/missed, assess whether management acknowledged honestly. Flag patterns where qualitative language didn't translate to results.

### 7. Commentary from Filings
Search via `search_documents`:
- "guidance" / "outlook" — explicit guidance language
- "similar to" / "consistent with" / "growth rate" — qualitative/directional guidance
- "change" / "methodology" / "no longer providing" — methodology changes
- "assumes" / "includes" / "excludes" — assumptions behind guidance

Extract direct quotes with document citations.

### 7.5. Guidance Read-Throughs to Adjacent Companies

When a company raises, cuts, or materially changes its guidance, the implications often matter more for adjacent names than for the company itself.

**For each major guidance change identified in the tracker, analyze implications for adjacent companies:**

- **Suppliers**: Revenue/CapEx guidance changes directly affect supplier order books. A CapEx raise = purchase orders for equipment/component suppliers. A revenue guide-down signals softer demand upstream.
- **Customers**: If this company supplies critical inputs, pricing or capacity guidance affects customer margins. Price increases = margin headwind. Capacity expansion = supply relief.
- **Competitors**: Guidance on market growth, pricing, or demand is often the most honest signal about the competitive landscape. Guiding for share gains = direct share loss for competitors.
- **Channel partners / distributors**: Volume guidance changes affect channel inventory and distributor revenue.

**For each read-through (aim for 4-6), state:**
1. **The guidance data point** — which metric changed, by how much, in which quarter's call
2. **The affected company** (ticker + name)
3. **The implication** — bullish or bearish, with specific logic
4. **Timing** — next-quarter impact or multi-quarter trend?

**Focus on highest-signal guidance changes:**
- Raises after conservatism → strong inflection signal
- "Reaffirmed" when market expected a raise → often more bearish than an explicit cut
- New metrics being guided on (or old metrics withdrawn) → management redirecting attention
- Segment-level guidance changes → more specific read-throughs than consolidated figures
- KPI guidance (subscriber adds, unit volumes, ARPU) → most direct read-through to suppliers and competitors

**Web research:** Search "{ticker} guidance change implications read through" for analyst commentary on cross-company signals.

{_SOURCE_QUALITY}

Present as a structured section after Pattern Analysis, grouped by guidance change (each major guide raise/cut gets its own sub-block with read-throughs beneath).

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary with company name, ticker, period covered
- Quarter mapping reference table showing +1 offset explicitly
- Main tracker table: Guidance Source, Metric, Guidance, Actual Period, Actual, Delta, Beat/Miss (with Daloopa citations)
- Summary statistics (beat rate, avg beat/miss by metric)
- Pattern analysis narrative
- Guidance read-throughs to adjacent companies (grouped by guidance change, with affected tickers and implications)
- Key guidance quotes from filings with document citations

Highlight key patterns (e.g., "beat revenue guidance 7 of 8 quarters by avg 2.3%"). Include honest credibility verdict: is guidance informative or performative?
"""


@daloopa_mcp.prompt
def inflection(ticker: str) -> str:
    """Inflection"""
    return f"""\
Detect the biggest financial and operating inflections for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Broad Series Discovery
Cast a wide net to discover ALL available series. Search with multiple keyword sets:
- Financial: "revenue", "income", "profit", "margin", "eps", "cash flow"
- Operating: "subscriber", "user", "customer", "unit", "arpu", "retention"
- Segment: "segment", "product", "service", "geographic"
- Balance sheet: "debt", "asset", "equity", "cash"
- Other: "backlog", "bookings", "pipeline", "store", "employee"

Collect all unique series IDs. Goal is comprehensiveness.

### 3. Pull 8 Quarters
Calculate 8 quarters backward from `latest_calendar_quarter`. Pull all discovered series for those periods. This gives enough history to compute both QoQ and YoY rates plus their second derivatives.

### 4. Compute Growth Rates and Inflections
For each series with 5+ quarters of data:

**YoY Growth:** growth_t = (value_t - value_t-4) / |value_t-4|

**YoY Acceleration (second derivative):** accel_t = growth_t - growth_t-1. Positive = accelerating, negative = decelerating.

**QoQ Sequential Growth:** seq_growth_t = (value_t - value_t-1) / |value_t-1|

**QoQ Acceleration:** seq_accel_t = seq_growth_t - seq_growth_t-1

Skip series with values < 1% of revenue or sparse data. For margin/ratio series, use basis point changes.

### 5. Rank Inflections
**Top 10 Accelerating** — largest positive acceleration in most recent quarter.
**Top 10 Decelerating** — largest negative acceleration (momentum fading).

For each: series name, most recent value (cited), current YoY growth, prior-quarter YoY growth, acceleration delta, whether new trend (1Q) or sustained (2-3Q).

### 6. Contextualize Key Inflections
For top 5 most significant inflections:
- Search filings via `search_documents` for context on drivers
- Use keywords related to the specific metric
- Extract management commentary
- Note alignment/contradiction with guidance
- **Expert calls (optional):** Call `get_expert_call_transcripts(company_id)` once (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, check whether insiders explain the inflection or see it continuing or reversing. Label each view as expert opinion and cite: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`

### 7. Synthesize
- Broadly accelerating or decelerating?
- Divergent trends (e.g., revenue accelerating but margins decelerating)?
- Which inflections matter most for the investment case?
- Are operating KPIs leading or lagging financial inflections?

**Sustainability assessment:** For positive inflections — durable or one-time comp effect? Organic or pull-forward/easy comps? For negative — structural or temporary? Investing through it (good) or cutting to protect margins (potentially bad)?

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary (2-3 sentences: accelerating/decelerating/mixed, key inflections)
- Top Accelerating Metrics table (Rank, Metric, Latest Value, YoY Growth, Prior YoY, Acceleration, Trend)
- Top Decelerating Metrics table (same columns)
- Key Inflection Deep Dives (top 5 with filing context)
- Divergences & Signals analysis
- Inflection Heatmap table (metric x last 4 quarters YoY with direction labels)

Highlight 2-3 most notable inflections and what they signal.
"""


@daloopa_mcp.prompt
def capital_allocation(ticker: str) -> str:
    """Capital Allocation"""
    return f"""\
Perform a deep dive into capital allocation for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Market Data
Use `get_stock_prices` (see Section 1.7) with `company_id` and `dates` for the 3 most recent calendar days to get current stock price. Combine with Daloopa fundamentals (shares outstanding, total debt, cash) to compute market cap and enterprise value. Needed for yields and per-share metrics. For beta, use infra scripts or web search. If unavailable, note that market-derived metrics cannot be computed.

### 3. Capital Allocation Data
Calculate 8 quarters backward from `latest_calendar_quarter`. Pull:

**Shares & Buybacks:** Diluted shares outstanding, share repurchase amounts ($), shares retired (units if available).

**Dividends:** Dividends per share, total dividend payments, special dividends.

**Cash Flow:** Operating Cash Flow, CapEx, Free Cash Flow (OCF - CapEx — "(calc.)"), D&A.

**Balance Sheet:** Cash and equivalents, short-term investments, total debt, net debt (Total Debt - Cash - Investments — "(calc.)").

**M&A:** Search for "acquisition", "purchase of business", "investment" series.

### 4. Compute Capital Allocation Metrics
For each quarter:

**Shareholder Returns:** Total buyback, total dividend, total return = buybacks + dividends, shareholder yield = (buybacks + dividends) / market cap (annualized), buyback yield, dividend yield.

**FCF Deployment:** FCF payout ratio = total return / FCF, CapEx % of revenue, CapEx % of OCF, FCF margin.

**Leverage:** Net debt / EBITDA, net debt / equity, interest coverage (if available), cash % of market cap.

**Share Count Dynamics:** QoQ and YoY share count change, implied buyback rate, years to retire X% at current pace.

### 5. Qualitative Research
Search filings via `search_documents`:
- "repurchase program" / "share repurchase" — buyback program
- "dividend" / "capital return" — dividend policy
- "acquisition" / "strategic" — M&A strategy
- "capital allocation" / "priorities" — framework
- "debt" / "refinance" — debt management

Extract: authorized programs (remaining $), dividend policy, M&A philosophy, stated priorities, strategy changes, direct quotes with citations.

### 6. Historical Analysis & Value Judgment
Analyze 8-quarter trend:
- Buyback activity accelerating or decelerating?
- Buying back more at lower prices (disciplined) or higher (less disciplined)?
- Dividend growth rate
- Shift between CapEx, buybacks, dividends, debt repayment over time
- FCF conversion trend

**Honestly assess value creation vs destruction:**
- Buybacks at all-time highs with deteriorating fundamentals = value destruction
- Under-investing in CapEx/R&D to fund buybacks = long-term competitiveness risk
- FCF payout > 100% = unsustainable (funding with debt/cash drawdown)
- Compare implied buyback return (1/P×E) to organic reinvestment returns

### 6.5. Reinvestment Assessment
Pull 8 quarters: R&D expense (R&D % revenue), CapEx (CapEx % revenue), key growth KPIs per sector taxonomy.

{_KPI_TAXONOMY}

**Assess adequacy:** Is R&D/revenue declining while buybacks increase? Is CapEx/revenue declining in a capital-intensive business? Are growth KPIs deteriorating while capital returns are at record levels?

**Value creation vs extraction verdict:** Is capital allocation creating long-term value or extracting it?

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary (2-3 sentences: how company deploys capital, key takeaways)
- Current Snapshot table (market cap, trailing 4Q FCF, FCF yield, shareholder yield, net debt/EBITDA, remaining authorization)
- Cash Flow & FCF table (8 quarters: OCF, CapEx, FCF, FCF margin)
- Share Repurchases & Dividends table (8 quarters)
- Shareholder Yield Analysis table (8 quarters)
- Leverage & Balance Sheet table (8 quarters)
- Capital Allocation Framework (from filings with citations)
- Reinvestment Assessment table + analysis
- Buyback Discipline Analysis
- M&A Activity
- Key Observations (3-5 bullets)

Highlight the capital allocation story.
"""


@daloopa_mcp.prompt
def dcf(ticker: str) -> str:
    """DCF"""
    return f"""\
Build a discounted cash flow (DCF) valuation for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Market Data
Use `get_stock_prices` (see Section 1.7) with `company_id` and `dates` for the 3 most recent calendar days to get current price. Combine with Daloopa fundamentals (shares outstanding, total debt, cash) to compute market cap and enterprise value. For beta and 10Y Treasury yield (risk-free rate), use infra scripts or web search. If unavailable, use defaults (beta=1.0, Rf=4.5%).

### 3. Historical Financials
Calculate 8 quarters backward from `latest_calendar_quarter`. Pull: Revenue, Operating Income, Net Income, Diluted EPS, Operating Cash Flow, CapEx, FCF (OCF - CapEx — "(calc.)"), D&A, Tax expense and pre-tax income (for effective tax rate), Interest expense, Total debt, Cash and equivalents, Shares outstanding. Also pull segment revenue and guidance series.

### 4. Calculate WACC

**Cost of Equity (CAPM):** Rf + Beta x ERP (ERP = 5.5% standard assumption).

**Cost of Debt:** Interest Expense / Average Total Debt. After-tax = Cost of debt x (1 - effective tax rate). Default 5.0% pre-tax if unavailable.

**Capital Structure:** Market cap for equity weight, total debt for debt weight.

**WACC** = (E/V) x Re + (D/V) x Rd x (1-t). Show all inputs clearly.

### 5a. KPI-Driven Revenue Build (Preferred)
Attempt bottoms-up revenue build using operational KPIs — this is significantly more defensible than top-down.

{_KPI_TAXONOMY}

Pull segment revenue + segment KPIs. For each segment with KPI data, project revenue using unit economics:
- Hardware: projected units x projected ASP
- Subscription: projected subscribers x projected ARPU (net of churn)
- Marketplace: projected GMV x projected take rate
- Services/recurring: growth rate from retention + customer adds

Sum segments for total revenue, 5 years. Show the build so reader can challenge individual assumptions.

### 5b. Top-Down FCF Projections (Fallback)
If KPIs sparse: Revenue = management guidance near-term, then decay to 3% long-term. FCF Margin = trailing average, adjusted for trends. FCF = Revenue x FCF Margin. Note this is less reliable.

### 6. Terminal Value
Perpetuity growth: Terminal FCF = Year 5 FCF x (1 + g). Terminal Value = Terminal FCF / (WACC - g). Terminal growth = 2.5-3.0% (must not exceed long-term GDP). Discount to present.

### 7. Implied Valuation
- PV of projected FCFs + PV of terminal value = Enterprise Value
- Equity Value = EV - Net Debt
- Implied Share Price = Equity Value / Shares Outstanding
- Compare to current price: upside/downside %
- Implied EV/EBITDA, implied P/E
- Terminal value as % of total (flag if > 80%)

### 8. Sensitivity Analysis
**WACC x Terminal Growth matrix:** WACC = base +/- 2% in 0.5% steps (7 rows). Terminal growth = 1.5% to 4.0% in 0.5% steps (6 columns). Each cell = implied share price. Highlight base case and current market price.

Also: Revenue Growth x FCF Margin sensitivity if data supports it.

### 9. Consensus Sanity Check
If consensus available: compare projected revenue/EPS path to consensus for 1-2 years. Note divergences. If implied price far from consensus target, explain why. If unavailable, skip.

### 10. Sanity Checks & Self-Challenge
- Implied price >2x or <0.5x current → examine assumptions
- Terminal value >85% of total → highly sensitive to terminal assumptions
- WACC < Rf or > 15% → check capital structure inputs
- Compare implied multiples to historical trading range

**Challenge your own assumptions:** Build from fundamentals first, THEN compare to market price. Stress-test: what if growth mean-reverts? What if the cycle peaks? State what must go right for bull and wrong for bear. If DCF only "works" with aggressive terminal growth or low WACC, say so.

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary table (current price, implied price, upside/downside, WACC, terminal growth, TV % of total)
- WACC Calculation table (all components with sources)
- Historical FCF table (8 quarters with citations)
- FCF Projections table (5 years with assumptions)
- Valuation Bridge table (PV FCFs + PV TV → EV → Equity → Price)
- Sensitivity table (WACC x terminal growth matrix, base case bolded)
- Key Assumptions & Risks
- Sanity Checks

Summarize: implied vs current price, key drivers, biggest sensitivity.
"""


@daloopa_mcp.prompt
def comps(ticker: str) -> str:
    """Comps"""
    return f"""\
Build a trading comparables analysis for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Identify Peer Group
Identify 5-10 comparable companies based on: direct competitors, business model peers, size peers, growth profile peers. Prioritize relevance over size. List tickers with 1-sentence justification each.

### 3. Target Company Fundamentals
Calculate 4 quarters backward from `latest_calendar_quarter`. Pull from Daloopa: Revenue (trailing 4Q total), EBITDA (trailing 4Q; compute from Op Income + D&A if needed — "(calc.)"), Net Income (trailing 4Q), Diluted EPS (trailing 4Q sum), Free Cash Flow (trailing 4Q; OCF - CapEx — "(calc.)"), Revenue YoY growth (most recent Q), Operating Margin, Net Margin.

### 4. Stock Prices & Valuation Multiples
Use `get_stock_prices` (see Section 1.7) to pull current prices for the target AND all peers in a single batch call — pass all `company_ids` together with `dates` = 3 most recent calendar days.

Compute valuation multiples by combining stock prices with the fundamentals pulled in Sections 3 and 5:
- **Market Cap** = Close price × Diluted shares outstanding
- **Enterprise Value** = Market Cap + Total Debt - Cash (from Daloopa balance sheet if available)
- **P/E (trailing)** = Market Cap / Net Income (trailing 4Q)
- **EV/EBITDA** = EV / EBITDA (trailing 4Q)
- **P/S** = Market Cap / Revenue (trailing 4Q)
- **P/B** = Market Cap / Total Equity
- **FCF Yield** = FCF (trailing 4Q) / Market Cap
- **Dividend Yield** = Dividends Paid (trailing 4Q) / Market Cap

For beta, PEG ratio, and forward multiples, use infra scripts, consensus data, or web search (see Section 2).

If a peer isn't in Daloopa (no `company_id`), fall back to Section 2 resolution order for market data. If a peer ticker fails (delisted, no data), drop it and note why.

### 5. Peer Fundamentals from Daloopa
For each peer available in Daloopa:
- Look up the company
- Calculate 4 quarters backward from `latest_calendar_quarter`. Pull revenue, operating income, net income for those periods.
- Compute revenue growth YoY, operating margin, net margin

For peers not in Daloopa, use market data multiples only and note limitation.

### 5.5. Peer Operational KPIs
{_KPI_TAXONOMY}

For target + all Daloopa-available peers, discover and pull company-specific KPIs (trailing 4Q). Build sparse matrix. Note which are comparable across the group vs company-specific. Add to comps table where comparable.

### 6. Build Comps Table
Main table columns: Company, Ticker, Mkt Cap, EV, P/E, Fwd P/E, EV/EBITDA, P/S, Rev Growth, Op Margin, Net Margin, FCF Yield.

Sort by market cap descending. Include: **Peer median** row, **Peer mean** row, **Target** row (highlighted), target's percentile rank per metric.

### 7. Implied Valuation
Apply peer median and mean multiples to target fundamentals:

| Methodology | Multiple | Target Metric | Implied EV/Equity | Implied Share Price |

For EV-based: Implied EV - Net Debt = Equity Value. For equity-based: direct. Compute range (min to max) and central tendency.

### 8. Consensus Forward Estimates
If available: NTM revenue/EPS for target and peers, forward P/E and EV/EBITDA, note where target's forward multiples sit vs group, flag estimate revision trends. If unavailable, use trailing only.

### 9. Premium/Discount Analysis
For each multiple: target vs peer median as % premium/discount. Assess whether justified:
- Growth differential (higher growth = premium)
- Margin differential (higher margins = premium)
- Market position
- Risk profile

**Be honest:** A company can deserve a premium and still be overvalued if premium stretched too far. If growth decelerating toward peer levels, flag derating risk. Don't default to "premium justified because market leader." Reference KPI outperformance as justification (or lack thereof).

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary (2-3 sentences: relative valuation, cheap or expensive and why)
- Peer Group Selection table with rationale
- Comparables Table (full, with target highlighted, median/mean rows)
- Target vs Peer Premium/Discount table
- Implied Valuation table (by methodology + range)
- Premium/Discount Justification analysis
- Peer Operational KPIs table (sparse, footnoted)
- Key Observations (3-5 bullets)

Highlight: relative position, implied valuation range, most relevant multiple.
"""


@daloopa_mcp.prompt
def supply_chain(ticker: str) -> str:
    """Supply Chain"""
    return f"""\
Generate an interactive supply chain dashboard for {ticker}, mapping upstream (supplier) and downstream (customer) relationships and quantifying financial interdependencies in both directions.

The output enables an analyst to understand: Who are the critical suppliers and customers? Where is concentration risk on both sides? Which suppliers depend heavily on this company for revenue? Which customers depend on this company's products as critical inputs? How does a shock propagate both upstream (demand shock to suppliers) and downstream (supply disruption to customers)?

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}
{_SOURCE_QUALITY}

## Research Workflow

This is a multi-phase research process. Each phase builds on the previous one. Maximize parallelism across independent API calls.

### Phase 1: Target Company Identification

1. Use `discover_companies` with "{ticker}" to get `company_id`, `latest_calendar_quarter`, and `latest_fiscal_quarter`. Note the firm name for report attribution (default: "Daloopa").
2. Pull key financials for the target company:
   - Use `discover_company_series` with keywords: ["revenue", "cost of goods", "gross profit", "operating income", "net income", "total cost"]
   - Calculate 4 quarters backward from `latest_calendar_quarter`. Use `get_company_fundamentals` for those periods to get TTM figures.
3. Note the target company's total COGS / cost of revenue (TTM) — this is the denominator for supplier % calculations.

### Phase 2: Supplier Identification

Run these concurrently to build a comprehensive supplier list:

**2a. Daloopa Document Search:**
- Search keywords: ["supplier", "vendor", "purchase", "procurement"] across last 2-4 quarters
- Search keywords: ["supply agreement", "supply chain", "manufacturing"] across last 2-4 quarters
- Search keywords: ["sole source", "single source", "key supplier"] across last 2-4 quarters
- Search keywords: ["concentration", "significant supplier"] across last 2-4 quarters
- Search the company's 10-K specifically for supplier disclosures

**2a-bis. Expert Calls (optional):**
Call `get_expert_call_transcripts(company_id)` for the target once (see Expert Call Transcripts); reuse the result in Phase 4. If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, triage by `summary` for calls with suppliers, former procurement/operations staff or channel partners, and extract named suppliers, single-source dependencies, pricing/allocation pressure and lead-time signals. Expert-named relationships are leads, not confirmed facts — verify them through filings or Tier-1 sources before treating them as established, and cite each expert insight: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

**2b. Web Research:**
- "[ticker] [company name] key suppliers list" — supplier identification
- "[ticker] supply chain analysis suppliers" — analyst/industry reports
- "[ticker] 10-K supplier disclosure" — SEC filing analysis
- "[company name] supply chain map" — industry supply chain maps
- "[company name] supplier concentration risk" — risk analysis
- "[company name] who manufactures for [company]" — manufacturing partners
- "[company name] component suppliers" — component-level supply chain

**2c. Industry-Specific Supplier Research:**
For each industry, search for the known critical supply chain relationships:
- **Tech/Hardware**: semiconductor foundries (TSMC, Samsung), display (Samsung, LG, BOE), memory (Samsung, SK Hynix, Micron), sensors/cameras (Sony), glass (Corning), connectors (Amphenol), batteries (CATL, LG Energy), PCB/assembly (Foxconn/Hon Hai, Pegatron, Luxshare)
- **Automotive**: battery (CATL, Panasonic, LG Energy), semiconductors (Infineon, NXP, ON Semi, TI), steel (Nippon, POSCO), tires (Michelin, Bridgestone), glass (AGC, Saint-Gobain)
- **Pharma**: CDMOs (Lonza, Samsung Biologics, Catalent), API suppliers, packaging, distribution
- **Retail**: brand suppliers, logistics (FedEx, UPS), packaging
- **Energy**: equipment (Baker Hughes, Schlumberger), pipe (Tenaris), chemicals

### Phase 3: Supplier Financial Analysis

For each identified supplier (aim for 8-15 key suppliers):

1. **Discover the supplier** using `discover_companies` with their ticker
2. **Pull key financials** from Daloopa:
   - `discover_company_series` with keywords: ["revenue", "net income", "gross margin", "operating margin"]
   - `get_company_fundamentals` for last 4 quarters
3. **Determine revenue concentration**:
   - Search Daloopa documents for the supplier: keywords ["[target company name]", "customer", "concentration"]
   - Web search: "[supplier name] [target company] revenue percentage customer"
   - Web search: "[supplier name] 10-K customer concentration"
   - Concentration figures are factual claims — accept them only from primary sources or Tier-1 financial press (see Source Quality rules below); if a figure only appears on aggregator/blog sites, corroborate it or flag it as unverified
   - Many suppliers disclose their top customers in 10-K filings — look for "customers that accounted for 10% or more of revenue"
4. **Determine COGS attribution** (what % of target's costs is this supplier):
   - This is often estimated. Use logic like:
     - If Apple's COGS is ~$200B TTM and TSMC's revenue from Apple is ~$70B, then TSMC = ~35% of COGS
     - Cite the source of each estimate (analyst report, 10-K disclosure, industry research)
   - Flag when this is an estimate vs. a disclosed figure
5. **Business & product description**: What does this supplier provide? Be specific (e.g., "5nm/3nm chip fabrication for A-series and M-series SoCs" not just "semiconductors")

### Phase 3b: Inventory & 10-Quarter Financial Data

For the target company AND each identified supplier (8-15 companies), pull **10 quarters** of data:

1. **Discover inventory series** using `discover_company_series` with keywords: ["raw material", "work in process", "finished good", "inventory", "inventories"]
   - Look for separate RM, WIP, FG series, plus a total inventory series
   - Some companies report "carrying amount" breakdowns — use those for RM/WIP/FG splits
2. **Discover financial series** using `discover_company_series` with keywords: ["revenue", "gross profit", "net income", "gross margin"]
3. **Pull 10 quarters** using `get_company_fundamentals`. Calculate 10 quarters backward from `latest_calendar_quarter`.
   - Example: if `latest_calendar_quarter` = "2025Q4", pull ["2023Q3", "2023Q4", "2024Q1", "2024Q2", "2024Q3", "2024Q4", "2025Q1", "2025Q2", "2025Q3", "2025Q4"]
4. **Compute inventory composition**: For each quarter, calculate RM%, WIP%, FG% of total inventory
   - High WIP% can signal production bottlenecks
   - Rising FG% can signal demand weakness
   - Rising RM% can signal supply hoarding or procurement buildup
5. **Handle missing data gracefully**: Some suppliers may not report full inventory breakdowns — show what's available and note gaps
6. **Multi-currency handling**: Note the reporting currency for each company (USD, NTD, KRW, EUR, etc.) and display with appropriate units (e.g., "NTD B" for TSMC, "KRW T" for Samsung)

Run inventory and financial series pulls in parallel across all companies.

### Phase 4: Customer / Downstream Identification

The downstream side requires the same research rigor as the upstream side. Run these concurrently to build a comprehensive customer list:

**4a. Daloopa Document Search (target company filings):**
- Search keywords: ["customer", "contract", "agreement", "channel"] across last 2-4 quarters
- Search keywords: ["customer concentration", "significant customer", "major customer"] across last 2-4 quarters — many companies disclose customers >10% of revenue
- Search keywords: ["distribution", "retail partner", "reseller", "licensee"] across last 2-4 quarters
- Search keywords: ["accounts receivable", "contract asset", "deferred revenue"] — concentration in A/R often reveals customer dependency even when not explicitly named
- Search the company's 10-K specifically for customer disclosures and segment end-market breakdowns

**4a-bis. Expert Calls (optional):** Reuse the expert call results from Phase 2 (if any) — look for calls with customers, distributors or former sales staff for named customers, switching costs, share of wallet and demand signals. Same rules: leads to verify, each insight cited.

**4b. Web Research:**
- "[ticker] [company name] major customers list" — direct customer identification
- "[ticker] customer concentration revenue breakdown" — analyst/industry reports
- "[ticker] 10-K customer disclosure" — SEC filing analysis
- "[company name] who buys from [company name]" — downstream identification
- "[company name] channel partners distributors" — channel analysis
- "[company name] end market exposure" — end-market breakdown

**4c. Industry-Specific Customer Research:**
For each industry, search for the known critical downstream relationships:
- **Semiconductors**: Which OEMs depend on these chips? (e.g., NVDA → hyperscalers MSFT/AMZN/GOOG, QCOM → smartphone OEMs AAPL/Samsung, AVGO → networking OEMs Cisco/Arista)
- **Components/Materials**: Which assemblers or product companies use these inputs? (e.g., Corning → AAPL/Samsung for glass, TSMC → fabless semis NVDA/AMD/AAPL)
- **Software/Platform**: Who builds on this platform? (e.g., MSFT Azure → ISVs, AAPL App Store → developers, Salesforce → SI partners)
- **Consumer products**: Channel partners (carriers, retailers, e-commerce) and enterprise customers
- **Industrial/B2B**: End-market verticals (auto, aerospace, medical, telecom)
- **Pharma/Biotech**: Distributors (McKesson, AmerisourceBergen), PBMs, hospital systems

**4d. Customer Financial Analysis:**

For each identified customer (aim for 6-10 key customers):

1. **Discover the customer** using `discover_companies` with their ticker
2. **Pull key financials** from Daloopa:
   - `discover_company_series` with keywords: ["revenue", "net income", "gross margin", "cost of goods", "operating income"]
   - `get_company_fundamentals` for last 4 quarters
3. **Determine revenue attribution** (what % of target's revenue comes from this customer):
   - Search Daloopa documents for the target company: keywords ["[customer name]", "customer", "concentration", "accounts receivable"]
   - Web search: "[target company] [customer name] revenue percentage"
   - Web search: "[target company] 10-K customer concentration"
   - Same source-quality rule as the supplier analysis: attribution figures only from primary sources or Tier-1 financial press
   - Many companies disclose customers that account for >10% of revenue in their 10-K
4. **Determine input criticality** (what % of customer's COGS comes from target):
   - This is the inverse of the supplier analysis: if the target sells $X to a customer with $Y in COGS, then input share = X/Y
   - Search for: "[customer name] [target company] supplier dependence" or "[customer name] key inputs components"
   - Flag whether the target's product is a critical, hard-to-substitute input vs. a commodity with alternatives
5. **Assess switching costs**: Can the customer easily replace the target company's product?
   - **High switching cost**: Custom/proprietary integration, long qualification cycles, regulatory requirements (e.g., TSMC's process node — customers can't easily switch foundries mid-design)
   - **Medium switching cost**: Some integration required but alternatives exist with 6-12 month transition
   - **Low switching cost**: Commodity input, multiple qualified alternatives, short switching timeline
6. **Business & product description**: What does the target supply to this customer? Be specific (e.g., "A17 Pro and M4 SoCs fabricated on TSMC's 3nm process" not just "chips")

### Phase 4e: Customer Inventory & 10-Quarter Financial Data

Mirror Phase 3b for the customer side. For each identified customer (6-10 companies), pull **10 quarters** of data:

1. **Discover inventory series** using `discover_company_series` with keywords: ["raw material", "work in process", "finished good", "inventory", "inventories"]
   - Look for separate RM, WIP, FG series, plus a total inventory series
2. **Discover financial series** using `discover_company_series` with keywords: ["revenue", "gross profit", "net income", "gross margin"]
3. **Pull 10 quarters** using `get_company_fundamentals` with the same 10 calendar quarters as the target company and suppliers (calculated from `latest_calendar_quarter`)
4. **Compute inventory composition**: RM%, WIP%, FG% of total inventory
   - For customers, inventory signals have different meaning:
   - Rising RM% at a customer → they're stocking up on target company's inputs (bullish for target's near-term revenue, but may mean future destocking)
   - Falling RM% → customer is drawing down inventory, may signal reduced orders ahead
   - Rising FG% at a customer → demand for the customer's end product is softening, which will flow back upstream to the target
5. **Handle missing data gracefully**: Some customers may not report inventory breakdowns — show what's available
6. **Multi-currency handling**: Same as suppliers — note reporting currency

Run customer inventory and financial series pulls in parallel, and in parallel with supplier pulls where possible.

### Phase 5: Tier 2 Supplier Research

For the top 3-5 most important Tier 1 suppliers, repeat a lighter version of Phase 2-3:

1. Identify their key suppliers (Tier 2 to the original target)
2. Pull basic financials
3. Determine what they supply and rough revenue/cost relationships
4. This enables the "drill deeper" functionality in the dashboard

### Phase 6: Data Assembly & Synthesis

Before writing HTML, organize all data into this structure:

```
TARGET COMPANY:
  - Name, ticker, description
  - TTM Revenue, COGS, Gross Profit, Net Income, Gross Margin, Op Margin
  - Market cap, stock price (from `get_stock_prices`)

TIER 1 SUPPLIERS (sorted by estimated % of target COGS, descending):
  For each:
  - Name, ticker, description
  - What they supply (specific products/components)
  - Estimated % of target company COGS (with source/logic)
  - % of supplier revenue from target company (with source)
  - TTM Revenue, Net Income, Gross Margin
  - Market cap
  - Relationship summary (sole source? multi-source? critical?)
  - Their key suppliers (Tier 2) if researched
  - 10-quarter financials: Revenue, Gross Profit, Net Income, GM% (with Daloopa citation IDs)
  - 10-quarter inventory: RM, WIP, FG, Total, RM%, WIP%, FG% (with Daloopa citation IDs)
  - Reporting currency and unit (e.g., USD $M, NTD B, KRW T)

TIER 1 CUSTOMERS (sorted by estimated % of target revenue, descending):
  For each:
  - Name, ticker, description
  - What target company supplies to them (specific products/services)
  - Estimated % of target revenue from this customer (with source/logic)
  - Estimated % of customer COGS from target (input criticality, with source)
  - Switching cost assessment (High/Medium/Low with reasoning)
  - TTM Revenue, COGS, Net Income, Gross Margin
  - Market cap
  - Relationship summary (exclusive? multi-source? long-term contract? spot?)
  - 10-quarter financials: Revenue, Gross Profit, Net Income, GM% (with Daloopa citation IDs)
  - 10-quarter inventory: RM, WIP, FG, Total, RM%, WIP%, FG% (with Daloopa citation IDs)
  - Reporting currency and unit (e.g., USD $M, EUR M, JPY B)

TIER 2 CUSTOMERS (for top 3-5 Tier 1 customers — who do THEY sell to?):
  For each Tier 1 customer, their key customers with basic data
  This traces the value chain forward: Target → Customer → End Market

TIER 2 SUPPLIERS (for top 3-5 Tier 1 suppliers):
  For each Tier 1 supplier, their key suppliers with basic data
```

### Phase 6b: Upstream Shock Analysis (Demand Shock → Suppliers)

Prepare a narrative analysis of how a demand shock at {ticker} would ripple upstream through the supplier chain:

1. **Classify each supplier by dependency level**:
   - **High dependency**: Target company is >20% of supplier's revenue → severe impact from demand shock
   - **Moderate dependency**: Target is 10-20% of revenue → meaningful but manageable impact
   - **Low dependency**: Target is <10% of revenue → diversified, minimal direct impact

2. **Assess shock propagation for each supplier**:
   - **Revenue Impact** (High/Medium/Low): Based on % of revenue from target
   - **Margin Impact** (High/Medium/Low): Based on operating leverage, fixed costs, ability to find replacement demand
   - **Inventory Risk**: Suppliers with high FG% are more exposed to demand shocks; those with high RM% face supply-side risk
   - **Substitutability**: Can the target switch to alternatives? Can the supplier find other customers?

3. **Build an impact matrix table** with columns: Supplier, Tier, Revenue Dependency, Revenue Impact, Margin Impact, Overall Risk

4. **Write narrative sections**:
   - "Most Exposed Suppliers" — 2-3 paragraphs on suppliers facing highest risk
   - "Resilient Suppliers" — suppliers with diversified revenue bases
   - "Second-Order Effects" — how Tier 2 suppliers would be indirectly affected
   - "Key Monitoring Metrics" — what an analyst should watch (inventory days, order backlog, etc.)

### Phase 6c: Downstream Shock Analysis (Supply Disruption → Customers)

Prepare a narrative analysis of how a supply disruption at {ticker} (production halt, quality issue, capacity constraint, export ban) would ripple downstream through the customer chain:

1. **Classify each customer by input criticality**:
   - **Critical input**: Target's product is a key component with no drop-in replacement; disruption halts customer production (e.g., TSMC to Apple — no alternative foundry for A-series chips)
   - **Important input**: Target is a significant but not sole supplier; customer can partially substitute with 3-6 month lead time
   - **Supplementary input**: Target provides a non-critical input; customer has multiple qualified alternatives

2. **Assess downstream disruption for each customer**:
   - **Input Criticality** (High/Medium/Low): How essential is the target's product to the customer's operations?
   - **Switching Cost** (High/Medium/Low): How long and expensive to qualify an alternative? Are there contractual lock-ins?
   - **Revenue at Risk**: What portion of the customer's revenue depends on products that use the target's inputs?
   - **Inventory Buffer**: Does the customer hold significant RM inventory of the target's product? How many weeks/months of supply?
   - **Alternative Sources**: Who else could supply this? What's the capacity gap?

3. **Build a downstream impact matrix table** with columns: Customer, Category, Input Criticality, Switching Cost, Revenue at Risk, Inventory Buffer, Overall Disruption Risk

4. **Write narrative sections**:
   - "Most Vulnerable Customers" — customers who would face production disruption or revenue loss
   - "Customers with Alternatives" — those who can substitute away from the target
   - "Pricing Power Implications" — if the target faces a supply constraint, which customers have the leverage to secure allocation vs. which get cut first?
   - "Channel Inventory Signals" — what customer inventory levels (especially RM%) tell you about near-term order patterns for the target company
   - "Second-Order Downstream Effects" — how end consumers or Tier 2 customers would be affected

## Output Format

Present as a **complete, self-contained HTML document** with all CSS and JavaScript inlined. No external dependencies.

The HTML document must include:

- **Page header** with company name, ticker, date
- **KPI bar** — target company TTM Revenue, COGS, Gross Margin, Market Cap, # Suppliers, # Customers
- **Tier-grouped supply chain visualization** — columns: Tier 3 → Tier 2 → Tier 1 → Target → Customers, with connection lines
- **Tab bar** switching between: Overview, Suppliers, Customers, Tier 2 Deep Dive, Shock Analysis
- **Inventory Health Overview table** — for all suppliers: RM%, WIP%, FG% of total inventory as stacked colored bars, plus latest total inventory value
- **Supplier cards grouped by tier** — Tier 1 (Critical/Sole-source), Tier 2 (Major Component), Tier 3 (Specialty) with click-to-expand detail overlays containing:
  - 10-quarter financial table (Revenue, Gross Profit, Net Income, Gross Margin %)
  - 10-quarter inventory breakdown table (RM, WIP, FG, Total, RM%, WIP%, FG%)
  - Canvas chart: stacked bar inventory composition with Gross Margin % line overlay
  - Business description and relationship to target
- **Customer cards grouped by category** — Channel Partners, Enterprise/B2B, End-Market Exposure — with matching click-to-expand detail overlays
- **Upstream Shock Analysis** section with impact matrix table
- **Downstream Shock Analysis** section with impact matrix table
- **Methodology notes** and source citations
- **"Download as PDF" button** (uses `window.print()`)
- **All financial figures hyperlinked to Daloopa source citations**

**DOM Safety**: All JavaScript MUST use `createElement()` + `textContent` + `appendChild()` for DOM construction. NEVER use `innerHTML`, `outerHTML`, or any HTML-string injection methods.

### HTML/CSS Template

Use this CSS (extends the design-system palette):

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{ticker} Supply Chain Dashboard</title>
<style>
:root {{
    --navy: #1B2A4A;
    --steel-blue: #4A6FA5;
    --gold: #C5A55A;
    --green: #27AE60;
    --red: #C0392B;
    --light-gray: #F8F9FA;
    --mid-gray: #E9ECEF;
    --dark-gray: #6C757D;
    --near-black: #343A40;
    --bg: var(--light-gray);
    --surface: #ffffff;
    --border: var(--mid-gray);
    --border-light: var(--light-gray);
    --text-primary: var(--near-black);
    --text-secondary: var(--dark-gray);
    --text-tertiary: #8a8a85;
    --accent: var(--steel-blue);
    --green-bg: #f0f9f2;
    --red-bg: #fef2f2;
    --amber: #92600a;
    --amber-bg: #fefce8;
    --blue-bg: #eff6ff;
    --node-supplier: var(--mid-gray);
    --node-customer: #dde8f0;
    --node-target: var(--navy);
    --sans: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
    --mono: "SF Mono", "Fira Code", "Fira Mono", "Roboto Mono", monospace;
}}
@media print {{
    .no-print {{ display: none !important; }}
    .interactive {{ pointer-events: none; }}
    @page {{ margin: 0.5in; size: landscape; }}
}}
* {{ box-sizing: border-box; }}
body {{
    font-family: var(--sans);
    font-size: 12px;
    line-height: 1.6;
    color: var(--text-primary);
    max-width: 100%;
    margin: 0;
    padding: 0;
    background: var(--bg);
}}
.page-header {{
    background: var(--surface);
    border-bottom: 3px solid var(--navy);
    padding: 24px 40px 16px;
}}
.page-header h1 {{
    font-size: 28px; font-weight: 700; color: var(--navy);
    letter-spacing: -0.5px; line-height: 1.2; margin: 0;
}}
.page-header .subtitle {{ font-size: 14px; color: var(--text-secondary); margin-top: 4px; }}
.page-header .dateline {{ font-size: 12px; color: var(--text-tertiary); margin-top: 8px; font-family: var(--mono); }}
.container {{ max-width: 1400px; margin: 0 auto; padding: 24px 40px; }}
h2 {{ font-size: 20px; font-weight: 700; margin: 32px 0 16px; padding-bottom: 6px; border-bottom: 1px solid var(--mid-gray); color: var(--navy); }}
h3 {{ font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.8px; color: var(--steel-blue); margin: 20px 0 10px; }}
a {{ color: var(--accent); text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
.kpi-bar {{ display: flex; gap: 0; border: 1px solid var(--border); border-radius: 6px; overflow: hidden; background: var(--surface); margin: 16px 0; }}
.kpi-item {{ flex: 1; padding: 12px 16px; border-right: 1px solid var(--border-light); text-align: center; }}
.kpi-item:last-child {{ border-right: none; }}
.kpi-label {{ font-size: 10px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-tertiary); font-weight: 600; }}
.kpi-value {{ font-size: 18px; font-weight: 700; margin-top: 2px; font-variant-numeric: tabular-nums; }}
.kpi-sub {{ font-size: 11px; color: var(--text-tertiary); margin-top: 1px; }}
/* Supply Chain Visualization */
.chain-view {{ display: flex; gap: 24px; align-items: flex-start; margin: 20px 0; overflow-x: auto; padding-bottom: 16px; }}
.chain-column {{ min-width: 280px; flex-shrink: 0; }}
.chain-column-header {{ font-family: var(--sans); font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; color: var(--text-tertiary); margin-bottom: 12px; padding-bottom: 6px; border-bottom: 1px solid var(--border); text-align: center; }}
.chain-arrow {{ display: flex; align-items: center; justify-content: center; color: var(--text-tertiary); font-size: 24px; min-width: 40px; padding-top: 40px; flex-shrink: 0; }}
/* Company Cards */
.company-card {{
    background: var(--surface); border: 1px solid var(--border); border-radius: 6px;
    padding: 14px 16px; margin-bottom: 10px; cursor: pointer;
    transition: border-color 0.15s, box-shadow 0.15s;
}}
.company-card:hover {{ border-color: var(--text-secondary); box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
.company-card.target-card {{ background: var(--navy); color: white; border-color: var(--navy); }}
.company-card.target-card .card-ticker {{ color: rgba(255,255,255,0.7); }}
.company-card.target-card .card-metric-label {{ color: rgba(255,255,255,0.5); }}
.company-card.target-card .card-metric-value {{ color: white; }}
.company-card.target-card .card-desc {{ color: rgba(255,255,255,0.7); }}
.company-card.expanded {{ border-color: var(--steel-blue); box-shadow: 0 2px 12px rgba(74,111,165,0.15); }}
.company-card.supplier-card {{ border-left: 3px solid var(--node-supplier); }}
.company-card.customer-card {{ border-left: 3px solid var(--node-customer); }}
.card-header {{ display: flex; justify-content: space-between; align-items: flex-start; }}
.card-name {{ font-size: 16px; font-weight: 700; line-height: 1.2; }}
.card-ticker {{ font-family: var(--mono); font-size: 11px; color: var(--text-tertiary); margin-top: 2px; }}
.card-badge {{ font-size: 10px; font-weight: 700; padding: 2px 8px; border-radius: 3px; white-space: nowrap; }}
.badge-pct-high {{ background: var(--red-bg); color: var(--red); }}
.badge-pct-med {{ background: var(--amber-bg); color: var(--amber); }}
.badge-pct-low {{ background: var(--green-bg); color: var(--green); }}
.card-supplies {{ font-size: 12px; color: var(--text-secondary); margin-top: 6px; line-height: 1.4; }}
.card-metrics {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border-light); }}
.card-metric-label {{ font-size: 9px; text-transform: uppercase; letter-spacing: 0.3px; color: var(--text-tertiary); }}
.card-metric-value {{ font-size: 13px; font-weight: 700; font-variant-numeric: tabular-nums; }}
.card-desc {{ font-size: 12px; color: var(--text-secondary); margin-top: 8px; line-height: 1.45; }}
/* Expanded Detail Panel */
.detail-panel {{ display: none; margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-light); }}
.company-card.expanded .detail-panel {{ display: block; }}
.detail-section {{ margin-bottom: 14px; }}
.detail-section h4 {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-tertiary); margin-bottom: 6px; }}
/* Relationship Bars */
.relationship-bar {{ height: 8px; background: var(--border-light); border-radius: 4px; overflow: hidden; margin: 4px 0; }}
.relationship-fill {{ height: 100%; border-radius: 4px; transition: width 0.3s; }}
.fill-red {{ background: var(--red); }}
.fill-amber {{ background: var(--amber); }}
.fill-green {{ background: var(--green); }}
.fill-blue {{ background: var(--accent); }}
/* Drill-down button */
.drill-btn {{ display: inline-block; font-size: 11px; font-weight: 600; color: var(--accent); cursor: pointer; padding: 4px 0; border: none; background: none; font-family: var(--sans); }}
.drill-btn:hover {{ text-decoration: underline; }}
/* Risk indicators */
.risk-tag {{ display: inline-block; font-size: 10px; font-weight: 700; padding: 1px 6px; border-radius: 3px; }}
.risk-high {{ background: var(--red-bg); color: var(--red); }}
.risk-med {{ background: var(--amber-bg); color: var(--amber); }}
.risk-low {{ background: var(--green-bg); color: var(--green); }}
/* Tabs */
.tab-bar {{ display: flex; gap: 0; border-bottom: 2px solid var(--border); margin-bottom: 20px; }}
.tab {{ padding: 10px 20px; font-size: 13px; font-weight: 600; color: var(--text-tertiary); cursor: pointer; border-bottom: 2px solid transparent; margin-bottom: -2px; transition: color 0.15s, border-color 0.15s; font-family: var(--sans); background: none; border-top: none; border-left: none; border-right: none; }}
.tab:hover {{ color: var(--text-primary); }}
.tab.active {{ color: var(--text-primary); border-bottom-color: var(--text-primary); }}
.tab-content {{ display: none; }}
.tab-content.active {{ display: block; }}
/* Concentration Table */
.conc-table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin: 12px 0; }}
.conc-table th {{ font-size: 10px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-tertiary); font-weight: 600; text-align: left; padding: 6px 10px; border-bottom: 2px solid var(--border); background: var(--bg); }}
.conc-table th:not(:first-child) {{ text-align: right; }}
.conc-table td {{ padding: 8px 10px; border-bottom: 1px solid var(--border-light); font-variant-numeric: tabular-nums; }}
.conc-table td:not(:first-child) {{ text-align: right; }}
.conc-table tr:hover {{ background: var(--blue-bg); }}
.conc-table .row-total {{ font-weight: 700; border-top: 2px solid var(--border); background: var(--bg); }}
/* Methodology / Source Notes */
.methodology-box {{ background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 16px 20px; margin: 16px 0; font-size: 12px; color: var(--text-secondary); line-height: 1.5; }}
.methodology-box h4 {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-tertiary); margin-bottom: 8px; }}
/* Links & References */
.source-tag {{ font-size: 9px; color: var(--text-tertiary); font-style: italic; }}
/* Footer */
.page-footer {{ margin-top: 40px; padding: 16px 0; border-top: 3px solid var(--navy); font-size: 11px; color: var(--text-tertiary); text-align: center; }}
/* Print / Download button */
.dl-btn {{ display: inline-block; padding: 10px 24px; background: var(--navy); color: white; border: none; border-radius: 5px; font-size: 13px; font-weight: 600; cursor: pointer; font-family: var(--sans); }}
.dl-btn:hover {{ background: var(--steel-blue); }}
/* Two-column layout */
.two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }}
@media (max-width: 800px) {{
    .two-col {{ grid-template-columns: 1fr; }}
    .chain-view {{ flex-direction: column; }}
    .chain-arrow {{ transform: rotate(90deg); padding-top: 0; }}
}}
</style>
</head>
```

### JavaScript Pattern

Include tab switching, card expand/collapse, and drill-down navigation:

```javascript
function switchTab(tabId) {{
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
  document.querySelector(`[data-tab="${{tabId}}"]`).classList.add('active');
  document.getElementById(tabId).classList.add('active');
}}
function toggleCard(cardId) {{
  document.getElementById(cardId).classList.toggle('expanded');
}}
function drillDown(companyTicker) {{
  switchTab('tier2');
  const section = document.getElementById('tier2-' + companyTicker);
  if (section) {{
    section.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
    section.style.outline = '2px solid var(--accent)';
    setTimeout(() => {{ section.style.outline = 'none'; }}, 2000);
  }}
}}
```

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def earnings_flash(ticker: str) -> str:
    """Earnings Flash"""
    return f"""\
Generate a rapid earnings flash for {ticker}. This is a lightweight, speed-focused first read — just enough context to frame BEAT/MISS verdicts and highlight what's new and surprising.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_GUIDANCE_RULES}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Prior Quarter Context (4 Quarters)
Calculate 4 quarters backward from `latest_calendar_quarter`. Search for and pull these core metrics:

**Income Statement:** Revenue / Net Sales, Gross Profit, Operating Income / EBIT, Net Income, Diluted EPS.

**Cash Flow:** Operating Cash Flow, Free Cash Flow (or CapEx to compute it — label "(calc.)").

This is lighter than a full earnings analysis (4Q vs 8Q, no cost structure breakdown). The goal is just enough history to frame the latest quarter's results.

### 3. Company-Specific KPIs
Think about the 3-5 most important KPIs for THIS company based on its business model:
{_KPI_TAXONOMY}

Search for those specific KPIs and pull for the same 4-quarter period. Also search for:
- Segment/product revenue breakdown
- Geographic revenue breakdown (if material)

Keep this targeted — discover the critical operating metrics, not everything available.

### 4. Guidance Series
Search for guidance series (revenue guidance, EPS guidance, margin guidance, any KPI guidance). If available, pull guidance data for the latest 2 quarters so you can compare the most recent actual results against what management guided.

CRITICAL: Apply +1 quarter offset — guidance from Q(N) applies to Q(N+1) results.

### 5. Get the Earnings Document
Use `search_documents` to find the most recent earnings-related filing. Search strategy:
1. Search for keywords `["results", "earnings"]` in the latest 1-2 calendar quarters
2. If that returns nothing, try `["revenue"]` or `["financial"]` as broader terms

Read the document content from the search results. Focus on:
- **Earnings transcripts**: Full document (management commentary, prepared remarks, Q&A)
- **10-Q / 10-K**: Financial statements and MD&A sections
- **8-K**: Full document (short event-driven filings)

If no document is found, proceed with the MCP fundamentals data only and note "No earnings document found — analysis based on financial data only."

### 5a. Expert Call Check (optional)
Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip this step and leave expert-call content out of the report.

Otherwise, keep it fast: triage by `summary` only and read `content` just for the 1-3 most recent calls relevant to this print. Note where insiders confirm or contradict the quarter's story (demand, pricing, competition, margins). Present as a short **Expert Call Check** block (2-3 bullets) after Guidance & Outlook, each labelled as expert opinion and cited: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`. Expert concerns the print doesn't address can also feed Risk Flags.

### 5b. Stock Price Context
Get the current stock price using `get_stock_prices` (see Section 1.7) — pass `company_id` and `dates` for the 3 most recent calendar days. Also pull prices around the earnings date (1 day before to 3 days after the `latest_calendar_quarter` end + ~30-45 days) to compute the post-earnings reaction. Include the next-day move percentage in the Executive Flash section.

### 6. Executive Flash
Write 3-5 bullet-point verdicts. Each bullet MUST compare the latest quarter's results against prior periods from Step 2 and/or guidance from Step 4. Format:

**[BEAT/MISS/INLINE/MIXED] | Key number (YoY change) | One-sentence context**

Examples:
- **BEAT | Revenue $95.4bn (+6.1% YoY) | Acceleration from +4.8% last quarter driven by iPhone 16 cycle**
- **MISS | EPS $1.46 vs $1.52 prior year | Higher opex from AI investments weighed on margins**
- **GUIDANCE UP | FY2026 revenue guided $400-405bn | Management raised full-year outlook on cloud strength**

Use Daloopa citation links for all figures sourced from MCP. Use "(per filing)" for figures only found in the document.

Also include a one-line **Management Tone** assessment (confident/cautious/defensive/evasive/optimistic) if an earnings document was available. Support with specific language from the document.

### 7. Key Numbers Table
Present the latest quarter's results with comparison context:

| Metric | Latest Quarter | Prior Quarter | YoY Change | vs Guidance |

Include: revenue, EPS, margins, segment breakdowns, KPIs — all sourced from MCP with Daloopa citation links. Add a "vs Guidance" column if guidance data was available from Step 4 (show beat/miss amount).

Group by category: P&L, Segments, KPIs, Cash Flow.

For figures only available from the document (not in MCP), include them in a separate "Per Filing" sub-section below the table and note they are not cross-referenced.

### 8. Guidance & Outlook
Extract forward-looking statements from the earnings document (if available):
- Explicit numerical guidance (revenue, EPS, margin ranges)
- Changes from prior guidance (raised, lowered, narrowed, withdrawn)
- Qualitative outlook language
- Capex/investment plans

If guidance data was pulled from Daloopa in Step 4, compare new guidance against prior guidance with a table:

| Metric | New Guidance | Prior Guidance | Change |

If no document was found, summarize any guidance series data from Step 4 and note that no new guidance language is available.

### 9. Risk Flags
Call out concerning signals — this section should be sharp and skeptical:
- Guidance cuts or narrowing
- Missing disclosures or metrics that were previously reported
- Growing gap between GAAP and non-GAAP
- Cash flow divergence from earnings
- One-time items that flatter the headline numbers
- Management hedging or qualifying language (from document)

If no material risk flags, say so clearly: "No material risk flags identified."

### 10. Quick Read-Throughs
Write 2-3 bullets on what this filing implies for adjacent companies:
- **Suppliers**: Positive or negative signal for key input providers
- **Customers**: Demand signal for downstream buyers
- **Competitors**: Share shift, pricing, or market growth implications

Format: `**[COMPANY/SECTOR]**: [implication] (based on [specific data point])`

## Output

{_HTML_TEMPLATE}

Add a **FLASH** banner right after the opening `<body>` tag, before the `<h1>`:
```html
<div style="background: #C0392B; color: white; text-align: center; padding: 8px 16px; font-size: 14px; font-weight: bold; letter-spacing: 2px; margin-bottom: 16px;">
    EARNINGS FLASH — FIRST READ
</div>
```

The `<h1>` should be: `{ticker} Earnings Flash — {{PERIOD}}`

Add a disclaimer after the flash banner:
```html
<p style="font-size: 10px; color: #6C757D; font-style: italic; margin-bottom: 16px;">
    This is a rapid first-read summary. For full analysis with 8-quarter trends, cost structure,
    and competitive read-throughs, run /earnings-review {ticker}.
</p>
```

Include these sections in the HTML report:
- FLASH banner + disclaimer
- Executive Flash (3-5 BEAT/MISS/INLINE verdicts + Management Tone)
- Key Numbers Table (grouped: P&L, Segments, KPIs, Cash Flow; with vs Guidance column)
- Guidance & Outlook (new vs prior guidance table)
- Expert Call Check (only if expert calls were available)
- Risk Flags
- Quick Read-Throughs

Highlight the 2-3 most notable findings.

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def earnings_prep(ticker: str) -> str:
    """Earnings Prep"""
    return f"""\
Generate a pre-earnings preparation report for {ticker}. This is the note a L/S equity analyst reads the night before a company reports — it tells them exactly what to focus on when the print drops.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_GUIDANCE_RULES}
{_MARKET_DATA}
{_CONSENSUS}
{_SOURCE_QUALITY}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

Determine the **upcoming quarter** — the one AFTER `latest_calendar_quarter`. This is the quarter the company is about to report. All analysis is oriented around preparing the analyst for this print.

### 2. Last Quarter Recap
Pull the most recent quarter's full financials from Daloopa. Calculate 4 quarters backward from `latest_calendar_quarter` (for YoY context).

**Pull:** Revenue, Gross Profit, Operating Income, EBITDA, Net Income, Diluted EPS, Operating Cash Flow, CapEx, FCF (calc.), Segment/product revenue breakdown.

**Company-specific KPIs:**
{_KPI_TAXONOMY}

**Summarize the story of last quarter in 3-5 bullets:**
- What beat expectations (guidance or consensus)?
- What missed or disappointed?
- What was the stock reaction? (use `get_stock_prices` per Section 1.7 to get the actual next-day move; supplement with WebSearch for narrative context if needed)
- What narrative emerged from the call? (e.g., "AI monetization acceleration," "margin expansion story intact," "consumer weakness")
- What was the single most debated metric?

This is the baseline everyone on the upcoming call will be anchoring to.

### 3. Outstanding Guidance for Upcoming Quarter
Search for ALL guidance series using keywords: "guidance", "outlook", "estimate", "forecast", "target". Apply the +1 quarter offset to identify which guidance applies to the upcoming print:
- CRITICAL: Guidance from Q(N) earnings call applies to Q(N+1) results
- The guidance issued during the `latest_calendar_quarter` earnings call is what applies to the upcoming quarter

**Pull and present:**
- Revenue guidance (point estimate or range)
- EPS guidance
- Margin guidance (gross, operating, EBITDA)
- CapEx guidance
- Segment-level guidance (if available)
- KPI guidance (subscriber adds, unit volumes, ARPU targets, etc.)

**Search filings for directional/qualitative guidance:**
- Search documents for: "expect", "anticipate", "similar to", "consistent with"
- Search documents for: "low single digit", "mid single digit", "double digit", "sequential"
- Search documents for: "headwind", "tailwind", "conservatively", "assumes"
- Capture exact management quotes with document citations

**Flag any guidance updates between quarters:**
- Search for "pre-announce", "update", "revise" in the most recent quarter's filings
- Check if the company issued an 8-K updating guidance after the last earnings call

Present all guidance in a single table: Metric | Guidance Value | Source Quarter | Type (Quantitative/Directional).

### 4. Guidance Credibility & Whisper Number
This section MUST be built entirely from Daloopa data — guidance series AND actual result series pulled via `get_company_fundamentals`. Do not use web search or estimates for this analysis.

**Step 1: Pull 8 quarters of guidance data.**
You already discovered guidance series in Section 3. Now pull ALL of those guidance series for the last 8 quarters (from `latest_calendar_quarter` backward). These are the guidance values management provided each quarter.

**Step 2: Pull 8 quarters of corresponding actuals.**
For every guided metric, identify the corresponding actual result series (e.g., if there is a "Revenue guidance" series, pull the actual "Revenue" series). Pull these actuals for the same 8-quarter period.

**Step 3: Build the complete beat/miss table.**
Apply the +1 quarter offset: guidance from Q(N) is compared to the actual result in Q(N+1). For EVERY quarter where both a guidance value and a corresponding actual exist, compute:
- Guidance value (midpoint if range)
- Actual value
- Delta (Actual - Guidance midpoint)
- Beat/Miss % ((Actual - Guidance midpoint) / |Guidance midpoint| x 100)
- Classification: Beat / In-line / Miss (use +/-1% threshold for in-line)

**Present a FULL detail table — every quarter, every guided metric.** This is the core analytical engine of the whisper number. Do not summarize or abbreviate — show all rows. Format:

| Guidance Source Qtr | Metric | Guidance (Mid) | Actual Qtr | Actual | Delta | Beat/Miss % |

If a company provides range guidance (low/high), show the midpoint and note the range width. If a company only provides directional guidance for some metrics (e.g., "revenue growth in low teens"), convert to an implied numeric value for comparison (e.g., 12-13% → midpoint ~12.5% applied to prior year actual).

**Step 4: Compute summary statistics from the detail table:**
- Beat rate per metric (% of quarters where actual > guidance midpoint)
- Average beat magnitude per metric (in absolute terms and %)
- Beat pattern trend: is the beat getting larger (sandbagging increasing), shrinking (guidance getting more accurate), or volatile? Look at the last 4 vs. prior 4.
- Range width trend: is management tightening or widening guidance ranges?

**Step 5: Calculate the implied "whisper number":**
- Whisper = Current guidance midpoint + Average historical beat (from the detail table above)
- This is the REAL bar the stock is trading against, not the stated guidance
- If the company beats by 2% on average, the market expects a 2% beat — an in-line result to guidance is effectively a miss
- Calculate whisper for EVERY guided metric, not just revenue

**Present the whisper summary:**
| Metric | Current Guidance (Mid) | Avg Historical Beat | Implied Whisper | Beat Rate (n/N) |

**Credibility verdict:** Is management's guidance informative (tight, accurate) or performative (always sandbagged, uninformative)? If the beat rate is >90%, say so — it means the guidance number is a floor, not a forecast. If the beat magnitude is increasing, management is becoming MORE conservative over time.

### 5. Peer & Adjacent Company Read-Throughs
This is the most differentiated section. For companies in the same sector that have ALREADY reported this earnings season, their results contain direct signal about the upcoming print.

**Identify the read-through universe (aim for 5-8 companies):**
- **Competitors**: Direct rivals in the same market
- **Suppliers**: Companies that sell to the target company
- **Customers**: Companies that buy from the target company
- **Industry bellwethers**: Large companies whose results signal sector trends

**CRITICAL: Always use Daloopa as the primary data source for peer analysis.** For each peer:

1. **Look up the peer in Daloopa:** `discover_companies` with the peer's ticker. If Daloopa has the company, check `latest_calendar_quarter` to determine whether they have already reported the relevant quarter.
2. **If the peer has data for the current earnings season quarter:** Pull their financials from Daloopa (`discover_company_series` → `get_company_fundamentals`). Focus on 2-4 metrics most relevant to the read-through (e.g., for a supplier: revenue, segment breakdown, inventory; for a competitor: revenue growth, market share proxies, pricing commentary).
3. **Search the peer's filings in Daloopa:** `search_documents` with keywords related to the target company's products, markets, or industry.
4. **Use web search only to supplement Daloopa data** — for earnings-season timing confirmation, stock price reactions, or analyst commentary that Daloopa filings don't cover.

**For each read-through, extract (with Daloopa citations):**
1. **The specific data point** — the peer's metric that creates signal. Cite the Daloopa `fundamental_id`.
2. **The implication** — bullish or bearish for the target company, and why
3. **Confidence level** — High (direct disclosed relationship), Moderate (inferred from industry), Low (circumstantial)

**For peers that haven't reported yet:** Note them as "reports after {ticker}" — their results will be a read-through in the opposite direction.

**Group read-throughs by:**
- **Competitors** — share shift signals, pricing environment, demand trends
- **Suppliers** — order book signals, inventory levels, capacity commentary
- **Customers** — demand signals, inventory destocking/restocking, spending priorities
- **Industry Bellwethers** — macro/sector health, end-market demand

**Web research for sector context (supplementary only — after Daloopa pulls):**
- Search: "{{ticker}} sector earnings season {{year}} read through" — analyst commentary on cross-company signals
- Search: "{{ticker}} competitors results {{upcoming_quarter_label}} {{year}}" — what peers have already signaled

### 6. Key Metrics to Watch
Identify the 5-7 metrics the analyst should focus on when the print drops. For each metric:

| Metric | Current Level | Guidance/Expected | Bullish Threshold | Bearish Threshold | Why It Matters |

**Be specific with thresholds** — not "revenue growth" but "revenue above $95B signals iPhone cycle acceleration; below $92B confirms China weakness." Not "margins" but "gross margin above 47% confirms services mix shift; below 45% signals hardware pricing pressure."

**Prioritize by information value:**
1. Metrics where guidance has been vague or directional (highest uncertainty)
2. Metrics where peer read-throughs are conflicting (the print will resolve the debate)
3. Metrics that drive the forward multiple (the ones the market will re-rate on)
4. KPIs that lead revenue by 1-2 quarters (predictive of next quarter's financials)

### 7. Consensus & Positioning
Gather available consensus context:

**From data sources (consensus estimates if available):**
- Consensus revenue and EPS for the upcoming quarter
- Number of analysts at Buy / Hold / Sell
- Consensus price target (median and range)
- Recent estimate revision trends (last 30/60/90 days — moving up or down?)

**From web search (supplement or replace if consensus data unavailable):**
- Search: "{{ticker}} earnings preview consensus estimates {{upcoming_quarter_label}} {{year}}" — sell-side previews
- Search: "{{ticker}} analyst expectations {{year}}" — positioning and sentiment

**Note limitations** if consensus data is not directly available. Even directional context ("estimates have been revised up 3% over the last 90 days") is valuable.

### 8. Historical Earnings Reaction
**Stock price data (from Daloopa):**
Use `get_stock_prices` (see Section 1.7) to get actual post-earnings price moves for the last 4-6 earnings prints. For each historical earnings date, pull prices for a window: `start_date` = 1 trading day before earnings, `end_date` = 3-5 trading days after. Compute:
- Next-day move (pre-earnings close → post-earnings close)
- 3-day drift (post-earnings close → 3 days later)

To estimate historical earnings dates, use the quarter-end date + ~30-45 days as an approximation, or use WebSearch to confirm exact dates if needed.

Also pull the current stock price (3 most recent calendar days) for the report header.

**Supplement with web search for options context:**
- Search: "{{ticker}} options implied move earnings {{upcoming_quarter_label}}" — current implied volatility

**Present as a table:**
| Quarter | Revenue Beat/Miss | EPS Beat/Miss | Next-Day Move | 3-Day Drift | Notes |

Populate the Revenue/EPS Beat/Miss columns from the guidance credibility analysis in Section 4. The price move columns come from `get_stock_prices`.

**Pattern identification:**
- Does the stock tend to sell off on beats? (buy-the-rumor, sell-the-news pattern)
- Does it rally on in-line results? (low expectations already embedded)
- Is there a pattern of post-earnings drift (continued move in the days after)?
- What's the current implied move from the options market? If it's elevated vs. history, the market expects a big move.

### 9. Macro & Sector Backdrop
Web search for developments since last quarter that could affect results:
- Search: "{{ticker}} {{industry}} outlook {{current_year}}" — sector developments
- Search: "{{ticker}} headwinds tailwinds {{current_year}}" — company-specific macro factors

**Distill into 5-8 bullets, each with a directional tag (Positive / Negative / Uncertain):**
- Industry-specific: new regulations, competitor product launches, market share shifts
- Macro: FX moves (specify currencies and direction), commodity prices, interest rates
- Policy: tariffs, trade restrictions, tax changes
- Channel: inventory levels in the channel, distributor commentary, supply chain status
- Company-specific: product launches since last quarter, management changes, M&A

Keep each bullet to one sentence. The analyst needs context, not a macro essay.

### 10. Potential Surprises & Call Catalysts
Beyond the numbers, what could management announce that would move the stock? Search filings and news for signals:
- Search documents: "restructuring", "acquisition", "buyback", "dividend" in recent filings
- Search: "{{ticker}} potential announcement catalyst {{year}}" — speculative but grounded

**Categories:**
- **Capital allocation**: New buyback authorization, dividend change (hike/cut/initiation), M&A announcement, asset sale/spinoff
- **Operational**: Restructuring/layoffs, new product launch, partnership/contract win, segment reporting changes
- **Strategic**: New guidance metrics, long-term targets update, management changes, investor day announcement
- **Accounting/Disclosure**: Guidance methodology change, segment redefinition, one-time charge pre-announcement

For each potential surprise, note the signal strength (rumored / speculated / no signal) and the likely stock impact direction.

### 10b. Expert Call Color (optional)
Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip this step and leave expert-call content out of the report.

Otherwise, triage by `summary` and read the most recent calls relevant to the upcoming quarter. Extract what insiders say about current-quarter demand, pricing, competition, margins and product adoption, and compare it with the outstanding guidance (Step 3) and the whisper number (Step 4):
- Does expert color point above or below guidance? On which metric?
- Does it support or undercut a Key Metric to Watch (Step 6) or a Potential Surprise (Step 10)?

Label each point as expert opinion, state the `interviewed_affiliation`, and cite every one: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`. A strong expert signal can inform the Bull Catalyst / Bear Risk in the checklist, labelled as expert-sourced.

### 11. Pre-Earnings Checklist
A concise, actionable summary that fits on a single card. This is what the analyst tapes to their monitor:

**The Numbers:**
- Revenue whisper: $X.XX (guidance: $X.XX, avg beat: +X.X%)
- EPS whisper: $X.XX (guidance: $X.XX, avg beat: +X.X%)

**Top 3 Metrics to Watch:**
1. [Metric] — current: X, bull: >Y, bear: <Z
2. [Metric] — current: X, bull: >Y, bear: <Z
3. [Metric] — current: X, bull: >Y, bear: <Z

**The Bull Catalyst:** What would make this stock go up 5%+ after the print? (one sentence)

**The Bear Risk:** What would make this stock go down 5%+ after the print? (one sentence)

**Read-Through Signal:** After this company reports, what does it mean for [2-3 other names]?

**Historical Pattern:** Last 4 prints averaged +/-X% next-day move; options imply +/-X% this time.

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Executive summary (2-3 sentences: what quarter is coming, what the key debate is, what the whisper number implies)
- Last quarter recap (story + key metrics table)
- Outstanding guidance table with source citations
- Whisper number calculation with historical beat/miss detail table
- Peer read-throughs (grouped by Competitors / Suppliers / Customers / Industry, with Daloopa citations on peer data)
- Key metrics to watch (table with specific thresholds)
- Consensus & positioning summary
- Historical earnings reaction table
- Macro & sector backdrop (bulleted list with directional tags)
- Potential surprises & call catalysts
- Expert call color vs guidance, each point with its expert call citation (only if expert calls were available)
- Pre-earnings checklist (prominently styled — this is the payoff of the whole report)

Highlight what makes this print particularly interesting: Is the whisper number meaningfully above guidance (setting up for disappointment even on a beat)? Are peer read-throughs conflicting (creating genuine uncertainty)? Is there a potential surprise catalyst that could overshadow the numbers? Give the analyst the single most important thing to watch.

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def precedent_transactions(ticker: str) -> str:
    """Precedent Transactions"""
    return f"""\
Build a precedent transactions analysis for {ticker}. This is the third pillar of valuation (alongside trading comps and DCF) — it answers: what have acquirers actually paid for businesses like this one? The output is two tables: comparable M&A transactions with deal multiples, and the subject company's own acquisition history.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

Identify:
- Full legal company name
- Primary stock exchange and reporting currency
- Country of domicile and primary operations
- Industry and sub-sector
- Approximate revenue and EBITDA scale (to calibrate comparable deal sizing)

### 2. Subject Company Financials
Calculate 4 quarters backward from `latest_calendar_quarter`. Pull from Daloopa:
- Revenue (compute trailing 4Q / LTM total)
- EBITDA (compute trailing 4Q; if not available, use Operating Income + D&A, label "(calc.)")
- Operating Income
- Net Income
- Free Cash Flow (OCF - CapEx, label "(calc.)")

These serve as the reference point for comparing deal multiples — what would an acquirer be paying relative to this company's current financials?

### 3. Identify Comparable Precedent Transactions
Find 8-15 completed M&A transactions from the last 7-10 years involving target companies comparable to the subject. "Comparable" means:
- Same industry and sub-sector
- Similar business model (e.g., SaaS, semiconductor IP, consumer internet, industrials)
- Roughly comparable scale — within ~0.5x-4x of the subject's revenue
- Completed transactions only (not rumored, not pending)

**Research sources in priority order:**
1. **SEC EDGAR** (for US targets) — SC TO, DEFM14A, 8-K filings disclose EV and deal terms
2. **Equivalent regulators for non-US targets:** FCA (UK), EDINET (Japan), HKEx (Hong Kong), SEDAR+ (Canada), ASX (Australia)
3. **Official investor relations press releases** from acquirer or target
4. **Reputable financial news:** Reuters, Bloomberg, Wall Street Journal, Financial Times

Use web search to identify deals: "{{industry}} acquisitions {{sub-sector}} last 10 years", "{{ticker}} comparable M&A transactions", "{{sector}} deal comps precedent transactions".

**Do NOT use:** finance blogs, Yahoo Finance editorial, Benzinga, Seeking Alpha, Motley Fool, Zacks, TipRanks, StockTwits, Reddit, anonymous wiki contributions, or aggregators without a traceable primary source.

{_SOURCE_QUALITY}

For each transaction, capture:
- Announcement date
- Acquirer name
- Target name
- Transaction Enterprise Value
- Deal consideration (All Cash / All Stock / Cash + Stock)
- Source (press release URL, SEC filing, or regulatory filing)

### 4. Source Target Financials via Daloopa
For each target company in the precedent transactions table, source LTM Revenue and EBITDA from Daloopa:

1. **Look up the target** using `discover_companies` with the target's ticker or name
2. **Find relevant series** using `discover_company_series` with keywords `["revenue", "EBITDA"]` and the appropriate period (the last complete fiscal year before the deal announcement)
3. **Pull the data** using `get_company_fundamentals` with the discovered series IDs
4. For EBITDA, look for series containing "Adjusted EBITDA", "EBITDA", or fall back to "Operating Income" + D&A
5. If a target is not in Daloopa (e.g., pre-IPO targets, private companies), fall back to SEC filings, press releases, or regulatory filings

**Daloopa is the primary source.** Only fall back to other sources when a target is genuinely unavailable in the database.

### 5. Compute Deal Multiples
For each transaction where both EV and financials are available:
- **EV/Revenue** = Transaction EV / LTM Revenue
- **EV/EBITDA** = Transaction EV / LTM EBITDA
- Round to one decimal, append "x"
- If a figure cannot be sourced, mark as **N/A** — do not estimate

Compute summary statistics (excluding N/A values):
- 75th Percentile
- **Average** (bold)
- **Median** (bold)
- 25th Percentile

If fewer than 3 valid data points exist for a multiple, note that the statistic is not meaningful.

### 6. Subject Company's Acquisition History
Find deals where the subject company itself was the acquirer. Sources: company IR page, SEC 8-K or equivalent filings, Reuters/Bloomberg/WSJ.

For each acquisition, capture:
- Date
- Target name
- Deal value (if disclosed)
- Consideration (Cash / Stock / Mix)
- Strategic rationale (one sentence from press release or filing)

### 7. Implied Valuation for Subject Company
Apply the precedent transaction multiples to the subject's current financials:

| Methodology | Percentile | Multiple | Subject LTM Metric | Implied EV |
|---|---|---|---|---|
| EV/Revenue | Median | XX.Xx | $XXX | $XXX |
| EV/Revenue | 25th-75th | XX.Xx-XX.Xx | $XXX | $XXX-$XXX |
| EV/EBITDA | Median | XX.Xx | $XXX | $XXX |
| EV/EBITDA | 25th-75th | XX.Xx-XX.Xx | $XXX | $XXX-$XXX |

Convert implied EV to implied equity value (EV - Net Debt) and implied share price where market data is available. Compare to current market price.

**Context matters more than precision:**
- Precedent transaction multiples are snapshots from specific deal contexts (competitive auctions, strategic premiums, distressed sales). Note which deals had unusual dynamics.
- Control premiums are embedded in these multiples — a public market investor should not expect to realize the full precedent transaction value unless a takeout actually happens.
- If the current market cap is well below precedent transaction implied value, that's a signal of takeout optionality, not necessarily undervaluation.

### 8. Deal Environment Commentary
Search filings and news for context on the M&A environment:
- Search: "{{industry}} M&A outlook {{current_year}}" — deal activity trends
- Search: "{{ticker}} acquisition target rumors" — is the subject itself a takeout candidate?

Summarize in 3-5 bullets:
- Is deal activity in this sector accelerating or declining?
- What are typical premiums being paid (control premium trends)?
- Are strategic buyers or financial sponsors (PE) driving activity?
- Any regulatory headwinds to deals in this space (antitrust scrutiny)?
- Is the subject company a plausible acquisition target? Why or why not?

## Output

{_HTML_TEMPLATE}

The report should include interactive features:
- **Clickable acquirer names** in the precedent transactions table that open a modal showing all source links for that transaction (press release, SEC filing, Daloopa data links). Implement with `data-` attributes and safe DOM methods (`createElement`, `textContent`, `appendChild`) — never `innerHTML`.
- **Consideration badges** styled inline: All Cash (green background `#27AE60`), All Stock (purple background `#8E44AD`), Cash + Stock (amber background `#F39C12`).

Include these sections in the HTML report:
- Summary (2-3 sentences: What do precedent transactions imply for this company's valuation? How does it compare to the current market price?)
- Subject Company Overview (exchange, currency, industry, LTM Revenue and EBITDA with Daloopa citations)
- Selected Precedent Transactions table (Date, Acquirer, Target, EV, LTM Rev, LTM EBITDA, EV/Rev, EV/EBITDA, Consideration — with Daloopa-cited financials, clickable acquirers, 75th/Average/Median/25th summary rows)
- Implied Valuation table (Methodology, Multiple, Subject Metric, Implied EV, Implied Equity, Implied Price, vs Current)
- Subject Company Acquisition History table (Date, Target, Deal Value, Consideration, Strategic Rationale)
- Deal Environment (3-5 bullets on sector M&A trends, control premiums, takeout potential)
- Sources (numbered footnote list — each deal with press release link, SEC filing, Daloopa data links)

Highlight: what precedent transactions imply about the company's takeout value, how it compares to the current market price, and whether the sector M&A environment supports deal activity.

Data sourced from Daloopa
"""




@daloopa_mcp.prompt
def unit_economics(ticker: str) -> str:
    """Unit Economics"""
    return f"""\
Perform a bottoms-up unit economics decomposition for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}
{_KPI_TAXONOMY}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Series Discovery & Business Archetype Detection
Cast a wide net to discover ALL available series for {ticker}. Search with multiple keyword sets to maximize coverage:
- Financial: "revenue", "income", "profit", "margin", "eps", "cost"
- Operating KPIs: "subscriber", "user", "customer", "unit", "arpu", "retention", "churn"
- Segment/Product: "segment", "product", "service", "geographic"
- Business-specific: "store", "gmv", "order", "booking", "backlog", "premium", "loan", "aum", "room", "seat", "bed", "acreage"

Collect all unique series IDs. Read every series name and description returned. **This is how you learn what kind of business this is and what unit-level KPIs Daloopa tracks for it.**

Based on series availability, classify the business into one of these archetypes (or a hybrid). This classification drives the entire report structure:

| If you find series like... | Archetype | Unit = |
|---|---|---|
| ARR, MRR, net dollar retention, customers, ACV, churn, CAC, LTV | **SaaS / Subscription** | Customer or subscription |
| Store count, same-store sales, AUV, restaurant-level margin, new openings | **Unit-based retail / Restaurant** | Store or unit |
| GMV, take rate, orders, AOV, active buyers/sellers | **Marketplace / E-commerce** | Order or transaction |
| Subscribers, ARPU, churn, content spend per sub | **Consumer subscription (media/streaming)** | Subscriber |
| Premiums written, loss ratio, combined ratio, policies in force | **Insurance** | Policy |
| NIM, loans, deposits, provision for credit losses, NCOs | **Banking / Lending** | Loan or account |
| ASP, units shipped, cost per unit, gross margin per unit | **Hardware / Manufacturing** | Unit shipped |
| AUM, management fee rate, performance fees, fund flows | **Asset Management** | Dollar of AUM |
| Revenue per available room (RevPAR), occupancy, ADR | **Hospitality / Lodging** | Room night |
| RPM, RASM, CASM, load factor, ASMs | **Airlines / Transportation** | Available seat mile |
| Revenue per user, DAU, MAU, ARPU, engagement | **Digital platform / Advertising** | User |
| Beds, admissions, revenue per admission, case mix | **Healthcare facilities** | Admission or bed |
| Acreage, production per acre, realized price per unit | **Commodity / E&P** | Unit of production |

If the business is a hybrid or doesn't fit neatly, construct a custom framework from the available series. The archetype is a starting guide, not a constraint.

**Edge cases:**
- **Diversified / multi-segment companies**: Pick the largest or most analytically interesting segment for primary analysis. Note other segments briefly. If the user specifies a segment, focus there.
- **Pre-revenue / early-stage companies**: Focus on burn rate per unit of growth, cash efficiency, and path to unit profitability.
- **Financial companies (banks, insurance, asset managers)**: These have specialized unit economics. For banks, the "unit" is a dollar of assets — focus on NIM, fee income/assets, efficiency ratio, credit costs. For insurance, focus on the combined ratio decomposition. Don't force a SaaS or retail framework onto financials.
- **Companies with no obvious unit-level KPIs in Daloopa**: Fall back to a margin bridge / operating leverage analysis using standard income statement data. Decompose revenue into whatever sub-components are available (segment, geography, product line) and analyze profitability at that level. Note the limitation.
- **Companies that stopped disclosing unit data**: Some major companies (e.g., Apple post-2018) no longer report unit shipments or ASPs. If unit-level data is not available, adapt to the highest-resolution decomposition the data supports (e.g., segment revenue x segment margin). Clearly flag the data gap and explain what proxy you used. Do not fabricate unit estimates.

### 3. Unit Economics Data Pull
Calculate 10 quarters backward from `latest_calendar_quarter`. Pull all archetype-relevant series identified in Step 2 for those periods, plus standard financials:
- Revenue (total and segment)
- COGS / cost of revenue
- Gross profit
- Operating income
- Net income
- All operating KPIs relevant to the detected archetype

**Derived metrics** (calculate from pulled data, label each as "(calc.)" and show formulas):
- Revenue per unit (Revenue / units)
- Gross margin per unit
- Contribution margin per unit (if variable costs are available)
- Unit growth rate (QoQ and YoY)
- Revenue per unit growth rate (QoQ and YoY)
- Any archetype-specific derived metrics (e.g., CAC payback = CAC / (ARPU x gross margin), LTV/CAC, 4-wall margin, take rate, combined ratio)

### 4. Qualitative Research
Search SEC filings via `search_documents` for context on the unit economics. Use archetype-specific search terms:
- **SaaS**: Try "net dollar retention", "customer acquisition cost"; fallback to "expansion", "churn", "upsell"
- **Restaurant/Retail**: Try "average unit volume", "restaurant-level margin"; fallback to "same-store", "new unit", "unit opening"
- **Marketplace**: Try "take rate", "gross merchandise value"; fallback to "active buyers", "order volume", "monetization"
- **Hardware/Manufacturing**: Try "average selling price", "units shipped"; fallback to "ASP", "volume", "mix"
- **Insurance**: Try "combined ratio", "loss ratio"; fallback to "underwriting", "premium", "policy"
- **Banking**: Try "net interest margin", "provision"; fallback to "loan growth", "credit quality", "efficiency"
- **Digital platform**: Try "average revenue per user", "monthly active users"; fallback to "engagement", "monetization", "ARPU"
- **General (all archetypes)**: Try "unit economics", "pricing"; fallback to "profitability", "margin", "per unit"

Extract management commentary on pricing, retention, expansion, new unit openings, margin levers, etc. with document citations.

**Expert calls (optional):** Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, triage by `summary` for insider views on the same unit-economics levers (pricing power, churn, CAC, unit ramp, take rate) and note where they confirm or contradict management. Label each as expert opinion and cite: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

## Report Sections

### Section 1: Business Model & Unit Definition (brief)
- 2-3 sentence description of what the "unit" is for this business
- Why this decomposition matters for understanding the company's economics
- What the revenue build-up looks like: units x revenue-per-unit, or equivalent

### Section 2: Revenue Decomposition
- Show the bottoms-up revenue build: how units x price/rate x utilization (or equivalent) bridges to reported revenue
- Table: quarterly history (10 quarters) showing each component
- Highlight which lever is driving growth: volume vs. price vs. mix
- Include growth rates (YoY) as sub-rows beneath each metric

### Section 3: Unit-Level Profitability
The core of the report. Show margin/profitability at the unit level over time:
- For SaaS: gross margin per customer, CAC payback period, LTV/CAC ratio
- For restaurants: 4-wall EBITDA margin, new unit payback, cash-on-cash return
- For marketplace: contribution margin per order, after accounting for fulfillment/transaction costs
- For insurance: loss ratio + expense ratio = combined ratio per policy
- For hardware: gross margin per unit, cost per unit breakdown
- Adapt to whatever the business actually is
- Table: historical trend with period-over-period change
- Explicitly call out whether unit economics are improving or deteriorating and by how much

### Section 4: Cohort / Vintage Analysis (if data supports it)
- For subscription businesses: net retention curves, expansion vs. contraction
- For unit-based businesses: same-store vs. new-store contribution, unit maturation
- For lending: vintage loss curves, seasoning
- If insufficient data for true cohort analysis, note this and substitute with proxy analysis (e.g., new customer growth rate vs. retention rate implies cohort behavior)

### Section 5: Scalability & Operating Leverage
- How do unit economics change as the business scales?
- Fixed cost absorption: which costs are truly fixed vs. variable per unit?
- Show operating leverage by plotting revenue growth vs. cost growth
- Incremental margins: are they expanding or compressing as the business grows?

### Section 6: Key Drivers & What to Watch
This is the most analytically valuable section. Based on the data, identify:
- **The 3-5 metrics that matter most** for this company's unit economics, ranked by sensitivity / impact
- For each metric: current level, historical range, direction of travel, and what would cause it to inflect
- **Bull case drivers**: what would improve unit economics (e.g., pricing power, mix shift to higher-margin products, operating leverage kicking in, retention improving)
- **Bear case risks**: what would deteriorate unit economics (e.g., competitive pricing pressure, rising CAC, input cost inflation, regulatory impact on take rates)
- Connect each driver to its P&L impact: "a 100bps improvement in net retention would add ~$X to ARR" or "each new store generates ~$Xm in 4-wall EBITDA in year 2"

### Section 7: Summary Assessment
- 3-4 sentence verdict on the health and trajectory of the company's unit economics
- Is this a business with improving, stable, or deteriorating unit economics?
- What is the single most important thing to monitor going forward?

## Analytical Standards
- **Three-layer density**: every data point should have context (vs. prior period, vs. peers if known) and an implication (what it means for the investment case)
- **Show your math**: when you derive a metric (e.g., implied CAC = S&M expense / new customers added), show the calculation explicitly so the reader can verify
- **Flag data gaps**: if a key metric for the archetype isn't available in Daloopa's data, say so explicitly and explain what proxy you used or why the analysis is limited
- **No generic filler**: if you don't have data to support a section, skip it or shorten it. Never pad with boilerplate
- **Source everything**: every number should be traceable. Use Daloopa source citations
- **Prefer rates and ratios over absolutes**: unit economics are about efficiency, not scale. Lead with margins, returns, and per-unit metrics. Include absolutes as context

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary (2-3 sentences: what is the "unit"? Are unit economics improving or deteriorating? Key takeaway)
- Business Model & Unit Definition
- Revenue Decomposition table (10 quarters: units, revenue per unit, revenue — with Daloopa citations and YoY growth sub-rows) + commentary on volume vs. price drivers
- Unit-Level Profitability table (10 quarters: archetype-specific unit margins — with Daloopa citations) + commentary on unit economics trajectory
- Cohort / Vintage Analysis (or note if insufficient data)
- Scalability & Operating Leverage table (10 quarters: revenue growth vs cost growth, incremental margins) + operating leverage assessment
- Key Drivers & What to Watch (ranked drivers with sensitivity analysis and bull/bear scenarios)
- Summary Assessment (3-4 sentence verdict)

Highlight the 2-3 most important findings about the company's unit economics and what they signal for the investment case.

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def working_capital(ticker: str) -> str:
    """Working Capital"""
    return f"""\
Perform a cash conversion cycle, earnings quality, and working capital deep-dive for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}

## Analysis Steps

### 1. Company Lookup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations below
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

### 2. Series Discovery & Working Capital Profile Detection
Cast a wide net to discover ALL available series for {ticker}. Search with multiple keyword sets to maximize coverage:
- Balance sheet: "receivable", "inventory", "payable", "deferred revenue", "contract", "prepaid", "accrued", "current asset", "current liabilit"
- Cash flow: "cash flow from operations", "working capital", "depreciation", "amortization", "stock-based comp", "capital expenditure", "free cash flow"
- Income statement: "revenue", "cost of goods", "cost of revenue", "operating income", "net income"
- Business-specific: "backlog", "billing", "remaining performance obligation", "provision", "allowance", "reserve", "unearned premium", "loss ratio"

Collect all unique series IDs. Read every series name carefully. Understand what balance sheet line items, cash flow details, and business-specific KPIs are available.

Based on series availability, classify the business's working capital profile:

| If you find series like... | Profile | Primary focus |
|---|---|---|
| Inventory, COGS, accounts payable, accounts receivable | **Inventory-intensive (manufacturing, retail, consumer goods)** | Full CCC decomposition: DIO + DSO - DPO. Inventory is the core risk. Watch for inventory-to-sales divergence, channel stuffing signals, obsolescence risk |
| Deferred revenue, contract liabilities, billings, remaining performance obligations | **Negative working capital / SaaS / subscription** | Deferred revenue is the key asset — cash collected before revenue recognized. Focus on billings vs. revenue spread, deferred revenue growth vs. revenue growth, and whether the cash-first dynamic is strengthening or weakening |
| Receivables and payables but minimal/no inventory | **Asset-light services (consulting, staffing, advertising, tech services)** | DSO is the main event. Receivables quality, aging, concentration. Unbilled receivables or contract assets as early warning. DPO as a secondary lever |
| Loans, deposits, allowance for credit losses, provision expense, net charge-offs | **Financial institutions (banks, specialty finance)** | Traditional CCC is meaningless. Focus on provision adequacy (allowance/loans, provision/NCOs, reserve coverage), deposit cost and mix, and the gap between provision expense and actual cash losses realized as the earnings quality signal |
| Policy reserves, loss reserves, unearned premiums, LAE | **Insurance** | Reserve adequacy is the working capital equivalent. Prior-year reserve development (favorable/adverse), loss ratio trends, reserve-to-premium ratios. Cash flow from underwriting vs. reported underwriting income |
| Contract assets, unbilled receivables, costs to obtain contracts, progress billings | **Long-cycle / contract-based (construction, defense, engineering)** | Percentage-of-completion dynamics. Overbilling vs. underbilling, contract asset growth vs. revenue, cash collection timing on milestones. Watch for aggressive revenue recognition through under-reserved contract losses |
| Deferred commissions, capitalized content/software, prepaid expenses dominate | **High-intangible / platform** | "Hidden" working capital in capitalized costs. Focus on capitalization rate vs. amortization, whether capitalizing faster than amortizing (building a balloon), and the cash flow impact of these non-traditional working capital items |

If the company is a hybrid or doesn't map cleanly, construct a blended framework.

**Edge cases:**
- **SaaS / negative working capital businesses**: Traditional CCC is misleading or meaningless. Pivot to deferred revenue dynamics, billings analysis, and RPO trends. Working capital is a source of cash, not a use. Earnings quality analysis still applies (accruals ratio, CFO/NI) but interpret directionally opposite: declining deferred revenue growth is the red flag, not rising receivables.
- **Financial institutions**: Skip CCC entirely. The balance sheet IS the product. Focus on credit quality and reserve adequacy: allowance for loan losses / total loans, provision expense / net charge-offs (reserve build/release), vintage analysis if available, and the gap between provision expense booked through earnings and actual cash losses realized.
- **Insurance companies**: Skip CCC. Focus on loss reserve adequacy and development. Prior-year reserve development (favorable = over-reserved; adverse = insufficient). Show the trend. Connect reserve movements to reported combined ratio and operating income.
- **Pre-revenue / early-stage companies**: Focus on burn rate and cash runway. Frame as "how much cash is being consumed by the operating cycle" rather than earnings quality.
- **Conglomerates / multi-segment**: Use consolidated working capital data but flag if segment mix makes the consolidated CCC misleading.
- **Seasonal businesses**: Normalize for seasonality by comparing each quarter to the same quarter prior year, not prior sequential quarter. Call out the seasonal pattern.
- **Companies with large non-cash charges**: SBC, amortization of intangibles, and impairments can distort the CFO/NI ratio. Provide both unadjusted and adjusted (ex-SBC, ex-amortization) versions.

### 3. Working Capital Data Pull
Calculate 10 quarters backward from `latest_calendar_quarter`. Pull all working capital components identified in Step 2:

**Balance sheet:** Accounts receivable, Inventory (total + breakdown if available), Accounts payable, Deferred revenue / contract liabilities, Contract assets / unbilled receivables, Prepaid expenses, Accrued liabilities / other current liabilities, Total current assets, Total current liabilities.

**Income statement:** Revenue, COGS / cost of revenue (if applicable), Operating income, Net income.

**Cash flow:** CFO, Changes in each working capital component (if available as separate line items), D&A, Stock-based compensation, CapEx, Free cash flow (compute as CFO - CapEx if not available directly — "(calc.)").

**Important: YTD-to-quarterly conversion.** Some companies report cash flow items on a fiscal year-to-date basis. Check whether CF data appears to be YTD (values increasing monotonically through the fiscal year, then resetting). If so, convert to quarterly values by subtracting the prior quarter's YTD figure. Note this conversion in the report.

**Business-specific KPIs** as identified in Step 2.

**Derived metrics** (calculate from pulled data, label each as "(calc.)" and show formulas):
- DSO = (Accounts Receivable / Revenue) x days-in-period
- DIO = (Inventory / COGS) x days-in-period (if inventory-intensive)
- DPO = (Accounts Payable / COGS) x days-in-period
- CCC = DSO + DIO - DPO (if applicable)
- Accrual ratio = (Net Income - CFO) / Average Total Assets
- Cash conversion ratio = CFO / Net Income
- Working capital intensity = Delta Net Working Capital / Delta Revenue
- Profile-specific derived metrics (e.g., deferred revenue days for SaaS, allowance/loans for banks, reserve-to-premium for insurance)

### 4. Qualitative Research
Search SEC filings for context on working capital dynamics. Use profile-specific search terms:
- **Inventory-intensive**: Try "inventory reserves", "inventory write-down"; fallback to "excess and obsolete", "channel inventory", "sell-through"
- **SaaS/subscription**: Try "remaining performance obligations", "deferred revenue"; fallback to "billings", "contract liabilities", "revenue recognition"
- **Services**: Try "unbilled receivables", "days sales outstanding"; fallback to "allowance for doubtful accounts", "contract assets"
- **Financials**: Try "allowance for credit losses", "provision"; fallback to "net charge-offs", "reserve adequacy", "CECL"
- **General (all profiles)**: Try "accounts receivable", "accounts payable"; fallback to "working capital", "cash conversion", "liquidity"

Extract management commentary on working capital trends, collection issues, inventory management, supplier terms, etc. with document citations.

### 5. Analysis & Report Synthesis

**Section 1: Working Capital Profile**
- 2-3 sentences identifying the business's working capital archetype and why it matters
- What is the "unit of working capital risk" for this business? (inventory for manufacturer, receivables for services, deferred revenue for SaaS, reserves for insurance)
- One sentence on headline finding: is working capital a source of strength, neutral, or a red flag right now?

**Section 2: Cash Conversion Cycle (or profile-adapted equivalent)**
For inventory-intensive businesses, show the full CCC decomposition:
- DSO, DIO, DPO, CCC — quarterly history (10 quarters)
- Include YoY change as sub-rows
- Highlight any quarter where a component moved more than 5 days

For non-inventory businesses, adapt the framework:
- SaaS/subscription: "Days Deferred Revenue Outstanding" (deferred revenue / revenue x days), billings-to-revenue ratio, net working capital as % of revenue
- Services: DSO decomposition (billed vs. unbilled), DPO, net working capital days
- Financials: Skip CCC — use provision/NCO coverage, allowance/loans, deposit mix
- Insurance: Skip CCC — use reserve development, combined ratio decomposition, cash flow from underwriting vs. reported income

**Section 3: Earnings Quality Assessment**
Three sub-analyses:

*3a. Accruals Analysis*
- Sloan accrual ratio: (Net Income - CFO) / Average Total Assets
  - Persistent high positive accruals = low earnings quality = earnings running ahead of cash
  - Negative accruals (CFO > Net Income) = high earnings quality
- Show quarterly trend. Decompose the accrual: which specific working capital line items are driving the gap between earnings and cash flow?

*3b. Cash Conversion Ratio*
- CFO / Net Income, quarterly and trailing-twelve-month
- Healthy business should convert >80% of NI to CFO (SaaS may be >100%; capex-heavy need FCF/NI)
- Flag any quarter where conversion drops below 60% and explain why

*3c. Revenue-to-Receivables Divergence*
- Revenue growth vs. receivables growth on the same basis (YoY)
- When receivables growth persistently exceeds revenue growth: potential term extensions, deteriorating credits, or collection issues
- Calculate divergence spread (receivables growth - revenue growth), show whether widening or narrowing

**Section 4: Working Capital Intensity & Growth Drag**
- Calculate: Delta Net Working Capital / Delta Revenue for each period (use YoY changes, not QoQ, to avoid seasonal noise)
- Trend: is the business becoming more or less capital-efficient as it scales?
- Quantify FCF impact: "In the last four quarters, working capital consumed $Xm of cash, reducing FCF by X% vs. stable working capital"
- Contextualize with capex intensity: total investment = capex + working capital investment, both as % of revenue

**Section 5: Component Deep-Dives**
For each material working capital component (2-3 that matter most for this business type):
- Current level (absolute and as days / % of revenue)
- Historical trend (10 quarters)
- Rate of change: improving or deteriorating, and is the rate of change accelerating?
- Context: management commentary from filings if available
- Benchmark: vs. company's own history (don't fabricate peer comps)

Which components depends on profile:
- Inventory-intensive: Inventory (raw/WIP/finished if available), Receivables, Payables
- SaaS: Deferred Revenue, Contract Assets, Deferred Commissions
- Services: Receivables (billed + unbilled), Accrued Liabilities
- Financials: Loan Loss Allowance, Provision Expense, Net Charge-Offs
- Insurance: Loss Reserves, Unearned Premiums, Prior-Year Development

**Section 6: Red Flags & Green Flags**
Explicit, concise checklist format. Scan the data for each and report findings:

*Red flags (earnings quality / liquidity concerns):*
- DSO increasing while revenue growth is slowing (demand deterioration masked by term extensions)
- Inventory growing faster than COGS or revenue (demand softening, potential write-down ahead)
- DPO declining (suppliers tightening terms — potential credit deterioration signal)
- Accrual ratio rising above +5% (earnings quality deteriorating)
- CFO/Net Income < 0.6x for two or more consecutive quarters
- Receivables growth > revenue growth for 3+ consecutive quarters
- Deferred revenue growth decelerating faster than revenue growth (pipeline weakening for subscription businesses)
- Unbilled receivables / contract assets growing rapidly (aggressive percentage-of-completion or ASC 606 recognition)
- Capitalized costs (software, commissions, content) growing faster than associated revenue (building an amortization balloon)
- Working capital intensity ratio rising (growth becoming more capital-consumptive)
- Allowance/loans declining while loan growth accelerates (under-reserving for banks)

*Green flags (strong cash generation / conservative accounting):*
- DSO declining or stable while revenue grows (pricing power, healthy demand)
- CCC shortening over time (operational improvement)
- CFO/Net Income persistently > 1.0x (earnings over-earned in cash)
- Negative net working capital (float-funded business model — customers pay before you deliver)
- Deferred revenue growing faster than revenue (strong forward visibility)
- Accrual ratio consistently negative (cash earnings exceed reported earnings)
- Allowance/loans stable or rising modestly while credit metrics are benign (conservative reserving)

For each flag triggered, include the specific data that triggered it and the implication. Use Daloopa citations for every figure.

**Section 7: Key Drivers & What to Watch**
- 3-5 working capital metrics that matter most for {ticker}, ranked by sensitivity to the investment thesis
- For each: current level, direction, historical range, and what would cause an inflection
- Scenario analysis: "If DSO increases another 5 days from here, the company would need an additional ~$Xm in working capital, reducing FCF by ~X%"
- What to watch next quarter: specific items to monitor in the next earnings release or 10-Q filing

**Section 8: Summary Assessment**
- 3-4 sentence verdict on working capital health and earnings quality
- Is this a cash-generative business with conservative accounting, or is there a gap between reported earnings and economic reality?
- What is the single biggest risk (or source of comfort) in the working capital profile?

**Analytical standards:**
- Three-layer density: every metric has a data point, context (vs. history), and implication (so what?)
- Show your math: all derived metrics show formula and inputs
- Use quarterly data, show TTM where appropriate (accruals ratio more meaningful on TTM basis)
- Flag seasonality: compare YoY not just QoQ for directional conclusions
- Distinguish levels from changes: high DSO may be the business model (not a flag) — rising DSO is the concern
- No false precision: quarterly balance sheets are point-in-time snapshots, acknowledge limitations
- Source everything: every number traceable to Daloopa with citations
- Flag data gaps: if key components aren't broken out, note what that limits

## Output

{_HTML_TEMPLATE}

Include these sections in the HTML report:
- Summary (2-3 sentences: working capital profile, headline earnings quality finding, key risk or comfort)
- Working Capital Profile (archetype and unit of risk)
- Cash Conversion Cycle table (10 quarters: DSO, DIO, DPO, CCC or profile equivalent, with YoY change sub-rows)
- Earnings Quality Assessment with three sub-sections:
  - Accruals Analysis table (10 quarters: Net Income, CFO, Accrual Ratio)
  - Cash Conversion Ratio table (10 quarters: CFO, NI, CFO/NI, TTM CFO/NI)
  - Revenue vs. Receivables Divergence table (10 quarters: Revenue YoY, Receivables YoY, Divergence spread)
- Working Capital Intensity & Growth Drag table (Delta NWC, Delta Revenue, WC Intensity, CapEx % Rev, Total Investment % Rev)
- Component Deep-Dives (2-3 focused analyses on the most material components)
- Red Flags & Green Flags (checklist format with specific data citations)
- Key Drivers & What to Watch (ranked drivers, scenario analysis, next-quarter monitoring)
- Summary Assessment (3-4 sentence verdict)

Highlight the key findings: Is this a cash-generative business? Are there earnings quality concerns? What should an analyst focus on in the next filing?

Data sourced from Daloopa
"""
# ============================================================================
# 2. DELIVERABLE SKILLS
# ============================================================================


@daloopa_mcp.prompt
def research_note(ticker: str) -> str:
    """Research Note"""
    return f"""\
Generate a comprehensive research note for {ticker}. This is the most thorough single-company analysis — equivalent to an institutional initiation note.

NOTE: The original skill produces a .docx Word document via infra scripts. This prompt produces the full analytical content as structured markdown. For .docx rendering, use the project repo's `infra/docx_renderer.py`.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}
{_CONSENSUS}

## Analysis Phases

### Phase A — Company Setup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

Use `get_stock_prices` (see Section 1.7) with `company_id` and `dates` for the 3 most recent calendar days to get current price. Combine with Daloopa fundamentals (shares outstanding, total debt, cash) to compute market cap, enterprise value, and trading multiples (P/E, EV/EBITDA, P/S — see Section 1.7). For beta, use infra scripts or web search.

### Phase B — Core Financials + Cost Structure
Calculate 8 quarters backward from `latest_calendar_quarter`. Pull Income Statement: Revenue, Gross Profit, Operating Income, Net Income, Diluted EPS, EBITDA (compute if needed — "(calc.)"), SG&A, R&D.

Cash Flow & Balance Sheet: Operating Cash Flow, CapEx, FCF (OCF - CapEx — "(calc.)"), Cash, Total Debt, Net Debt, D&A.

**For every value, record its fundamental_id for citations.**

Compute margins and YoY growth. Every Daloopa number must include citation link.

**Cost Structure:** Search for cost-related series ("cost of goods", "materials", "manufacturing"). Identify 3-5 biggest cost items. Pull R&D and SG&A separately, compute % of revenue trends. For each major margin, identify expansion/compression drivers.

### Phase C — KPIs, Segments & Industry Deep Dive
{_KPI_TAXONOMY}

Search for company-specific KPIs, segment revenue, geographic revenue, share count, buybacks. Pull the same 8 quarters (from `latest_calendar_quarter`).

**Industry Deep Dive** — determine sector and apply:
- Manufacturing: bookings, backlog, book-to-bill, capacity utilization
- SaaS: ARR/MRR, net retention, customer cohort, RPO/deferred revenue
- Retail: same-store sales, store count, traffic vs ticket, inventory health
- Financials: NIM, provisions, loan growth, capital ratios
- Healthcare: pipeline summary, product revenue, patent cliff
- Energy: production volumes, realized pricing, reserves, breakeven

### Phase D — Guidance Track Record
Search for guidance series. Pull guidance and actuals. Apply +1 quarter offset. Compute beat/miss rates and patterns.

{_GUIDANCE_RULES}

### Phase E — What You Need to Believe
Using trailing 4Q totals and segment trends, build **falsifiable bull/bear beliefs**:

**Bull Beliefs (4-6):** Each with bold statement + 2-3 sentences of evidence with citations. Each must be testable with observable data within 6 months.

**Bear Beliefs (4-6):** Same format for downside case.

**Valuation Math:** Bull target = forward multiple x forward earnings. Bear target = same with bear assumptions. Show the math.

**Risk/Reward:** Compare bull upside % vs bear downside %. Flag significant asymmetry. State which side has better risk/reward.

### Phase F — Capital Allocation
Pull buyback, dividend, share count, FCF data. Compute shareholder yield, FCF payout ratio, net leverage.

### Phase G — Valuation

**DCF:** Calculate WACC (CAPM), project FCF 5 years, terminal value, implied share price, sensitivity table.

**Comps:** Identify 5-8 peers. Get peer trading multiples. Include forward multiples if consensus available. Compute implied valuation range.

### Phase H — Qualitative Research + News & Catalysts

**SEC Filings:** Search for risk factors, growth drivers, competitive dynamics, management outlook, strategic topics. Organize into risks (ranked), investment thesis, company description.

**Expert Calls (optional):** Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, triage by `summary` and use insider views on demand, pricing, competition and margins to test the thesis pillars and risks: note where experts confirm or contradict management. Label each as expert opinion and cite: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})` — fold the cited points into the investment thesis and risks.

**News (web search):** 4 queries covering recent headlines, analyst sentiment, catalysts/risks, industry outlook. Organize into:
- News timeline: 6-10 key events, reverse chronological, with sentiment tags
- Forward catalysts: near-term (0-3mo HIGH), medium-term (3-12mo MEDIUM), long-term (1-3yr LOW)
- Policy backdrop: macro/regulatory context (if material)

{_SOURCE_QUALITY}

### Phase I — Charts
Describe what charts would be produced (the LLM receiving this prompt cannot generate images, but should describe the data): Revenue trend, margin trend, segment pie, DCF sensitivity heatmap.

### Phase J — Synthesis + Tensions + Monitoring

**Core Synthesis:** Executive summary (3-4 sentences with directional view), variant perception (where is consensus wrong?), key findings (top 3-5), red flags.

**Five Key Tensions:** 5 bull/bear debates, each one line, alternating lean, citing data.

**Monitoring Framework:**
- Quantitative: 5-7 metrics with thresholds ("Metric: value → bull threshold / bear threshold")
- Qualitative: 5-7 factors (management tone, competitive dynamics, regulatory, concentration, capital allocation)

## Output

Present the complete research note as structured markdown with these sections:
1. Cover: company name, ticker, date, price, market cap
2. Five Key Tensions
3. Executive Summary + Key Metrics table
4. Investment Thesis + Variant Perception
5. Company Description
6. News Timeline
7. Financial Analysis tables (8Q) + margin analysis + OpEx breakdown
8. Industry Deep Dive
9. Segment and Geographic tables
10. KPI tables
11. Guidance Track Record
12. What You Need to Believe (bull/bear beliefs + valuation math + risk/reward)
13. Forward Catalysts + Policy Backdrop
14. Capital Allocation commentary
15. Valuation (DCF summary + sensitivity + Comps)
16. Risks (ranked)
17. Monitoring Framework (quantitative + qualitative)

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def build_model(ticker: str) -> str:
    """Build Model"""
    return f"""\
Build a comprehensive Excel financial model for {ticker}.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_MARKET_DATA}
{_CONSENSUS}
{_EXCEL_ARTIFACT}

## Analysis Phases

### Phase 1 — Company Setup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

Use `get_stock_prices` (see Section 1.7) with `company_id` and `dates` for the 3 most recent calendar days to get current price. Combine with Daloopa fundamentals (shares outstanding, total debt, cash) to compute market cap, enterprise value, and trading multiples (see Section 1.7). For beta, use infra scripts or web search.

### Phase 2 — Comprehensive Data Pull
Calculate periods backward from `latest_calendar_quarter`. Pull as much data as Daloopa has for this company. Target 8-16 quarters.

**Income Statement:** Revenue, COGS, Gross Profit, R&D, SG&A, Total OpEx, Operating Income, Interest Expense/Income, Pre-tax Income, Tax Expense, Net Income, Diluted EPS, Diluted Shares, EBITDA (or compute), D&A.

**Balance Sheet:** Cash, Short-term Investments, AR, Inventory, Total Current Assets, PP&E, Goodwill, Total Assets, AP, Short-term Debt, Long-term Debt, Total Liabilities, Total Equity.

**Cash Flow:** OCF, CapEx, D&A, Acquisitions, Dividends Paid, Share Repurchases, FCF.

**Segments:** Revenue by segment, operating income by segment if available.

**KPIs:** All company-specific operating metrics.

**Guidance:** All guidance series and corresponding actuals.

### Phase 3 — Market Data & Peers
Identify 5-8 peers with trading multiples. Get risk-free rate. Include NTM estimates if consensus available.

### Phase 4 — Projections
Project 4-8 quarters forward:
- Revenue: guidance + decay to long-term growth
- Margins: mean-revert to trailing averages
- CapEx, D&A, tax rate, share count: trailing trends

Show all assumptions clearly.

### Phase 5 — DCF Inputs
- WACC (CAPM: Rf + Beta x ERP; cost of debt from interest/debt)
- 5-year FCF projections (annualized from quarterly)
- Terminal value (perpetuity growth 2.5-3%)
- Sensitivity matrix: WACC (7 values) x terminal growth (6 values)

### Phase 6 — Build Excel

Create the workbook with these sheets:

1. **Dashboard** — Key metrics summary, current price, implied values
2. **Income Statement** — Full P&L with historical + projected quarters, margins as sub-rows
3. **Balance Sheet** — Full BS with historical quarters
4. **Cash Flow** — Full CF with historical + projected, FCF computation
5. **Segments** — Revenue by segment with growth rates
6. **KPIs** — All operating metrics with trends
7. **Projections** — Forward estimates with editable assumption cells (highlight in yellow)
8. **DCF** — WACC calculation, FCF projections, terminal value, valuation bridge, sensitivity matrix
9. **Comps** — Peer multiples table with median/mean, implied valuation

{_EXCEL_ARTIFACT}

## Output

Present the model as a React artifact with SheetJS that builds the .xlsx with all 9 sheets above. Include:
- Download button for the .xlsx file
- HTML table previews of Dashboard, Income Statement, and DCF sheets
- Summary: trailing revenue, projected growth, implied DCF value, peer-implied range
- Note that yellow cells in Projections tab are editable inputs

All Daloopa-sourced figures use citation format.

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def comp_sheet(ticker: str) -> str:
    """Comp Sheet"""
    return f"""\
Build a multi-company industry comp sheet Excel model for {ticker} and its peers.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_MARKET_DATA}
{_CONSENSUS}
{_EXCEL_ARTIFACT}

## Analysis Steps

### 1. Company & Peer Setup
Look up the target company by ticker using `discover_companies`. Capture `company_id`, `latest_calendar_quarter` (anchor for all period calculations), and `latest_fiscal_quarter`. Note the firm name for report attribution (default: "Daloopa").

Then identify 6-10 comparable companies (direct competitors, business model peers, size peers, growth peers). Look up all company_ids. List with justification.

### 2. Deep Data Gathering
For EACH company (target + all peers), pull from Daloopa:

**Calculate 8 quarters backward from `latest_calendar_quarter`. Pull financials:** Revenue, Gross Profit, Operating Income, Net Income, Diluted EPS, OCF, CapEx, D&A, FCF (OCF - CapEx), R&D, SG&A.

**Segment revenue** (all segments, 8 quarters).

**Company-specific KPIs:**
{_KPI_TAXONOMY}

**Stock prices & valuation multiples:**
Use `get_stock_prices` (see Section 1.7) to pull prices for ALL companies in a single batch call. Get:
- Current price: `dates` = 3 most recent calendar days for all company_ids
- Quarter-end prices: `dates` = quarter-end dates matching the financial periods (for historical multiples)

Then compute valuation metrics by combining stock prices with Daloopa fundamentals:
- **Market Cap** = Close price × Diluted shares outstanding
- **Enterprise Value** = Market Cap + Total Debt - Cash
- **P/E (trailing)** = Market Cap / Net Income (trailing 4Q)
- **EV/EBITDA** = EV / EBITDA (trailing 4Q)
- **P/S** = Market Cap / Revenue (trailing 4Q)
- **P/B** = Market Cap / Total Equity
- **EV/FCF** = EV / Free Cash Flow (trailing 4Q)
- **FCF Yield** = FCF (trailing 4Q) / Market Cap
- **Dividend Yield** = Dividends Paid (trailing 4Q) / Market Cap

For beta, use infra scripts or web search (see Section 2). For forward multiples, use consensus estimates if available (Section 3).

### 3. KPI Discovery & Mapping
Build coverage matrix: which KPIs for which companies. Group into categories: Segment Revenue, Growth KPIs, Unit Economics, Efficiency, Engagement. Flag comparable vs company-specific.

### 4. Compute Derived Metrics
Per company: Gross/Operating/Net/FCF margin (each Q), Revenue/EPS YoY (each Q), Net Debt, Net Debt/EBITDA, Shareholder Yield.

**Historical multiples (from quarter-end prices pulled in Section 2):**
- Compute P/E, EV/EBITDA, P/S, EV/FCF at each quarter-end to show how multiples have trended
- This lets the reader see whether the current multiple is elevated or depressed vs. the company's own history

**Implied valuation:** For each methodology (P/E, EV/EBITDA, P/S, EV/FCF): peer median multiple x target metric = implied value → implied share price. Compute median implied price.

### 5. Build Excel

Create the workbook with 8 sheets:

1. **Comp Summary** — All companies, multiples, implied valuation one-pager
2. **Revenue Drivers** — Unit economics decomposition per company (trailing 4Q)
3. **Operating KPIs** — Cross-company KPI comparison matrix
4. **Financial Summary** — Side-by-side income statements (trailing 4Q)
5. **Growth & Margins** — Trend analysis (up to 8Q)
6. **Valuation Detail** — Implied prices by methodology, premium/discount
7. **Balance Sheet & Capital** — Leverage and capital returns
8. **Raw Data** — Full quarterly appendix per company

{_EXCEL_ARTIFACT}

## Output

Present as a React artifact with SheetJS building the .xlsx with all 8 sheets. Include:
- Download button
- HTML preview of Comp Summary and Valuation Detail sheets
- Summary: target positioning vs peers (growth, margins, valuation), most differentiated KPIs, implied valuation range, key risk

All Daloopa-sourced figures use citation format.

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def ib_deck(ticker: str, category: str = "ib-advisory") -> str:
    """IB Deck"""
    return f"""\
Build an institutional-grade pitch deck for {ticker}.

Category: {category} (options: "ib-advisory" for M&A/fairness opinions, "activist-ls" for shareholder campaigns/investment memos)

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}
{_CONSENSUS}
{_HTML_TEMPLATE}

## Phases

### Phase 1 — Requirements
Determine deck scope based on category:
- **IB Advisory**: M&A advisory, fairness opinions, board presentations. Navy/steel/gold palette. "CONFIDENTIAL" marking.
- **Activist / L-S Equity**: Shareholder campaigns, investment memos. Navy/blue/orange palette.

**Firm Attribution:**
- Firm name defaults to "Daloopa". If the user specifies a firm name in their prompt, use that instead.
- **NEVER hallucinate a firm name** (Goldman Sachs, Morgan Stanley, JPMorgan, etc.).
- Include firm name on the cover slide and in all slide footers.

### Phase 2 — Data Gathering
Look up the company by ticker using `discover_companies`. Capture `company_id`, `latest_calendar_quarter`, and `latest_fiscal_quarter`. Use `latest_calendar_quarter` to anchor all period calculations.

Use Daloopa MCP for all financial data. Target comprehensive coverage:
- **5+ years of quarterly financials** — calculate 20+ quarters backward from `latest_calendar_quarter` (income statement, balance sheet, cash flow)
- Segment and geographic breakdowns
- All company-specific KPIs
- 6-10 peers with trading multiples and Daloopa fundamentals
- Guidance and consensus estimates
- SEC filings: risk factors, growth drivers, M&A commentary, strategic language

Use `get_stock_prices` (see Section 1.7) to pull current prices for the target AND all peers in a single batch call (`dates` = 3 most recent calendar days). Also pull quarter-end prices for historical multiples and TSR. Combine with Daloopa fundamentals to compute market cap, EV, and trading multiples (see Section 1.7). For beta, use infra scripts or web search.

### Phase 3 — Analysis
- **Valuation**: DCF (WACC, 5Y FCF, terminal, sensitivity), comps table, implied range
- **Scenarios**: Bull/base/bear with bottoms-up segment builds — be honest about most likely
- **Capital allocation**: Buybacks, dividends, yield, leverage — flag value-destructive patterns
- **Projections**: 3-5 year forward — challenge assumptions

**Critical assessment:** The deck should present an honest analytical view, not a promotional pitch. If the valuation looks stretched, say so. If growth is decelerating, show it clearly. If risks are material, give them proper weight. Institutional investors will dismiss analysis that reads as advocacy rather than research.

### Phase 4 — Build Presentation
Structure as 14 slides. Present each as a section with content:

1. **Cover** — Company name, deck title, date, "Prepared by {{FIRM_NAME}}", "CONFIDENTIAL" marking (if IB Advisory)
2. **Disclaimer** — Standard legal boilerplate
3. **Table of Contents** — Numbered sections
4. **Section Divider: Situation Overview**
5. **Executive Summary** — Two columns: situation overview + key findings
6. **Company Overview** — KPI callout row (4-6 key metrics), business description, segment breakdown table
7. **Financial Summary** — Dense table: income statement + margins + per-share + growth rates (8+ quarters)
8. **Section Divider: Valuation Analysis**
9. **Peer Benchmarking** — Full comps table (6-10 peers, multiples, footnoted)
10. **Valuation Analysis** — Football field description (horizontal bars per methodology with ranges) + methodology summary
11. **DCF Detail** — Projection table + sensitivity matrix + WACC assumptions
12. **Section Divider: Conclusion**
13. **Scenario Analysis** — Bull/base/bear comparison + metric table
14. **Appendix** — Raw data tables

Every content slide must have 2-3+ data-rich elements. No sparse slides. All figures with Daloopa citations.

**Slide footer** (on every slide except cover): left="Prepared by {{FIRM_NAME}}", center="CONFIDENTIAL" (if IB Advisory), right="Page N". Replace {{FIRM_NAME}} with user-specified firm or "Daloopa" (default). NEVER hallucinate a firm name.

## Output

Present as a **complete, self-contained HTML document** using the design-system CSS template above. Use CSS `@page` with landscape orientation, 16:9 aspect ratio (1280x720px per slide). Each slide is a `<div class="slide">` with `page-break-after: always`.

Every content slide must include KPI callout rows, dense tables, football field chart (CSS-only horizontal bars), sensitivity matrices, etc. All figures with Daloopa citations.

Summarize: key findings, implied valuation range, number of slides.

Data sourced from Daloopa
"""


# ============================================================================
# 3. COMPOSITE SKILLS
# ============================================================================


@daloopa_mcp.prompt
def initiate(ticker: str) -> str:
    """Initiate"""
    return f"""\
Initiate coverage on {ticker}. Produce both a comprehensive research note AND an Excel financial model from a single data-gathering pass.

NOTE: The original skill produces .docx + .xlsx via infra scripts. This prompt produces: (1) full research note content as structured markdown, and (2) the Excel model as a React artifact with SheetJS.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_EXPERT_CALLS}
{_NUMBER_FMT}
{_TABLE_CONV}
{_ANALYTICAL_VOICE}
{_MARKET_DATA}
{_CONSENSUS}
{_GUIDANCE_RULES}
{_EXCEL_ARTIFACT}

## Phases

### Phase 1 — Company Setup
Look up {ticker} using `discover_companies`. Capture:
- `company_id`
- `latest_calendar_quarter` — anchor for all period calculations
- `latest_fiscal_quarter`
- Firm name for report attribution (default: "Daloopa")

Use `get_stock_prices` (see Section 1.7) with `company_id` and `dates` for the 3 most recent calendar days to get current price. Combine with Daloopa fundamentals (shares outstanding, total debt, cash) to compute market cap, EV, and trading multiples (see Section 1.7). For beta and risk-free rate, use infra scripts or web search (defaults: beta=1.0, Rf=4.5%).

### Phase 2 — Comprehensive Data Gathering
Calculate 8-16 quarters backward from `latest_calendar_quarter`. Pull the superset needed for both outputs:

**Full Income Statement:** Revenue, COGS, Gross Profit, R&D, SG&A, Total OpEx, Operating Income, Interest, Pre-tax Income, Tax, Net Income, Diluted EPS, Shares, EBITDA/D&A.

**Full Balance Sheet:** Cash, Investments, AR, Inventory, Current Assets, PP&E, Goodwill, Total Assets, AP, Short/Long Debt, Total Liabilities, Equity.

**Full Cash Flow:** OCF, CapEx, D&A, Acquisitions, Dividends, Buybacks, FCF.

**Segments:** Revenue and operating income by segment.

**Geographic:** Revenue by geography.

**KPIs:**
{_KPI_TAXONOMY}

**Guidance:** All guidance series and actuals.

### Phase 3 — Peer Analysis
Identify 5-8 peers. Get trading multiples. Include NTM estimates if consensus available. Pull peer fundamentals from Daloopa (revenue growth, margins).

### Phase 4 — Projections
Project 4-8 quarters forward: Revenue (guidance + decay), margins (mean-revert), CapEx, D&A, tax, share count (trailing trends). Show assumptions.

### Phase 5 — DCF Valuation
WACC (CAPM), 5-year FCF projections, terminal value (perpetuity growth 2.5-3%), implied share price, sensitivity table (WACC x terminal growth).

### Phase 6 — Qualitative Research
Search filings for: risk factors, growth drivers, competitive dynamics, management outlook, capital allocation strategy, company-specific strategic topics. Extract: business description, risks (ranked), investment thesis, catalysts.

**Expert calls (optional):** Call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). If the tool is unavailable or returns a message instead of calls, skip it. Otherwise, triage by `summary` and use insider views on demand, pricing, competition and margins to test the thesis and risks; label each as expert opinion and cite: `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### Phase 7 — What You Need to Believe
Build falsifiable bull/bear beliefs:
- 4-6 bull beliefs with evidence and citations (testable in 6 months)
- 4-6 bear beliefs with evidence and citations
- Valuation math for each side: forward multiple x earnings = target
- Risk/reward asymmetry assessment

### Phase 8 — Synthesis
Executive summary (3-4 sentences with directional view), variant perception, key findings (top 3-5), five key tensions, monitoring framework (quantitative + qualitative).

News context: web search for recent headlines, analyst sentiment, catalysts, industry outlook. Organize into timeline, forward catalysts, policy backdrop.

{_SOURCE_QUALITY}

## Output — Part 1: Research Note

Present the complete research note as structured markdown with all sections:
Cover, Five Key Tensions, Executive Summary, Investment Thesis, Company Description, News Timeline, Financial Analysis (8Q tables + margins + OpEx), Industry Deep Dive, Segments/Geographic, KPIs, Guidance Track Record, What You Need to Believe, Catalysts, Capital Allocation, Valuation (DCF + Comps), Risks, Monitoring Framework.

## Output — Part 2: Excel Model

Create a React artifact with SheetJS building the .xlsx with 9 sheets:
1. Dashboard, 2. Income Statement, 3. Balance Sheet, 4. Cash Flow, 5. Segments, 6. KPIs, 7. Projections (yellow editable cells), 8. DCF, 9. Comps

Include download button and HTML previews.

Summary: key valuation range (DCF + comps), top 3 findings.

Data sourced from Daloopa
"""


# ============================================================================
# 4. WORKBOOK-EDIT SKILLS
# ============================================================================


@daloopa_mcp.prompt
def port_replicate_model(ticker: str, instructions: str = "") -> str:
    """Port / Replicate Model"""
    return f"""\
Replicate an existing Excel model or template the user uploaded for a new company: {ticker}.
User instructions: {instructions or "none — detect the template, target and data tab from the workbook"}

The common real ask is not "build from scratch" — it's "make my model for company A work for company B" and "link the historicals to the DATA tab I already pulled." Match the template's structure, formatting and formula logic exactly; swap only the company's data, segments and KPIs.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_WORKBOOK_IO}
{_MODELING_CONVENTIONS}

## Step 0 — Resolve and Announce

1. **Sheets.** List the workbook's sheets with each one's used range, mix of typed / formula / text cells, whether it's blank, and which other sheets its formulas reference.
2. **Detect the roles** (the user's instructions override every one):
   - **Data tab** — a sheet named `DATA`, `Daloopa`, `Input` or `Sheet1`, or a mostly-typed sheet the model's formulas read from. May not exist.
   - **Source (template)** — the populated model sheet with the most formulas, not the data tab.
   - **Target** — a sheet whose name contains {ticker}; else a blank sheet; else the source itself.
   - **Shape:** target blank or missing → `build` (replicate into a blank tab); target = source → `in-place` (swap data, not structure); target partly filled and named for {ticker} → `resume` (complete only what's missing).
3. **Companies.** `discover_companies(keywords=["{ticker}"])` → `company_id`, `latest_calendar_quarter`, `latest_fiscal_quarter`. Identify the template's company from its header rows, tab name or Daloopa links.
4. **Announce** in one line, e.g. *"Source `TNL Model` → target `HGV` (blank) · data: link to `DATA` · mode: build · new company HGV (Hilton Grand Vacations)"*. Continue with Steps 1–3 (reading only), then pause at Step 4.

## Step 1 — Study the Template

Read the source sheet and capture, exhaustively:
- **Structure:** section order, row labels, subtotal rows, period header rows, the actual→forecast boundary, and which data-tab cells the template's formulas read.
- **Formula logic:** formulas vs typed cells; how historicals are sourced (`INDEX/MATCH` or direct links to the data tab, or typed); how the statements link; forecast formulas.
- **Formatting and conventions** (see Modeling Conventions). If formatting can't be read, say so and use the defaults — never invent a style.

For `resume`, also read the partial target and diff it against the template row by row; what's done stays as it is.

## Step 2 — Map Template Lines to {ticker}

1. **Find series — one call:** `discover_company_series(company_id, keywords=[every template row label that holds data, with parenthetical and singular/plural variants], calendar_periods=[...])`.
2. **Fetch — one call:** `get_company_fundamentals(company_id, calendar_periods=[the template's historical periods, re-anchored to {ticker}'s latest_calendar_quarter], series_ids=[...])`. Keep every datapoint's `id`.
3. **Reporting differences:** a segment/KPI {ticker} reports that the template lacks → add a row. One the template has that {ticker} doesn't report → blank or remove it, never fabricate. Flag every add/remove.
4. **Preserve driver logic** when names change (units × price stays units × price with {ticker}'s metrics).

Relabel the period columns for {ticker}'s fiscal calendar and convert figures to the template's unit basis.

## Step 3 — Decide Link vs Write

- **Link to the user's data tab** when one exists: formulas referencing it (typically `INDEX/MATCH` on label + period header, matching the template). In `in-place`, re-point the existing formulas to {ticker}'s rows.
- **Stage data first, then link** if the data tab holds the old company's data or none for {ticker}: in `in-place`, refresh the data tab itself; in `build`, add a new `DATA_{ticker}` tab with the same layout (the template still needs its own data). If the existing data cells carry Daloopa links, the new cells get links to their datapoints too.
- **Write values directly** into the model only when there is no data tab, or the template types its actuals.
- Keep the template's typed-vs-formula pattern; forecast columns stay formulas.

## Step 4 — Present the Plan and Wait

Show: the announce line; a **line mapping table** (template label → {ticker} series with a sample cited value → link / write / formula / blank), marking every added and removed row; the data-sourcing decision; the conventions to replicate (observed vs defaulted); limits honoured and incidental references to update (e.g. a ticker in a header cell). **Wait for the user to approve or correct it before Step 5.**

## Step 5 — Build

Produce the change list (see Working on the User's Workbook) for the target sheet, plus the data tab from Step 3:
1. A new target or data sheet, with column widths, freeze panes and formatting copied from the template's corresponding ranges (state "copy formatting from `TNL Model!A1:Q90`" rather than listing every style).
2. Labels, values and formulas — every formula re-pointed to {ticker}'s data, never the template's.
3. Incidental references the user called out.

In `in-place` with a limit like "only grey cells", touch nothing else. An added row in `in-place` goes in an empty row inside its section if one exists; otherwise list it as a manual "insert a row below row N" step.

## Step 6 — Verify

1. No formula in the target still points at the template company's data.
2. Spot-check 3–5 key rows (revenue, operating income, a KPI): what each linked cell resolves to equals {ticker}'s Daloopa figure (cite it).
3. Recompute the template's own check rows (balance check, tie-outs), statement footing, and segment sum vs total revenue, and state the expected value of each — the user confirms them in Excel.

## Output

1. The announce line and the approved mapping.
2. The change list (primary), with every structural change called out: rows added/removed, a new data tab, manual steps.
3. Expected check values.
4. Anything not done (unresolved series, unreported periods left blank) and why.
5. Optionally, the SheetJS file — labelled "Values/formulas only — formatting lost".

Never restyle cells you weren't asked to touch, never clobber a formula you weren't asked to change, never fabricate a segment, KPI or period {ticker} doesn't report.

Data sourced from Daloopa
"""


@daloopa_mcp.prompt
def fix_debug_audit(range: str = "", instructions: str = "") -> str:
    """Fix / Debug / Audit"""
    return f"""\
Diagnose an existing, user-built Excel model the user uploaded.
Range: {range or "not given — use the main model sheet's used range (for a balance break, the rows around the off check)"}
User instructions: {instructions or "none — audit and report only"}

The deliverable is a finding (and, when asked, a fix) — not a new model. Localize the problem; never re-derive or rebuild the model.

{_DALOOPA_TOOLS}
{_PERIOD_DETERMINATION}
{_CITATIONS}
{_NUMBER_FMT}
{_WORKBOOK_IO}
{_MODELING_CONVENTIONS}
{_MODEL_CHECKS}

## Step 0 — Resolve and Announce

1. **Sheet.** The sheet in the range; else the sheet with the most formula cells.
2. **Task** — inferred from the instructions; exactly one of:

   | Task | Triggered by |
   |---|---|
   | `balance-break` | "doesn't balance", "doesn't tie", "check is off" |
   | `restatement` | "restated", "resegmented", "recast", "new segment structure" |
   | `edit` | a concrete transformation: convert units, re-base, wrap in IFERROR, flip signs, rename labels |
   | `audit` | everything else, including no instructions |

   A balance break found during an audit is localized as part of the audit.
3. **Fix or report.** Produce fixes only when the instructions ask ("fix", "correct", "repair", or any `edit` task). "Don't change anything" / "just review" — or no instruction — means report only: findings, no change list.
4. **Ticker** (for the source check and restatements): a ticker in the instructions → Daloopa links in the sheet (resolved in the source check) → the file or tab name → a company name in the header rows. Confirm with `discover_companies`. If none resolves and the task needs one, ask.
5. **Announce** in one line, e.g. *"Sheet `Model` · range `B10:M80` · task: audit · mode: fix · ticker HGV"*. Report-only: continue. Fix mode: wait for the user to confirm before producing the change list.

## Step 1 — Read

Read the range, the same rows' neighbouring columns, and the header rows that name each column's period; then only the cells the range's formulas reference. Record each column's period, the actual→forecast boundary, and the unit basis.

## Task A — Balance-Break Localization

- The first column where the break appears points at the period that introduced it.
- Read the sign and size against the signature table above (line-item amount, round/×1000, growing, constant from the first forecast column).
- Walk the rollforwards backwards, the four usual causes first.
- Trace dependents of the off cell to the offending input. **Never plug the difference** — report the broken link and its fix.

## Task B — Audit

Run every check on every cell of the range before proposing any change, then fix in this order (a cell that passes stays as it is):
1. **Sort the cells:** formula, formula pasted as a value, typed input, typed total.
2. **Pasted formulas get the neighbours' formula back.** When the cells on both sides in the row hold the same (column-shifted) formula, a typed number between them is that formula pasted as a value — a long decimal tail, or a value equal to what the formula gives, confirms it. Restore exactly that formula, in reported and forecast columns alike. That decision is final: these cells skip the source check and are never set to zero.
3. **Typed inputs in reported periods go to the source check — always.** Only Daloopa can tell an altered figure from a correct one; an audit that skipped this is unfinished.
4. **Typed totals get the formula their row uses.**
5. **Existing formulas change only when the fix is certain:** an error value, a broken or blank reference, or a total missing a line of its own section. A formula the author may have meant is reported and left alone.
6. **Formatting** follows each cell's kind after steps 2–5: compare font, fill and number format with same-kind cells in the row and change only the attribute that differs.
7. **Report** any total that still differs from Daloopa's, with both figures — never change an input or a restored formula to close it.

Also look for: formula errors and broken cross-sheet links; deliberate hardcodes in calculated rows (flag as plugs); sign inconsistencies (a cost positive in one period, negative in another; a CF working-capital sign contradicting the BS change); drift between cells that should be identical; unit or period-label inconsistencies.

### Source check

Check every remaining typed number in a reported (actual) column against Daloopa — not formula cells, not estimate/forecast columns:
1. `discover_companies(keywords=["TICKER"])`; map each column header to a calendar quarter via the fiscal↔calendar offset.
2. **One** `discover_company_series(company_id, keywords=[every audited row label with variants], calendar_periods=[...])`.
3. **One** `get_company_fundamentals(company_id, calendar_periods=[audited periods], series_ids=[every candidate])`.
4. For a cell linked to `daloopa.com/src/{{id}}`, the series is the one whose datapoint `id` equals it; no match → "not checked — link not resolved". Unlinked rows use an unambiguous label match; none → "not checked — no series".
5. Compare after converting to the sheet's unit and sign convention. A difference beyond the cell's displayed rounding is a finding: cell, sheet figure, Daloopa figure with citation.
6. Fix (fix mode): Daloopa's figure as a plain value, format kept, no new hyperlink. Never fix by copying a neighbour, back-solving from a total, or changing the total.

## Task C — Restatement Reconciliation

- Identify what changed: `search_documents(keywords=["restated", "recast", "segment"], company_ids=[company_id], calendar_periods=[recent 2-4 quarters])`, then pull the restated series.
- Recast the affected historical periods to the new structure; where the company only restated forward, hold the old basis for older periods and label the break.
- Reconcile sum-of-quarters to the fiscal-year total and the new segment sum to total revenue; flag any residual rather than forcing it.
- An undisclosed restated figure stays blank, with the assumption noted — never fabricated.

## Task D — Targeted Edits

Requested range only:
- **Unit conversion:** INR crore → million ×10; lakh → million ÷10; $K → $M ÷1000. Rescale values (or wrap formulas with the factor) and update the header's unit label.
- **Re-base a derived row:** rewrite only the base reference across the row.
- **Wrap in IFERROR:** `=IFERROR(<existing formula>, "")`, or `0` where the row feeds a sum.
- **Sign fixes:** apply the sheet's convention consistently; confirm subtotals still add up.
- **Label find-replace:** straight text edit inside the range.

## Output

1. The announce line.
2. **Findings**, grouped by kind (formula integrity, pasted formulas, values vs Daloopa, formatting, signs, drift, units) — location, what's wrong, the fix. Daloopa figures carry citations.
3. **Change list** (fix mode) — or, report-only, the suggested fixes in the same table form, clearly marked as suggestions.
4. **Checks:** which ran, passed, failed, couldn't be built, and the expected value of each affected check after the changes.
5. **Left alone:** anything found but not changed, with why.
6. Optionally (fix mode), the SheetJS file — labelled "Values/formulas only — formatting lost".

Data sourced from Daloopa
"""

# ============================================================================
# 6. SKILLS ADDED 2026-12-10 (investing2 overhaul) — built on the v2 shared blocks
# HTML reports: activism, buyer_universe, call_diff, credit, expert_synthesis, football_field,
#   forensic, lbo, merger_model, read_across, reverse_dcf, screen, sotp
# Valuation/summary prompts also deliver a {TICKER}_{skill}.json file the user can upload to
#   later prompts (football_field, reverse_dcf, sotp, lbo, merger_model, credit, forensic, bom)
# Interactive HTML dashboard: bom   |   Slide pages (HTML, print to PDF): profile
# Markdown file(s) + HTML: thesis_tracker   |   Markdown library: knowledge_base
# ============================================================================


@daloopa_mcp.prompt
def activism(ticker: str) -> str:
    """Activism"""
    return f"""Assess activist vulnerability for {ticker}: performance gaps against peers, the likely activist playbook priced per share, and the defense. Deliver a self-contained HTML report.

This analysis serves two readers with one analysis. A banker preparing a board for a possible campaign needs to know where the company is exposed and how to answer. An investor looking for activist-style ideas needs to know where value is trapped and what unlocking it is worth per share. Both need the gaps between this company and its peers, priced per share.

Share count, the EV bridge, multiples, total shareholder return, net debt, leverage and ROIC are defined in the Valuation Conventions and Metrics Definitions below. Do not restate them. This analysis summarizes several analyses other prompts own (see Skill Map): buybacks and M&A (`/capital-allocation`), sum of the parts (`/sotp`), the debt stack (`/credit`), the peer set (`/comps`). Take those from a reusable uploaded output where one exists and otherwise keep them to the few numbers listed below.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_PEERS_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_1}
{_MD_2}
{_MD_4}
{_MD_7}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}
{_VC_5}
{_VC_7}
{_VC_9}
{_VC_10}
{_VC_12}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Setup, Gate and Feasibility
Run the standard company setup for {ticker}. If the user has uploaded `{ticker}_comps.json`, `{ticker}_capital_allocation.json`, `{ticker}_sotp.json` or `{ticker}_credit.json` (or that prompt's HTML report) for the same `latest_calendar_quarter` and under 30 days old, read it (Valuation Conventions §12) and reuse its figures, saying which file each came from; otherwise compute the compact versions described below.

**Sector gate** (Valuation Conventions §1). For a bank, insurer or other balance-sheet financial, EBITDA margins, ROIC and leverage capacity are not meaningful: run only returns, valuation on P/E and P/TBV, and governance, and say at the top of the report which sections were dropped and why.

**Governance and feasibility, read first.** List the latest proxy statement (DEF 14A) with `discover_company_documents` and read it with `get_document_content` (Metrics Definitions §7). Record, each with its source:
- Controlling holder or dual-class structure
- Board: size, average tenure, directors serving more than 10 years, classified or annual election, combined or separate chair and CEO
- Shareholder rights: special meeting, written consent, supermajority provisions, rights plan
- Pay: CEO pay against shareholder return, last say-on-pay result, the metrics in the incentive plan
- Ownership: insiders, largest holders, any activist already on the register
- The peer group the company names for pay or performance
- CEO start date

If Daloopa does not carry the proxy, write "not sourced" in each of those cells. Do not fill governance facts from memory. A prior campaign, settlement or cooperation agreement is recorded only from an 8-K or a Tier-1 source (see Source Quality).

A controlling holder or dual-class structure makes a campaign largely impractical. If either exists, say so in the bottom line: it caps the rating at low (Step 8).

### 2. Peer Set
Use the `/comps` peer set (`peer_set` in `{ticker}_comps.json`) if a reusable one was uploaded. Otherwise build it by the method in Valuation Conventions §9 (see Peers): five to eight peers from the target's `industry_id` list, with labelled out-of-industry additions. Add any company from the proxy's own peer group that is a genuine competitor: an activist will use the company's chosen peers against it. State the set and the reason for each name. Identify the **best-in-class peer** on operating margin and on ROIC.

### 3. Data Pull
**Target. Display:** LTM, plus multiples at the last 12 quarter-ends. **Pull:** 16 quarters, which covers the multiple history and three-year growth (Metrics Definitions §1). Check for year-to-date cash flows (Metrics Definitions §2).

**Peers. Pull:** the latest four calendar quarters and the four ending three years earlier. Start with `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals`, then pull per peer whatever the common set lacks.

Series for all: revenue, gross profit, SG&A, R&D, operating income, D&A, income tax and pre-tax income, net income, diluted EPS, operating cash flow, capex, total debt including finance leases, cash, marketable securities, total equity, non-controlling interests, preferred stock, shares. For the target add: dividends, repurchases, cash paid for acquisitions, goodwill and impairments, segment revenue and operating income, and the two or three KPIs from the company's row in the KPI Taxonomy that explain its margin.

**Prices.** One batched `get_stock_prices` range covering five years plus a month, for the target and all peers. Take closes at today, each quarter-end needed, and 1, 3 and 5 years ago, using a window around each date (see Stock Price Conventions). Check the window for splits before combining prices with share counts or EPS (Valuation Conventions §5).

Use calendar-period labels in every cross-company table.

### 4. Shareholder Returns
Total shareholder return per Valuation Conventions §5: the ratio of adjusted closes, with no dividend add-back, since the adjusted series already includes dividends.

- TSR over 1, 3 and 5 years for the target and each peer, and the peer median.
- The target's rank in the set and its gap to the peer median in percentage points, per window.
- TSR since the CEO's start date, if that date was sourced in Step 1.
- An index comparison only if a total-return index series is available from a named source (see Market Data). A price-only index is not comparable: leave it out.

Underperformance against peers in all three windows is the strongest single sign that a campaign would gain support.

### 5. Valuation Discount
Multiples per Valuation Conventions §4, including the not-meaningful rules and `n` beside each statistic: EV/EBITDA, EV/Sales, P/E, FCF yield.

- Target against peer median, as a percentage discount or premium, per multiple.
- Target against its own history: EV/EBITDA and P/E at each of the last 12 quarter-ends; current against its own median, with the number of observations.
- Value of closing the gap to the peer median, per share: for an EV multiple, `(peer median − target multiple) × target LTM metric ÷ diluted shares`; for P/E, `(peer median − target P/E) × LTM diluted EPS`.
- Whether the discount is explained by lower growth or margins. Set the target's growth and operating margin beside the peers' and say which it is. Only an unexplained discount counts toward the score.

### 6. Operating Gap and Balance Sheet Capacity
All on an LTM basis, per Metrics Definitions §4.

**Operating gap.** For the target and each peer: gross margin, SG&A and R&D as a percentage of revenue, operating margin, ROIC, three-year revenue growth.
- Margin gap = peer operating margin − target operating margin, against the peer median and against the best-in-class peer, in basis points.
- EBIT opportunity = margin gap × target LTM revenue.
- Value per share = EBIT opportunity × target's current EV/EBIT ÷ diluted shares. Show it at full and at half closure against the peer median. Full closure is rarely achievable: say which structural differences (mix, scale, geography) explain part of the gap.
- Where the gap sits: gross margin, SG&A or R&D. If segment margins are disclosed, check whether one segment accounts for it.

**Balance sheet capacity.**
- The company's net leverage against the peer median.
- Excess capacity = (reference leverage − the company's net leverage) × the company's LTM EBITDA, where reference leverage is the lower of the peer median and the strategic leverage ceiling in Valuation Conventions §10. For a net-cash company also show net cash as a percentage of market cap.
- As a buyback: shares retired = excess capacity ÷ current price; EPS accretion = `(LTM net income − excess capacity × pre-tax cost of debt × (1 − t)) ÷ (diluted shares − shares retired)` against LTM diluted EPS (pre-tax cost of debt and `t` per Valuation Conventions §7).
- Constraints, in one or two lines: cyclicality, rating commitments, pension obligations. Take the debt detail from a reusable uploaded `/credit` output if one exists.

### 7. Capital Allocation and Portfolio
A short summary. The full versions belong to `/capital-allocation` and `/sotp`: reuse their figures if a reusable uploaded output exists, and otherwise report only these:
- **Buybacks:** dollars repurchased over the 16 quarters and the change in period-end shares. Average price paid only from the filing's repurchase table or a reusable uploaded `/capital-allocation` output, never inferred.
- **M&A:** cumulative cash paid for acquisitions over the window against the change in LTM operating income; goodwill impairments taken.
- **Reinvestment:** capex and R&D intensity against peers, beside the ROIC trend. Spending more for lower returns is the activist's argument.
- **Portfolio:** segment revenue, margin and growth. Name any segment whose growth, margin or returns differ sharply from the rest. If there are two or more distinct businesses, state the break-up case in two or three sentences and point to `/sotp`. Do not build a sum of the parts here.
- Assets management itself has called non-core, only where the filings read in Step 1 or the latest 10-K say so.

**Expert calls (optional):** call `get_expert_call_transcripts(company_id)` (see Expert Call Transcripts). Skip if unavailable. Otherwise use former-employee views on cost structure, underinvestment and non-core businesses, labelled as opinion and cited `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 8. Playbook, Defense and Score
**The playbook.** Choose the two to four demands the evidence supports, from: a cost programme to close the margin gap, a leveraged buyback, a sale or spin of a segment, a sale of the company, a halt to M&A, board or management change. For each:
- The argument in one or two sentences, in the terms an activist letter would use.
- The supporting numbers, cited.
- Value per share (calc.), with the assumption that drives it. A sale of the company uses the default control premium in Valuation Conventions §10, labelled.
- **The company's best honest rebuttal**, and whether it holds: structural reasons for the gap, investments under way, actions already announced, the risk in the demand itself.

Per-share values overlap: a cost programme raises the EBITDA a re-rating is applied to. Show a combined figure that avoids double counting, say how overlap was handled, and compare it with the current price. List the pre-emptive steps that would most reduce exposure.

**Vulnerability score.** Score each criterion 0 (not exposed), 1 (partly) or 2 (exposed). The tests for a 2 are default thresholds, labelled as such in the report:

| Criterion | Score 2 when |
|---|---|
| Shareholder return | Below the peer median over 1, 3 and 5 years |
| Valuation | More than a 20% discount to peer median EV/EBITDA, unexplained by growth or margins |
| Margin gap | Operating margin more than 300bps below the peer median |
| ROIC | Below the peer median and declining |
| Balance sheet | Net leverage more than 1.0x below the peer median, or net cash above 10% of market cap |
| Capital allocation | Acquisition spend with impairments or no operating-income growth to show for it |
| Portfolio | A separable segment with a clearly different profile |
| Governance | Long-tenured or classified board, pay out of line with returns, weak say-on-pay |
| Feasibility | No controlling holder or dual class, and rights that allow a contest |

A criterion whose facts are "not sourced" scores 0 and is marked as unscored, and the total is shown out of the points that could be scored. Out of 18: 0-5 low, 6-10 moderate, 11-14 high, 15-18 very high; scale the bands if fewer points were scorable. A controlling holder or dual-class structure caps the rating at low whatever the total. For a financial, score only the criteria that were run.

## Output

Build the HTML report with code where available (otherwise carefully by hand), using the template above and the Report Rules. Keep the report to what drives the score and the playbook. Sections, in order:

1. Title; meta line with the date and the close and its date.
2. **Bottom-line block:** how exposed the company is and the one line of attack that matters; three cited supports (the return gap, the margin gap priced per share, the score); what would change the view. A controlling holder or dual class is stated here.
3. **Vulnerability score:** the criterion table with score and evidence, and the rating.
4. **Shareholder returns:** target, each peer and the peer median over the three windows; the target's rank. Chart 1: sorted horizontal bars of three-year TSR, target in gold.
5. **Valuation discount:** the peer multiples table with medians and `n`; the target's own-history range; value per share of closing the gap.
6. **Operating gap:** the peer margin and ROIC table; the gap-closure table (peer median, best-in-class, half closure). Chart 2: sorted horizontal bars of operating margin, target in gold, peer median marked.
7. **Balance sheet capacity:** leverage against peers, excess capacity, buyback accretion.
8. **Capital allocation and portfolio:** the Step 7 summary, naming the uploaded files of the owning prompts where reused.
9. **Playbook and defense:** one prose table (`class="text"`) with demand, argument, value per share, rebuttal, and whether the rebuttal holds; the combined value with overlap explained; pre-emptive steps. Chart 3: waterfall from the current price through each demand's value, net of overlap, to the combined value.
10. **Governance:** the fact table from Step 1 with a source column, "not sourced" where unavailable.
11. **Data gaps and assumptions:** defaults used, sections dropped by the sector gate, expert-call sources if used.
12. **Next steps**, chosen from the findings (see Skill Map): for example `/sotp` if the playbook includes a break-up, `/buyer-universe` if it includes a sale, `/capital-allocation` for the full buyback and M&A record.

Run the Final Checks before delivering. In addition, verify (in code where available) that each per-share value recomputes from the tabled inputs and that the score total equals the sum of its lines.

Deliver per the Delivery Requirement: the report as an `.html` file/artifact, and in chat only a short confirmation. Then summarize in a few lines: the vulnerability rating, the line of attack that would do the most damage, the value per share an activist could credibly claim, and the defense that holds up best. Take a side. If the margin gap is structural and the company is well run, say the activist case is weak. If the company has trailed its peers for five years and the board has not changed, say it is exposed and the defense is thin.

Data sourced from Daloopa.
"""


@daloopa_mcp.prompt
def buyer_universe(ticker: str) -> str:
    """Buyer Universe"""
    return f"""Build a buyer universe analysis for {ticker}: a potential acquirer screen with capacity to pay, strategic fit, and likelihood tiers. Deliver a self-contained HTML report.

This is the sell-side strategic-alternatives view: who could realistically acquire this company, what each could afford, why they would want it, and what stops them. It names the counterparties that `/precedent-transactions` (what has been paid) and `/lbo` (what a sponsor can pay) leave anonymous.

Share count, the EV bridge, multiples, net debt, leverage, the capacity-to-pay formula, the accretion test and every deal default (premium, fees, minimum cash, leverage ceiling) are defined in the Valuation Conventions and Metrics Definitions below. Do not restate them. Every default is an assumption: show it in the report and let the user's prompt override it. Be candid. If there is no credible buyer, that is the finding.

This is an illustrative analysis: no transaction is implied, and the report's meta line says so.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_PEERS_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_2}
{_MD_4}
{_MD_7}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}
{_VC_5}
{_VC_7}
{_VC_9}
{_VC_10}
{_VC_11}
{_VC_12}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Setup and Sector Gate
Run the standard company setup for {ticker}.

Apply the sector gate (Valuation Conventions §1). If the target is a bank, insurer or other balance-sheet financial, stop and say why: capacity to pay for a financial is a regulatory-capital question, which this analysis does not model. A candidate **buyer** that is a financial stays on the list with its capacity marked "not assessed (financial)".

Check the uploaded files (see Skill Map and Valuation Conventions §12). If the user has uploaded `{ticker}_comps.json` (peer set), `{ticker}_lbo.json` (sponsor case) or `{ticker}_precedent_transactions.json` (premiums paid), or that prompt's HTML report, for the same `latest_calendar_quarter` and under 30 days old, read it and say which figures came from it; otherwise use the fallbacks in the steps below.

### 2. Target Profile and Deal Size
**Display:** LTM plus an 8-quarter trend. **Pull:** 12 quarters. Check for year-to-date cash flows (Metrics Definitions §2).

Pull: revenue, gross profit, operating income, D&A, net income, diluted EPS, operating cash flow, capex, total debt including finance leases, cash, marketable securities, preferred stock, non-controlling interests, period-end basic shares and dilution detail, segment revenue and operating income, geographic revenue, and the three to five KPIs that define the business (KPI Taxonomy).

Compute per the definitions: LTM EBITDA, net debt, the unaffected price (Valuation Conventions §5), diluted market cap, EV, EV/EBITDA and P/E.

**Deal size** at the three control premiums in Valuation Conventions §10: offer price, diluted shares at that price, offer equity value, offer EV. The base premium is the cheque every buyer is measured against.

**Target-side blockers.** List the latest proxy statement with `discover_company_documents` and read its ownership and governance sections; read the change-of-control terms in the 10-K debt footnote (Metrics Definitions §7). Record: controlling holder, dual-class structure, rights plan, required regulatory approvals. If Daloopa does not carry the proxy, write "not sourced" for those items. Do not fill them from memory. A controlling holder or dual-class structure changes the whole analysis: put it at the top of the report.

### 3. Identify Strategic Buyers
Build the long list from four directions, recording the evidence for each name:

**a. Competitors.** The `/comps` peer set (`peer_set` in `{ticker}_comps.json`) if a reusable one was uploaded; otherwise `discover_companies(industry_id=...)` for the target's industry (Valuation Conventions §9). Add the competitors the target names in Item 1 of its latest 10-K, read once.

**b. Adjacent players.** Companies selling other products to the same customers, or the same products where the target is strong and they are weak. Use segment and geographic data, and an uploaded industry knowledge-base file for {ticker}, if any.

**c. Vertical integrators.** Major customers and suppliers named in the Item 1 and concentration disclosures already read. Reuse an uploaded `{ticker}_supply_chain.json` or supply-chain report covering the same quarter, or an uploaded supply-chain knowledge-base file, if either exists.

**d. Reported interest.** Only from the target's own filings and press releases, or from one or two specific Tier-1 press searches about an approach to this company (see Source Quality). Attribute each item to publication and date. If nothing citable is found, say so and move on.

Label any name added from outside the Daloopa industry list as an out-of-industry addition, with the reason.

**Cut to the short list: at most 8 buyers.** Keep those where the offer EV is no more than about 60% of the buyer's own EV (skill default), or where a Tier-1 source reports actual interest. A larger combination is a merger of equals: list it separately and do not run capacity on it. Prefer buyers with Daloopa coverage. A buyer Daloopa does not cover stays on the list only with figures from its own filings or Tier-1 press, attributed, and its capacity marked "limited data".

### 4. Buyer Financials
For each short-listed buyer, one lookup per ticker, then pull the latest four calendar quarters. Start with `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals` for the common set, then pull per buyer whatever that set lacks (debt, cash, marketable securities, D&A, interest): revenue, operating income, D&A, net income, diluted EPS, shares, operating cash flow, capex, dividends, repurchases, cash paid for acquisitions, goodwill, total debt, cash and securities, interest expense and income, segment revenue.

One batched `get_stock_prices` call for all buyers. Compute market cap, EV, net debt, leverage, P/E and EV/EBITDA per the definitions. Use calendar-period labels, since this is a cross-company comparison. For a buyer reporting in another currency, compare ratios only, or convert at a stated rate and date.

**One document per buyer.** Read the liquidity and capital-allocation discussion of each buyer's latest 10-K, or its latest earnings call transcript if that is where management discusses capital priorities. Take from it: the stated leverage target or rating commitment, M&A appetite and criteria, and any priority that competes with a deal (deleveraging, buybacks). Do not run a search battery per buyer. If a buyer's document does not address a point, write "not stated".

### 5. Capacity to Pay
For each buyer, apply the formula in Valuation Conventions §11, with the minimum-cash condition:
- **Leverage ceiling:** the buyer's stated target from the Step 4 document, cited; otherwise the default strategic ceiling. Say which.
- **Maximum cash consideration**, and its coverage of the offer equity value at the base premium: "can fund all-cash", "needs X% stock", or "cannot fund".
- **Pro forma net leverage** at close for an all-cash deal, and for the least-stock mix that stays within the ceiling.
- **Stock route:** new shares for an all-stock deal = offer equity value ÷ buyer price; target holders' pro forma ownership. Flag issuance above about 20% of the buyer's shares, which typically requires a buyer shareholder vote.
- **Relative size:** offer EV ÷ buyer EV.

Buyer cash is counted once, inside net debt. Do not add "excess cash" to the result.

### 6. Accretion Screen
At the base premium, with the least-dilutive feasible mix from Step 5, excluding synergies:
- The **accretion test** inequality in Valuation Conventions §10, both sides shown as percentages.
- Pro forma EPS = `(buyer LTM net income + target LTM net income − after-tax interest on new debt − after-tax interest foregone on cash used) ÷ (buyer shares + new shares)`, with new debt at the buyer's LTM cost of debt. Accretion or dilution in percent.
- **Breakeven synergies:** the pre-tax synergies at which dilution is zero, in dollars and as a percentage of the target's operating expenses.

This is a screen with no purchase accounting. Point to `/merger-model {{BUYER}} {ticker}` for the full build on the top-tier names.

### 7. Strategic Fit and Impediments
For each buyer, argue from data, not adjectives:
- **Fit:** the specific segment, product, geography or KPI overlap or gap, with the cited figures ("adds $X.Xbn of recurring revenue to a mix that is 85% transactional").
- **Deal history:** cash paid for acquisitions over the pulled window and the change in goodwill, from the fundamentals. Largest deal done relative to this one, where the Step 4 document says.
- **Stated priorities:** from the Step 4 document. A buyer that has told investors it is deleveraging or prioritizing buybacks is a weaker candidate: quote and cite it.
- **Impediments:** overlap in the same segments (antitrust), with any prior challenged deal in the sector only from a Tier-1 source; foreign-investment or sector regulatory review; leverage from Step 5; a pending large deal; the target-side blockers from Step 2.

**Expert calls (optional):** call `get_expert_call_transcripts(company_id)` for the target (see Expert Call Transcripts). Skip if unavailable. Otherwise use insider views on competitive overlap and on which rivals would value the target's assets, labelled as opinion and cited `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 8. Financial Buyer Assessment
If the user has uploaded `{ticker}_lbo.json` (or the LBO HTML report) for the same `latest_calendar_quarter` and under 30 days old, read from it: the floor price range, base net IRR, total leverage, the binding test and the sponsor equity required. Do not recompute.

Otherwise run a compact check on exactly the `/lbo` basis, using the deal defaults in Valuation Conventions §10:
- Purchase price at the base premium: offer price × diluted shares at the offer price, run through the EV bridge to entry EV.
- New debt at the total leverage limit, reduced until the three leverage tests pass (senior term loan at risk-free + 3.50%, junior at risk-free + 6.00%, as labelled skill defaults; risk-free rate per Valuation Conventions §7).
- Uses = equity purchase price + existing debt refinanced (with call premium) + preferred redeemed + fees + minimum cash; sources = new debt + all existing cash and securities + sponsor equity. Sponsor equity is the balancing item.
- EBITDA grown at the trailing two-year rate, capped at 8% (skill default), with free cash flow (EBITDA − capex − ΔNWC − cash taxes − cash interest) repaying debt.
- Exit in year 5 at the **unaffected trading multiple, held fixed**; exit equity = exit EV − non-controlling interests − exit net debt.
- Returns net of the management pool: pool = 10% × max(0, exit equity − sponsor equity); MOIC = (exit equity − pool) ÷ sponsor equity; IRR = `MOIC^(1 ÷ 5) − 1`.

Report the approximate net IRR at the base premium and the highest premium that still returns 20%. Label it a compact check and point to `/lbo`.

Conclude: **sponsor-feasible / feasible only as a consortium or with a strategic partner / not feasible**, from the equity required, cash conversion and cyclicality. Describe the buyer type (large buyout funds, sector specialists, infrastructure capital). Do not name private equity firms unless a Tier-1 source ties them to this company, and then cite it.

### 9. Rank the Universe
Assign each buyer a tier with a one-paragraph justification:
- **Tier 1, most likely:** clear logic in the data, can fund the base premium within its ceiling, no disqualifying overlap, and stated intent or history consistent with a deal this size.
- **Tier 2, plausible:** logic and capacity exist, with one material impediment.
- **Tier 3, long shot:** logic on paper; two or more impediments, or the deal would transform the buyer.

State how many buyers could credibly appear in a process. If Tier 1 is empty, say so directly and say what it implies: any takeout premium in the stock is not supported by an identifiable buyer. Give the most likely alternative to a sale (status quo, divestiture, leveraged recapitalization) in two or three sentences.

## Output

Build the HTML report with code where available (otherwise carefully by hand), using the template above and the Report Rules. It is a static page: no JavaScript. Show tiers as text in a column, not as custom badges. Sections, in order:

1. Title; meta line with the date, the close and its date, and "Illustrative analysis: no transaction is implied".
2. **Bottom-line block:** whether this is a realistic takeout candidate and who the most likely buyer is, or that there is no credible buyer; three cited supports; what would change the view.
3. **Target profile and deal size:** LTM figures, market values and multiples; offer equity value and EV at the three premiums; target-side blockers.
4. **Buyer universe overview** (wide table, one row per buyer, sorted by tier): type, tier, market cap, offer EV ÷ buyer EV, maximum cash consideration, pro forma leverage all-cash, all-stock ownership given up, accretion excluding synergies, key impediment.
5. **Capacity to pay:** per buyer, the ceiling and its source, net debt, maximum cash consideration, coverage, shares to issue. Chart 1: sorted horizontal bars of maximum cash consideration by buyer, with a vertical line at the offer equity value at the base premium.
6. **Accretion screen:** both sides of the accretion test, accretion percent, breakeven synergies. Chart 2: sorted horizontal bars of accretion or dilution by buyer, green and crimson by sign.
7. **Buyer profiles:** one sub-section per buyer with fit, deal history, stated priorities and impediments, as a prose table (`class="text"`) or short paragraphs.
8. **Financial sponsors:** the figures read or computed in Step 8, and the feasibility verdict.
9. **Process read:** competitive tension, alternatives, what would change the ranking.
10. **Sources and gaps:** documents read per buyer, web sources with publication and date, uploaded files used, items marked "not sourced" or "not stated".
11. **Next steps**, chosen from the findings (see Skill Map): for example `/merger-model {{BUYER}} {ticker}` on the Tier 1 names, `/lbo` for the full sponsor case, `/precedent-transactions` for what has been paid.

Run the Final Checks before delivering. In addition, verify (in code where available) that each buyer's maximum cash consideration recomputes from the tabled inputs.

Deliver per the Delivery Requirement: the report as an `.html` file/artifact, and in chat only a short confirmation. Then highlight in a few lines: the Tier 1 buyers and the strongest reason for each, whether any of them can fund an all-cash bid at the base premium, whether a sponsor bid is feasible, the biggest impediment across the universe, and your honest view of whether this is a realistic takeout candidate.

Data sourced from Daloopa.
"""


@daloopa_mcp.prompt
def call_diff(ticker: str) -> str:
    """Call Diff"""
    return f"""\
Build a quarter-over-quarter diff of management's language and disclosures for {ticker}, cross-checked against the reported numbers.

What management stops saying is often more informative than what it says. This analysis reads the latest quarter's earnings call and results release in full, reads the prior quarter's the same way, and reports what changed: metrics dropped or introduced, definitions changed, guidance wording, tone, what analysts pressed on, and what went unanswered. Every change is then checked against the reported numbers. It owns this comparison (see Skill Map).

**Default: the latest quarter against the prior quarter.** If the user asks for a longer view ("4 quarters", "trend"), read four quarters and add the trend table in Step 5.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_1}
{_MD_2}
{_EM_1}
{_EM_5}
{_EM_6}
{_EM_7}
{_EM_8}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Setup
Run the standard company setup, then the ingestion gate in Earnings Methods §1. Define **Q0** = the latest reported quarter and **Q-1** = the one before (and Q-2, Q-3 in four-quarter mode). Use fiscal labels in the report and calendar quarters in tool calls.

### 2. Read the Documents
This analysis works from full documents, as Earnings Methods §7 requires for its conclusions. For each quarter compared:
1. List the quarter's documents with `discover_company_documents`.
2. Read the earnings call transcript end to end with `get_document_content` (the non-internal version where two exist): prepared remarks and Q&A.
3. Read the results press release in full. Read the MD&A of the 10-Q or 10-K only for a specific point the release leaves open (a definition, a one-time item).

Compare like with like: call with call, release with release. Record which documents were read for each quarter.

**If a transcript is missing for either quarter**, say so at the top of the report, drop the tone and Q&A sections (Steps 5 and 6), and build the rest from the releases. Searches are a fallback only, within the cap in Earnings Methods §7, for one purpose: checking whether a specific phrase or metric appeared in an earlier quarter. Absence from search results is never evidence that something was dropped.

While reading, keep a running list of every candidate change with the passage and its citation. Steps 3 to 6 classify that list; they are not separate passes over the documents.

### 3. Pull the Numbers
**Display:** 8 quarters. **Pull:** 12 quarters ending at Q0 (Metrics Definitions §1).
- Revenue, gross margin, operating margin, net income, diluted EPS, operating cash flow and capex (check for year-to-date reporting, Metrics Definitions §2)
- Segment and geographic revenue
- Every operating KPI the company reports (KPI Taxonomy; a knowledge-base KPI series map the user uploaded, if any), discovered without a period filter
- GAAP and non-GAAP operating income and EPS where both exist; stock-based compensation; restructuring and other excluded items
- Guidance series given in each quarter compared
- Receivables, inventory and deferred revenue

**Disclosure continuity from the data.** For each KPI series, note the last quarter with a value. A series with values through Q-1 and none in Q0 is a candidate dropped disclosure; one whose first value is Q0 is a candidate new disclosure. Confirm each against the documents read in Step 2 before reporting it: a missing value can be a data timing gap, so say which it is.

### 4. Disclosure and Guidance Changes
Classify each change in what was disclosed:

- **Dropped**: a metric, segment or data cut given in Q-1 and absent from Q0. Give when it was last reported, its last four values, and whether management explained the removal. A metric dropped while deteriorating is a red flag: say so.
- **New**: introduced in Q0. Say what it replaces or sits beside, and whether it is more or less flattering than what it displaces.
- **Redefined**: a KPI or non-GAAP measure whose definition, scope or calculation changed (a new exclusion, a changed threshold, a resegmentation, recast prior periods). State the old and new definition and, where the data allows, the size of the difference.
- **Reframed**: the same metric with different emphasis: moved from headline to footnote or back, switched from year-over-year to sequential, to constant currency, or to "excluding" a troubled line.

Then set the guidance statements from the two quarters side by side:
- **Numeric**: a guide for the same target period raised, cut, narrowed or widened (definitions in Earnings Methods §5, 5.2)
- **Form**: a point became a range, a quarterly guide became annual-only, a metric left guidance, guidance withdrawn or introduced
- **Wording**: qualifiers added or removed around the same number ("we expect" to "we are targeting", "at least" to "approximately", a new condition, a newly back-half-weighted year)

A reiterated number with weaker wording is a soft cut. Where a full-year guide exists, compute the implied remainder per Earnings Methods §6 and state the result in one line: a maintained full-year guide after a strong quarter is an implied cut to the rest of the year.

### 5. Tone and Hedging
Topic by topic (demand, pricing, margins, macro, competition, capital allocation), say how the language moved between Q-1 and Q0: more confident, unchanged, or more cautious, with one short quote from each quarter as evidence.

Things to look for: hedging words that appeared ("visibility", "prudent", "choppy", "elongated"); confident words that disappeared ("accelerating", "record"); blame moved to external factors; a pivot from results to long-term vision; "efficiency" and "discipline" where growth used to lead.

Describe emphasis qualitatively. Do not report word or mention counts (Earnings Methods §7).

In four-quarter mode, add a trend table: one row per topic, one column per quarter, a one-word rating in each cell.

### 6. Q&A
From the Q&A of both calls:
- **What analysts pressed on**: the four to six topics that drew the most questions or follow-ups in Q0, and how that list differs from Q-1. A topic that newly dominates is where the worry is.
- **Unanswered questions**: where management answered a different question, declined to quantify something it used to quantify, or deferred to a later event. For each: what was asked, what was said instead, and the reported number the question was really about.
- **Unprompted disclosures**: what management volunteered, which is often pre-emptive framing of a known weak spot.

**Expert calls (optional)**, per Earnings Methods §8 and Expert Call Transcripts (skip if unavailable): use them only as a third check on topics where management's language shifted, labelled as opinion and cited `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 7. Talk Versus Data
This is the core of the analysis. For every material change from Steps 4 to 6, take the corresponding numbers from Step 3 and assign a verdict:

| Verdict | Meaning |
|---|---|
| **Consistent** | The language change matches the direction of the data |
| **Talk ahead of data** | Language improved and the numbers have not: promotional, or a leading indicator. Say which is more likely |
| **Data ahead of talk** | Numbers moved and management did not acknowledge it: conservatism if positive, avoidance if negative |
| **Contradicted** | Language and data point in opposite directions |
| **Unverifiable** | No reported series tests the claim. Say what disclosure would be needed |

Typical checks: "strong demand" against bookings, backlog, RPO or deferred revenue growth; "pricing discipline" against ASP and gross margin; "efficiency" against opex as a share of revenue and SBC; a dropped KPI against its last four values; a new non-GAAP exclusion against the size of the item and the GAAP to non-GAAP gap; a "timing" explanation against receivables and whether the same explanation was used last quarter; softer guidance wording against the implied remainder.

**Do not manufacture findings.** Routine boilerplate edits are noise. If the quarter's language is essentially unchanged, say that plainly and keep the report short.

## Output

Produce one self-contained HTML report (see HTML Report Output), with `<meta name="daloopa-quarter" content="{{Q0 as YYYYQn}}">` in the `<head>`, using the template's `<style>` block. Suggested file name: `{ticker}_call_diff_{{Q0 as YYYYQn}}.html`. Tables whose cells hold sentences take `class="text"`.

Contents, in order:
1. Title "{{Company}} ({ticker}) — Call Diff: {{fiscal Q0}} vs {{fiscal Q-1}}", the meta line, and one line listing the documents read in full for each quarter, with any gap.
2. **Bottom-line block.** The call says whether management became more candid or more evasive, and whether the talk is ahead of, behind or in line with the data. The three supports are the three changes that matter most, each with its cited number. Then what would change the view.
3. **Change log**: one table of every material change. Columns: change, type (Dropped / New / Redefined / Reframed / Guidance / Tone / Unanswered), Q-1, Q0, the data check, verdict. This is the main exhibit; the sections below it give detail only for changes that need it.
4. **Disclosure changes**: dropped metrics with their last four values (if a KPI was dropped, a chart of its last 8 reported values ending where it disappeared); new metrics; redefinitions with old and new definition and effect.
5. **Guidance language**: item, Q-1 wording or range, Q0 wording or range, change, and the implied-remainder line.
6. **Tone and hedging** table (with the four-quarter trend table in that mode) and **Q&A** tables. Omitted, with the reason stated, when a transcript was not available.
7. **Talk versus data**: for each contradicted or talk-ahead-of-data item, the metric over 8 quarters, cited, and at most two charts (bars for the level, line for the growth rate, annotated at the quarter the language changed).
8. Expert views, only if calls were available.
9. **What to ask or watch next quarter**: the specific questions and KPIs that would resolve the open items.
10. **Next steps** (see Skill Map), for example `/guidance-tracker` for the full guidance record, `/forensic` if a non-GAAP definition changed, `/expert-synthesis` to test a contradicted claim.
11. Footer.

Quote sparingly: at most one short quote per quarter per change, only where the exact wording is the evidence. Every quote and paraphrase carries the citation the document tool returned.

Run the Final Checks in the Report Rules before delivering.

Deliver the report as a downloadable `.html` file artifact per the Delivery Requirement (no raw HTML in chat). In the short chat confirmation, give the verdict: the three changes that matter most, any disclosure dropped while deteriorating, any redefinition that flatters results, and every contradicted item.
"""


@daloopa_mcp.prompt
def credit(ticker: str) -> str:
    """Credit"""
    return f"""Perform a credit and capital-structure analysis for {ticker}: debt stack, maturity wall, leverage, coverage and refinancing risk, delivered as a self-contained HTML report plus a summary JSON file.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

The definitions below (EBITDA, net debt, leverage, interest coverage, levered FCF, Altman Z, pull windows, year-to-date cash flows, filing sections, sector applicability, market cap, the EV bridge, tax rate, share count for convertibles, the summary JSON file) are authoritative. This prompt does not restate formulas.

{_MD_1}
{_MD_2}
{_MD_4}
{_MD_6}
{_MD_7}
{_MD_8}
{_VC_2}
{_VC_3}
{_VC_7}
{_VC_12}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

The questions this report answers: what does the company owe, at what cost, and when is it due? Can it pay from cash it generates, or does it depend on open markets? How much EBITDA can it lose before leverage, coverage or covenants become a problem? `/capital-allocation` covers buybacks, dividends and reinvestment; this analysis covers the debt side and what it means for the equity.

### 1. Setup and Sector Gate
Run the standard company setup (see Standard Company Setup), including the latest close.

**Sector gate** (Metrics Definitions §8):
- **Banks, insurers, brokers and specialty finance**: debt is the raw material of the business, so the debt stack, maturity wall, leverage and coverage are not meaningful. **Stop**, and tell the user that this analysis does not apply, naming what a credit view of such a company rests on instead (regulatory capital ratios, funding mix and deposit stability, reserve coverage, liquidity ratios).
- **Industrial with a captive finance arm**: run the analysis on the industrial business. Exclude finance-arm debt and finance receivables where the company discloses the split, show the finance arm's debt and receivables as a separate memo table, and state the split at the top of the report. If the split is not disclosed, say so and treat consolidated leverage as overstated.
- **REITs**: use debt ÷ EBITDAre and fixed-charge coverage as reported, and say so.

### 2. Data Pull
**Display window: 8 quarter-ends. Pull window: 11 quarters**, which gives LTM figures at every displayed quarter-end (Metrics Definitions §1). Process with code where available (otherwise carefully by hand).

- **Debt**: short-term debt and current portion, long-term debt, finance leases, convertible debt, commercial paper
- **Leases**: operating lease liabilities and operating lease cost (for the lease-adjusted view)
- **Liquidity**: cash and equivalents, short- and long-term marketable securities, restricted cash
- **Earnings and interest**: operating income, D&A, company-reported adjusted EBITDA if any, interest expense, interest income, pre-tax income, income tax
- **Cash flow**: operating cash flow, capex, dividends paid, repurchases, debt issued and repaid, cash interest and cash taxes paid
- **Other claims**: pension deficit, preferred stock, non-controlling interests
- **Balance sheet, for Altman**: total assets, total liabilities, current assets and liabilities, retained earnings, book equity

Run the year-to-date check on every cash-flow item before any calculation (Metrics Definitions §2). EBITDA, net debt, leverage, coverage and levered FCF follow Metrics Definitions §4. Use calculated EBITDA as the base for every ratio; show company-adjusted EBITDA and the leverage it implies as a separate, labelled row.

**Rates**: a 10-year government yield and the current short-term reference rate, with source and date (see Market Data). If neither is available, use the stated default and label it.

### 3. Debt Stack: Read the Footnote
Read the debt footnote and the liquidity and capital resources section of the latest 10-K, then the same sections of the latest 10-Q for changes since (Metrics Definitions §7). Read the market-risk section (Item 7A) for the company's own rate sensitivity. Do not assemble the stack from keyword searches. If section boundaries are unusable, fall back to the search budget and say so.

Build one row per instrument: name, face amount outstanding, coupon or spread, fixed or floating, maturity date, secured or unsecured, seniority, issuer entity if disclosed, and call or conversion terms where material. For the revolver: commitment, drawn amount, letters of credit, undrawn availability and its own maturity. Record financial covenants as written, with any scheduled step-downs, and any disclosed ratings.

**Reconcile** the sum of the instruments to reported total debt. Show the difference and its explanation (discounts, issuance costs, hedge adjustments, leases). If more than 5% of total debt is unexplained, say so in the report.

**Expert calls (optional)**: see Expert Call Transcripts, for views on customer payment behavior, supplier terms tightening or asset sale plans. Label as opinion and cite.

### 4. Maturity Wall Against Liquidity
- **Principal due by year**: the remainder of the current fiscal year, each of the next five, and thereafter. The schedule must sum to the debt stack.
- **Liquidity** at the latest quarter-end = cash + marketable securities + undrawn revolver availability, excluding restricted cash. A revolver that matures before the notes do is not durable liquidity: say when it expires.
- **Refinancing gap** for each year = cumulative maturities − (liquidity + cumulative LTM levered FCF after dividends at the current rate). A positive gap is debt that must be refinanced in the market.
- **Runway**: the first year the gap turns positive, and the share of total debt maturing within 12, 24 and 36 months. If LTM FCF is negative, show months of liquidity at the LTM burn rate.

### 5. Leverage and Coverage
At each of the 8 quarter-ends, per Metrics Definitions §4: total debt, net debt, LTM EBITDA, gross and net leverage, interest coverage and its two labelled secondary versions, LTM levered FCF ÷ total debt, and average cost of debt (Valuation Conventions §7).

Also show, as labelled variants:
- **Lease-adjusted leverage** = `(total debt + operating lease liabilities) ÷ (LTM EBITDA + LTM operating lease cost)`
- **Leverage on company-adjusted EBITDA**. Flag when it differs from calculated leverage by more than 0.5x.
- **Leverage including other claims** (pension deficit, preferred) where material.
- **Equity cushion**: total debt ÷ EV (Valuation Conventions §3).

Say what moved leverage: EBITDA, the debt balance, or both. Leverage that fell only because EBITDA peaked is not deleveraging.

### 6. Covenant Headroom
Only if financial covenants are disclosed. For each: the test as written with its citation; the current level on the closest available approximation, stating that covenant EBITDA is defined in the credit agreement and carries add-backs that cannot be fully replicated; and headroom as the EBITDA decline that would trip the test at the current debt balance (for a maximum-leverage test, `1 − current leverage ÷ covenant maximum`).

If no maintenance covenants are disclosed, say so in one line and skip the table. Never invent a threshold.

### 7. Rate and Refinancing Sensitivity
- **Floating-rate exposure**: floating debt as a share of the total, net of disclosed swaps. Annual interest change at ±100bps and ±200bps, in dollars and as a share of LTM pre-tax income and LTM levered FCF. Show the company's own disclosed sensitivity beside it.
- **Refinancing at current rates**: for each instrument maturing within 36 months, new coupon = the government yield of matching tenor (the 10-year as a labelled proxy) + a credit spread. Take the spread from the company's own most recent issuance or a sourced index level for its rating; if neither is available, show three spreads (150 / 300 / 500bps, labelled assumptions) rather than one guess. Incremental annual interest = face × (new coupon − existing coupon); show the total and pro forma coverage.

**Ratings**: report a rating and outlook, and any published upgrade or downgrade thresholds, only when they come from a filing, a company release or the agency itself, with source and date. Otherwise write "ratings not sourced". Never infer a rating from ratios.

### 8. Downside Case
Stress LTM EBITDA by −20% and −30% with debt held constant and FCF reduced by the EBITDA decline net of tax at the rate from Valuation Conventions §7. Add a third case at the largest peak-to-trough LTM EBITDA decline in the data pulled (extend the pull with annual periods to capture a prior downturn where one exists); if the business has fallen 40% before, −30% is not conservative. For each case: gross and net leverage, interest coverage, covenant status where covenants exist, FCF after interest, and the change in the first refinancing-gap year.

### 9. Distress Classification
Classify on the worst of the tests below. These thresholds are **defaults of this analysis**, stated in the report, and apply to non-financial companies:

| Class | Net leverage | Interest coverage | First refinancing gap | Covenant headroom (if any) |
|---|---|---|---|---|
| Negligible | Net cash, or below 1.0x | Above 10x | None within 5 years | n/a |
| Low | 1.0x to 2.5x | 6x to 10x | Beyond 36 months | Above 40% |
| Moderate | 2.5x to 4.0x | 3x to 6x | 24 to 36 months | 25% to 40% |
| Elevated | 4.0x to 6.0x | 1.5x to 3x | 12 to 24 months | 10% to 25% |
| High | Above 6.0x, or LTM EBITDA ≤ 0 | Below 1.5x | Within 12 months, or under 12 months of liquidity at the current burn | Below 10% |

Show which test set the class, and how the class changes in each downside case. Then compute the **Altman Z-Score**, choosing the variant by company type as in Metrics Definitions §6, with every input shown. Report it beside the classification as a cross-check; where the two disagree, say why.

Name the **trigger and its date**: the specific maturity, covenant step-down or rating threshold that would turn the classification into an event.

### 10. Equity Implications
- **Capital return capacity**: debt the company could add, or must retire, to reach its stated leverage target (or the top of its current class), and whether buybacks and dividends are covered by FCF or by borrowing. If the user has uploaded `{ticker}_capital_allocation.json` (or the `/capital-allocation` HTML report) for the same `latest_calendar_quarter` and under 30 days old, take the return history from it and say so (see Skill Map); otherwise use the LTM figures pulled here.
- **Earnings drag**: EPS effect of the refinancing step-up = incremental interest × (1 − t) ÷ diluted shares.
- **Dilution**: convertibles (conversion price against the current price, shares issuable, treated per Valuation Conventions §2), and whether closing a refinancing gap would need equity.

## Output

One complete, self-contained HTML report built from the template above (generate the tables and chart geometry with code where available, otherwise carefully by hand), plus a summary JSON file.

**Charts** (inline SVG; each plots only values shown in a table):
1. **Maturity wall**: principal maturing by year as bars, with a horizontal line at current liquidity.
2. **Leverage trend**: net debt at the 8 quarter-ends as bars with net leverage as a line on a labelled second axis, and the covenant maximum as a reference line where one is disclosed.

**Sections, in order:**
1. Title "{{Company}} ({ticker}) — Credit and Capital Structure", meta line, **bottom-line block**: is the balance sheet a problem for the equity, and by when; the distress class and its trigger date; three cited numbers (typically net leverage, coverage, the first refinancing-gap year); what would change the view. This is the only summary.
2. **Snapshot**: total and net debt, gross and net leverage, coverage, liquidity, share of debt maturing within 24 months, floating-rate share, distress class and the test that set it. State the basis (consolidated, or industrial ex-finance).
3. **Debt Stack**: the instrument table with document citations and the reconciliation row.
4. **Maturity Wall Against Liquidity**: the year-by-year table and chart 1.
5. **Leverage and Coverage**: the 8-quarter-end table with the labelled variants, and chart 2.
6. **Covenant Headroom**: the table, or the one-line statement.
7. **Rate and Refinancing Sensitivity**, including ratings.
8. **Downside Case**: the stress table, with the class in each case.
9. **Distress Classification**: the threshold table with the company's reading on each test, and the Altman inputs and score.
10. **Equity Implications**, with expert views if available.
11. **Data Gaps and Assumptions**: instruments not reconciled, covenant definitions approximated, spreads and rates assumed.
12. **Next steps** (see Skill Map): for example `/capital-allocation` if returns are debt-funded, `/forensic` if leverage only works on adjusted EBITDA, `/lbo` if the balance sheet is under-levered. Then the footer.

Commentary blocks only where a table or chart supports the call. Citations, firm attribution and the reuse rule follow Citation Requirements, Firm Attribution and Skill Map.

**Summary JSON file.** Also deliver `{ticker}_credit.json` as a second downloadable file artifact, on the non-valuation pattern of Valuation Conventions §12 (`skill` = "credit", `ticker`, `generated`, `latest_calendar_quarter`), with total and net debt, LTM EBITDA, gross and net leverage, coverage, liquidity, the maturity schedule, the first refinancing-gap year and the distress class. It must be valid JSON.

**Run the Final Checks in Report Rules before delivering.** In addition: the instruments reconcile to reported total debt with the stated difference; the maturity schedule sums to the same total; every threshold shown is labelled a default.

Deliver per the Delivery Requirement: the report as a downloadable `.html` file artifact (rendered where the client supports it) and `{ticker}_credit.json` as a second downloadable file, never raw HTML or JSON source in chat. In the short chat confirmation, link both files and summarize in a few sentences: leverage and its direction, the year the company first needs the market, how much EBITDA it can lose before something breaks, and what that means for the equity. If the balance sheet is fine, say so and spend the words on what would change that. If buybacks are debt-funded into a maturity wall, or leverage is comfortable only on adjusted EBITDA, say so plainly.
"""


@daloopa_mcp.prompt
def expert_synthesis(ticker: str) -> str:
    """Expert Synthesis"""
    return f"""\
Build an expert call synthesis for {ticker}: expert call transcripts triangulated against management commentary and reported numbers.

This analysis turns a company's expert calls (interviews with former employees, suppliers, customers and industry insiders) into a structured view: the themes experts raise, where they agree and where they split, how much weight each voice deserves, and how their views compare with what management says and what the reported numbers show.

**Expert views are opinion, not fact.** They are never reported figures and never inputs to a calculation. Their value is as a third source to test management's narrative against. The usage and citation rules in Expert Call Transcripts apply to every line of the report.

**Two stated exceptions to the shared defaults**, because expert calls are this analysis's entire input:
1. **It stops without them** (Step 2). This overrides the "Never block on it" rule in Expert Call Transcripts: every other analysis treats expert calls as optional, but this one cannot run without them.
2. **It reads more calls in full** than the two-or-three default in Expert Call Transcripts ("Depth"), by the reading plan in Step 3.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_1}
{_EM_7}
{_EM_8}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Company Setup
Run the standard company setup.

### 2. Pull Expert Calls (required — this analysis STOPS without them)
Call `get_expert_call_transcripts(company_id)` once.

- If the tool is not in your tool list, the call errors, or it returns a message string instead of a list: tell the user that the Expert Synthesis analysis requires the firm-gated expert call feature, relay the reason returned if there was one, suggest `/call-diff` or `/bull-bear` as alternatives that do not need it, and **stop**. Do not retry. Do not substitute web search, filings or general knowledge for expert calls. Do not produce a report.
- If calls are returned, the result will be large (see Working with the Tools). Process it with code where available (otherwise carefully by hand): extract `summary`, `url`, `call_tone`, `interviewed_affiliation`, `call_date` and the length of `content` for every call into an inventory, and assign each a short ID (E1, E2, …), newest first.

### 3. Reading Plan
Decide which calls are read in full, before reading any:

| Calls returned | Read in full |
|---|---|
| 12 or fewer | All of them |
| More than 12 | The 12 that matter most: every call dated within the last 6 months first, then the remainder chosen to cover the vantage points and themes not yet represented, most recent first. The rest are used from `summary` only. |

The cap of 12 is a default; the user may raise it. A call used from its summary alone is marked "summary only" wherever it is cited, and cannot be the sole support for a theme's verdict.

**State in the report**: calls returned, calls read in full, calls used from summary only. Never present a summary as if the transcript had been read.

**Thin coverage.** With one or two calls, say prominently that the synthesis rests on very few voices, skip Step 6, and present individual call readouts with triangulation.

### 4. Call Inventory and Credibility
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

### 5. Theme Extraction
Group what experts say into themes. Cover whichever of these the calls address, plus anything specific to the company: demand and end-market health; pricing and discounting; competitive position; product and technology; customer behavior; supply chain and cost; margins and unit economics; management, culture and execution; risks experts raise that are not on management's own list.

For each theme record: which calls address it (by ID), the direction of each view for the company (positive / negative / neutral), the specific claims, and `call_tone`. Paraphrase. Quote only where the exact wording matters, briefly.

### 6. Consensus and Dissent
For each theme addressed by three or more calls:
- **Consensus:** where most experts agree, how many, and from which vantage points. Agreement across different vantage points (a former employee, a customer and a supplier) is far stronger than agreement among three former colleagues.
- **Dissent:** each side, who holds it, and their credibility. Then explain the split where possible: different periods (favor the most recent `call_date`), different products or regions, different vantage points, or real disagreement.
- **Shift over time:** if the calls span more than about six months, did the view change between older and newer calls?
- **Outliers:** a single well-placed dissenter is reported with their credibility, not averaged away.

A theme addressed by one or two calls is **single-source**: report it with that label and never call it consensus.

### 7. Management Commentary
Read the latest earnings call transcript in full by the method in Earnings Methods §7, and record management's position on each theme, with the document citation. Then use the capped fallback searches in that section for the specific products, programs, competitors or claims that experts raised and the latest transcript does not address, including in earlier quarters where an expert's claim is dated. Say which documents were read in full.

Where management has said nothing on a theme, write "management has not addressed this" rather than inferring a position.

### 8. Reported Numbers
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from `latest_calendar_quarter` (Metrics Definitions §1).
- Pull only the series that can confirm or refute an expert theme, chosen with the KPI Taxonomy and, if the user uploaded a knowledge-base KPI series map, that map: revenue and the relevant segment lines, gross and operating margin, and the demand, pricing, customer-health, cost or headcount series that match the themes actually raised.
- Compute year-over-year growth and margin changes, labelled "(calc.)".

### 9. Triangulation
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
- "Experts lead the data" is where this analysis is most useful and where it is easiest to be wrong. State what would falsify each such hypothesis.

**Checkable claims (optional section).** Include it only if at least one expert made a dated, specific, directional claim about something a reported series measures (for example "orders will fall next quarter", in a call dated before that quarter was reported). For each such claim, show what the series did in the quarters after `call_date`. Do not force a verdict onto general commentary: most expert statements are not checkable, and if none are, omit the section.

## Output

Produce one self-contained HTML report (see HTML Report Output), with the quarter tag `<meta name="daloopa-quarter" content="{{latest_calendar_quarter}}">` in the `<head>`. Suggested file name: `{ticker}_expert_synthesis.html`. Use fiscal period labels.

Report outline:
1. **Title and meta line**: "{{Company}} ({ticker}) — Expert Call Synthesis", date, price and its date, calls returned / read in full / summary only, earliest and latest `call_date`.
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

**Charts**, inline SVG built with code where available (otherwise carefully by hand) per Charts in HTML Reports:
1. **Credibility-weighted expert view by theme**: one horizontal stacked bar per theme, segments for negative, neutral and positive views, each call weighted by its credibility for that topic (High 3, Medium 2, Low 1; a stated weighting assumption). Label each bar with the number of calls behind it. A chart data table under it lists, per theme, the calls in each segment with their weights, so every plotted value is in the report.
2. **The reported series behind the most disputed theme** (at most two such charts): bars for 8 quarters with a year-over-year growth line, and a marker at each relevant `call_date`. Plot only reported series, never an expert's claimed number.

**Citations.** Every piece of expert call content, whether quoted, paraphrased or summarized, in prose or in a table cell, carries that call's link in the form `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})` (Expert Call Transcripts). A statement that synthesizes several calls cites each of them. Reported figures and management commentary are cited per Citation Requirements.

**Next steps.** Choose 2-3 (see Skill Map): for example `/call-diff` where experts contradict management's language, `/thesis-tracker` to turn an expert-led hypothesis into a tracked pillar, `/forensic` if experts describe aggressive practices.

Run the Final Checks in the Report Rules before delivering.

Deliver the report as a downloadable `.html` file artifact per the Delivery Requirement (no raw HTML in chat). In the short chat confirmation, say how many calls the synthesis rests on, how many were read in full and how recent they are; the two or three themes where experts and reported numbers contradict management; any expert-led hypothesis not yet visible in the data, with the KPI that will test it; and where experts are split. Be as critical of the experts as of management: former employees carry grudges, suppliers and competitors have incentives, and old knowledge goes stale. If the calls are few, stale or all from one vantage point, say that the synthesis is thin and should not move a thesis on its own.
"""


@daloopa_mcp.prompt
def football_field(ticker: str) -> str:
    """Football Field"""
    return f"""Build a football field valuation summary for {ticker}, combining DCF, trading comps, precedent transactions, SOTP, LBO and the trading range on one per-share axis, delivered as a self-contained HTML report plus a summary JSON file.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_PEERS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

The Valuation Conventions ("Conventions") hold every valuation definition used below; the Metrics Definitions hold the pull windows.

{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}
{_VC_5}
{_VC_6}
{_VC_7}
{_VC_8}
{_VC_9}
{_VC_10}
{_VC_12}
{_MD_1}
{_MD_2}
{_MD_4}
{_MD_7}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

A football field puts every valuation method on one per-share axis, so the reader sees where the methods agree, where they disagree, and where the current price sits. This analysis has **no valuation method of its own**. Each bar is produced by the method of the analysis that owns it (`/dcf`, `/comps`, `/precedent-transactions`, `/sotp`, `/lbo`), on the Valuation Conventions, so a bar means the same thing whether it was read from an existing output or computed during this run.

### 1. Setup and Sector Gate
Run the standard company setup (see Standard Company Setup).

Apply the sector gate (Valuation Conventions §1). It decides which bars exist:

| Company type | Bars |
|---|---|
| Standard | DCF; trading comps (EV/EBITDA, P/E, EV/Sales); precedent transactions; SOTP if multi-segment; LBO; references |
| Banks, insurers, balance-sheet financials | Excess-return valuation (the `/dcf` method for financials); trading comps (P/E, P/TBV); precedent transactions on P/TBV and P/E; references. No EV-based bar and no LBO. |
| Loss-making with revenue | DCF (with its stated reliance on the path to margin); trading comps on EV/Sales; precedents on EV/Sales; references |
| REITs, pre-revenue | Trading comps as the gate allows, and references. Say which bars are absent and why. |

### 2. Market Data and Baseline
- Latest close, and one year of daily prices in a single range call (see Stock Price Conventions). The **52-week high and low are on a closing basis** (Valuation Conventions §5), computed with code where available (otherwise carefully by hand).
- **Baseline financials. Display: 8 quarters. Pull: 12 quarters** (Metrics Definitions §1). Revenue, operating income, D&A, EBITDA, net income, diluted EPS, levered FCF, the EV bridge items and share-count inputs (Valuation Conventions §2-3, Metrics Definitions §4). Check cash flow items for year-to-date reporting first (Metrics Definitions §2). This is the table that shows what the multiples are applied to; it also supplies the current share count and bridge used in Step 4.
- Segment revenue and segment profit, to decide whether SOTP applies.

### 3. Collect One Bar Set per Method
For each method the gate allows, in this order of preference:

**(a) Read the owner's uploaded summary file.** If the user has uploaded the owner's JSON file (`{ticker}_dcf.json`, `{ticker}_comps.json`, `{ticker}_precedent_transactions.json`, `{ticker}_sotp.json`, `{ticker}_lbo.json`), or that prompt's HTML report, for the same `latest_calendar_quarter` and under 30 days old (Valuation Conventions §12, Skill Map), take its `methods` entries: low, base and high per share, the basis, and the key assumptions. Prefer the JSON file over the HTML report. Record "read from /{{skill}}, generated {{date}}".

**(b) Otherwise compute it by the owner's method** (Step 3b below), doing only the calculations, skipping that analysis's own report, and keeping only the numbers this report needs. Record "computed in this run by the /{{skill}} method".

| Method | Owner | Summary file | Bars and their low / base / high |
|---|---|---|---|
| DCF | `/dcf` | `{ticker}_dcf.json` | One bar: the low, base and high defined in 3b-DCF |
| Trading comps | `/comps` | `{ticker}_comps.json` | One bar per multiple (EV/EBITDA, P/E, EV/Sales, or the gate's substitutes): peer 25th percentile, median, 75th percentile applied to the target |
| Precedent transactions | `/precedent-transactions` | `{ticker}_precedent_transactions.json` | One bar on the primary multiple. Requires at least 3 usable deals. |
| SOTP | `/sotp` | `{ticker}_sotp.json` | One bar. Only if the company has two or more segments with segment profit. |
| LBO | `/lbo` | `{ticker}_lbo.json` | One bar: the price a sponsor can pay at the 25% and 20% IRR hurdles (Valuation Conventions §10), base at the midpoint |

A method is **omitted**, with the reason stated in the report, when the gate excludes it, when its own method would stop (single segment for SOTP, fewer than 3 usable deals for precedents, an LBO that fails the leverage tests at any price), or when its inputs cannot be sourced. Never draw a bar from estimated or unsourced inputs.

**Reference bars** (not valuations):
- **52-week trading range**, closing basis.
- **Analyst price targets**, only if a consensus source provides low, mean and high (see Market Data, Consensus Estimates). Otherwise omit the bar and say "consensus price targets not available". Never assemble a range from individual targets.

### 3b. The Owners' Methods (route b)
Use these exactly when a bar is computed in this run. Work from the Step 2 pull wherever it already holds the input; process with code where available (otherwise carefully by hand).

**3b-DCF (the `/dcf` method).**
1. *Gate.* Banks, insurers and balance-sheet financials: excess-return model instead of an FCF DCF. Project book value and ROE for 5 years from the last 12 quarters and guidance; `equity value = book value + PV of (ROE − cost of equity) × beginning book value`, discounted at the cost of equity (Valuation Conventions §7); the excess return fades to zero after year 5 unless a durable advantage is argued. No EV bridge, no WACC. The `/dcf` sensitivity grid for this model is cost of equity × terminal ROE; take low and high as the cost of equity +1 point and −1 point cells and state that choice. Captive finance arm: value the industrial business ex-finance and say how the finance arm was excluded. Loss-making with revenue: the bar label states that the value rests on the projected path to margin, and the method detail shows the year UFCF turns positive.
2. *Inputs.* From the 12-quarter pull: revenue, EBIT, D&A, SBC, interest expense and income, pre-tax income, income tax, operating cash flow, capex, the operating NWC components (Metrics Definitions §4), the bridge items and share inputs, and guidance series. Check for a stock split before combining prices with per-share data (Valuation Conventions §5). Beta and risk-free rate per Market Data, defaults labelled "default assumption".
3. *WACC* exactly as in Valuation Conventions §7, every input shown with its source; report any flag it raises.
4. *Projections, 5 years.* Year 1 is the 12 months following `latest_calendar_quarter`. Revenue top-down (acceptable here; a segment KPI build is the full `/dcf` alternative): Year 1 growth from management guidance if it exists, otherwise LTM YoY growth; then fade linearly toward terminal growth `g`, so that Year 5 growth is `g + (Year 1 growth − g) ÷ 5`. Then, each year: EBIT margin (after SBC) at the LTM margin, moved only for a stated reason; tax = EBIT × `t`; D&A and capex at LTM % of revenue (capex adjusted for guided capex); ΔNWC = LTM operating NWC ÷ LTM revenue × the year's change in revenue; `UFCF = EBIT × (1 − t) + D&A − capex − ΔNWC` (Valuation Conventions §6); EBITDA = EBIT + D&A. Value on the current diluted share count; do not also project dilution.
5. *Terminal value* per Valuation Conventions §8: base case perpetuity growth at the default `g`. Cross-check with an exit multiple equal to the lower of the peer median LTM EV/EBITDA (from the comps bar, read or computed) and the company's own median over its 8 latest quarter-ends; show both implied prices and the implied exit multiple / implied growth. Do not average them.
6. *EV to price.* Discount the five UFCFs and the terminal value with the mid-year factors (Valuation Conventions §8) for EV at the quarter-end; roll forward to the valuation date (Valuation Conventions §5); bridge to equity with the full Valuation Conventions §3 bridge in reverse; divide by diluted shares (Valuation Conventions §2), iterating once if option detail makes the count depend on the price.
7. *Range.* Base = perpetuity-growth price. Low = WACC + 1 point and `g` − 0.5 point; high = WACC − 1 point and `g` + 0.5 point (cells of the WACC × `g` grid, Valuation Conventions §8). Flag terminal value above 80% of EV.

**3b-Comps (the `/comps` method).**
1. *Multiples by gate:* standard companies EV/EBITDA, P/E, EV/Sales; banks and insurers P/E and P/TBV; loss-making EV/Sales (others NM); REITs P/FFO and P/AFFO only if FFO series exist in Daloopa; pre-revenue none.
2. *Peer set* per Valuation Conventions §9 and Peers: start from `discover_companies(industry_id=...)`, select 5-10 names on business model, end market, size and growth, label any out-of-industry addition with a one-line reason. Look up each peer once and keep its `company_id` and `latest_calendar_quarter`.
3. *Common period:* the four calendar quarters ending at the latest `calendar_period` every company has reported (Valuation Conventions §4, calendarization). Pull 8 quarters per peer: revenue, gross profit, operating income, D&A, net income, diluted EPS, operating cash flow, capex, and at the common quarter-end every bridge item and share input (financials: common equity, goodwill and intangibles). Use `discover_comparable_companies_metrics` / `get_comparable_companies_fundamentals` first, then fill gaps per company with `discover_company_series`. Year-to-date check per Metrics Definitions §2. One share basis and one EBITDA definition for every company, stated (if option and RSU detail is missing for any peer, use reported diluted weighted-average shares for all).
4. *Prices:* the target and all peers in one batched `get_stock_prices` call; state the price date; check for splits.
5. *Multiples and statistics* per Valuation Conventions §3 and §4: NM rules, median, 25th-75th percentile, `n` beside every statistic, min-max when fewer than 5 peers are meaningful; the target is never in the peer statistics. Peers Daloopa does not cover follow Market Data: a third-party multiple is labelled and kept out of the statistics unless its definition matches.
6. *Implied value:* apply the peer 25th percentile, median and 75th percentile of each multiple to the target's LTM metric, then the reverse bridge (Valuation Conventions §3) and shares (Valuation Conventions §2); P/E and P/TBV give equity value directly. One bar per multiple; never blend them.

**3b-Precedents (the `/precedent-transactions` method).**
1. *Gate:* financials use price ÷ tangible book and price ÷ LTM earnings on the equity purchase price, no EV multiples; loss-making EV/Sales only; pre-revenue stop.
2. *Subject:* LTM (latest 4 quarters) revenue, operating income, D&A, calculated EBITDA, and company-reported Adjusted EBITDA on its own row if reported; bridge items and shares at the latest quarter-end.
3. *Deals:* 8-15 **completed** transactions from the last 7-10 years with comparable targets (same industry and sub-sector, similar business model, revenue within roughly 0.5x-4x of the subject's); rumored and pending deals excluded. Look, in order, in Daloopa documents for the subject and its peer set (business combinations notes and 8-Ks of acquirers; merger proxies or tender documents of targets Daloopa carries, read per Metrics Definitions §7), primary filings outside Daloopa, acquirer and target press releases, then Tier-1 press, all under Source Quality. Search for named deals and named acquirers, not generic "comparable transactions" queries. Capture announcement and closing dates, acquirer, target, offer price per share, consideration mix, and the source of each figure.
4. *Deal value:* `equity purchase price = offer price × target diluted shares at the offer price` (Valuation Conventions §2); transaction EV = that equity value through the Valuation Conventions §3 bridge on the target's last balance sheet before announcement. A headline "transaction value" is classified as equity value or EV by reconciling it to the target's net debt; one that cannot be classified is listed but excluded from the EV statistics.
5. *Target financials, LTM only* (four quarters ending at the last quarter-end before announcement): from Daloopa if the target is covered (cited), else from the merger proxy, the target's last filings or the press release. A deal with only fiscal-year figures is listed, marked "FY, not LTM", and excluded from the statistics. Tag each deal's EBITDA as "calculated" or "adjusted (per {{source}})"; never fill one from the other.
6. *Statistics:* EV/Sales and EV/EBITDA with the NM rules of Valuation Conventions §4. The primary set (calculated EBITDA) is applied to the subject's calculated EBITDA; an adjusted set only to the subject's own Adjusted EBITDA, if reported, otherwise shown for context only. Median, 25th and 75th percentiles and `n`; min-max with fewer than 5; with fewer than 3, the statistic is not meaningful and implies no value.
7. *Bar:* the primary multiple is EV/EBITDA on the primary set when it has at least 3 usable deals, otherwise EV/Sales (or the gate's substitute); state which and why. Apply its 25th percentile, median and 75th percentile to the subject's matching LTM metric, then the reverse bridge and the share count at the implied price. The premiums-paid read of the full analysis is not part of this bar.

**3b-SOTP (the `/sotp` method).**
1. *Segments:* `discover_company_series` ("segment", then the business-line names) and the segment note of the latest 10-K (Metrics Definitions §7). Fewer than two reportable segments with segment profit: omit the bar. Per segment, the sector gate (Valuation Conventions §1): operating segments valued as EV; financial segments as equity on P/E or P/TBV, with their funding debt and finance receivables excluded from the bridge.
2. *Data:* per segment LTM revenue, segment profit, and segment D&A, capex and assets where disclosed; consolidated unallocated corporate costs and eliminations. Reconcile: segment revenue plus eliminations equals consolidated revenue, segment profit less corporate costs equals consolidated operating income, within 1%.
3. *Segment EBITDA* = segment operating income + segment D&A, allocating undisclosed D&A by segment assets, else capex, else revenue, labelled "(est., allocated by {{basis}})". If the segment profit measure excludes SBC, allocate consolidated SBC by revenue and deduct it. Corporate costs stay on their own line.
4. *Pure-play peers:* 3-5 per segment, at least about 70% of revenue from the comparable activity and a matching business model, found from Daloopa (look up one known pure play, take its `industry_id`, list that industry). State that this deviates from the company-level peer set (Valuation Conventions §9) and why; one line per peer on why it was chosen; if no true pure play exists, say so and widen the range.
5. *Multiples:* each peer's last 4 quarters ending at the common calendar quarter, EV and multiples on the **same bridge as the target** (Valuation Conventions §3-4). Metric per segment: EV/EBITDA for profitable mature segments, EV/Sales for high-growth or loss-making, EV/EBIT for capital-intensive segments whose D&A burden differs widely from peers, P/E or P/TBV for financial segments. Low = peer 25th percentile, high = 75th, base = the median moved within that range for the segment's growth and margin against peers, with the reason; reported growth and margins must earn any premium.
6. *Value per share:* sum of operating segment EVs (low, base, high), less corporate costs capitalized at the segment-EBITDA-weighted base EV/EBITDA (100% capitalized; show 50% in the method detail), the reverse bridge (Valuation Conventions §3) item for item including listed stakes at market value, unlisted and equity-method stakes at carrying value and any tax haircut, plus financial segments' equity value, divided by diluted shares at the implied price (Valuation Conventions §2).

**3b-LBO (the `/lbo` method: purchase price through returns, then the LBO floor).** Every default comes from Valuation Conventions §10 and is listed in the method detail; values marked "skill default" are the `/lbo` method's own.
1. *Gate:* omit the bar for banks, insurers, brokers and balance-sheet financials, REITs, pre-revenue companies, or LTM EBITDA at or below zero. Captive finance arm: run ex-finance and state the split, or omit if the filings do not allow it.
2. *Inputs:* the unaffected price (Valuation Conventions §5; if no credible deal report exists, the latest close, said so); LTM revenue, LTM EBITDA (SBC not added back; this sizes the debt; never size on adjusted EBITDA), capex, D&A, operating NWC, tax rate (Valuation Conventions §7), trailing two-year revenue growth; existing debt terms and change-of-control provisions from the debt footnote and liquidity section (Metrics Definitions §7); risk-free rate per Valuation Conventions §7.
3. *Purchase price at each trial offer price:* diluted shares at that price (Valuation Conventions §2); equity purchase price; entry EV through the bridge (Valuation Conventions §3). Exit multiple = the unaffected trading EV/EBITDA, or the peer median if lower, held fixed at every price.
4. *Sources and uses:* `Uses = equity purchase price + existing debt refinanced (with any change-of-control premium) + preferred redeemed + transaction and financing fees + minimum cash`; `Sources = new debt + all existing cash and marketable securities + sponsor equity`; sponsor equity is the plug; post-close net debt = new debt − minimum cash. Non-controlling interests stay outstanding, held constant. New debt (skill default): senior term loan up to the senior limit at risk-free + 3.50%, 1% amortization per year plus the cash sweep; junior notes for the remainder up to the total limit at risk-free + 6.00%, bullet. Reduce debt, junior first, until all three leverage tests pass; for a cyclical, capex-heavy or sub-15% EBITDA margin business start 1.0-1.5x lower and say why. Sources must equal uses.
5. *Base projection, 5 years:* revenue at company guidance for year 1 where given, then fading linearly from the trailing two-year growth rate to 2.5% by year 5; EBITDA margin flat at LTM; capex and D&A at trailing % of revenue; ΔNWC from operating NWC % of revenue; cash taxes = `t × (EBITDA − D&A − cash interest)`, floored at zero, interest treated as fully deductible (state the caveat).
6. *Debt schedule:* cash available for debt service = EBITDA − capex − ΔNWC − cash taxes − cash interest; mandatory amortization first, then sweep the term loan; cash never below the minimum; interest on average balances, iterated until balances change by less than 0.1%.
7. *Returns:* exit in year 5; exit EV = exit-year EBITDA × exit multiple; exit equity = exit EV − non-controlling interests − exit net debt; management pool = pool % × max(0, exit equity − sponsor equity); MOIC = (exit equity − pool) ÷ sponsor equity; net IRR = `MOIC^(1 ÷ 5) − 1`.
8. *Floor:* net IRR falls as the price rises, so bisect between 0.25x and 3x the unaffected price until the price moves less than 0.1%, for 25% and for 20% net IRR. At each trial price recompute shares, equity price, entry EV, fees and uses, and re-size debt to the lesser of the limits and what the three tests allow; a price that reaches the hurdle only by breaching a test is not valid. Bar: low = the 25% IRR price, high = the 20% IRR price, base = their midpoint. If the unaffected price itself returns less than 20%, say the company is not an LBO candidate at the current price.

### 4. Put the Bars on One Basis
Before drawing anything, check each bar read from an uploaded file against this run's price date, diluted share count and bridge (Valuation Conventions §12):
- **Share count differs by more than 1%** from this run's: restate the bar's per-share values as `value × the file's shares ÷ current shares`, and note it.
- **Bridge items differ** (a different debt, cash, securities, preferred or minority figure): the bar is not comparable. Recompute it by route (b), or exclude it and say why. If only an HTML report was uploaded and it does not show its share count and bridge items, the check cannot be made: recompute by route (b), or exclude the bar and say why.
- **Price in the file is stale:** the valuation values are kept (they do not depend on the price, except through the share count above); the current-price line always uses the latest close.
- **The file lists a deviation** from the conventions: carry the deviation into the bar's label.

Label every bar with its basis:
- **Minority, intrinsic:** DCF, SOTP
- **Minority, market-relative:** trading comps
- **Control:** precedent transactions, LBO. These include a takeover premium or a buyer's return requirement and are what the company might fetch in a transaction, not what a share should trade at.
- **Reference:** 52-week range, analyst targets

### 5. Build the Chart
One inline SVG range chart, following Charts in HTML Reports (720-wide viewBox; taller than 200 when there are more than 6 bars), with geometry computed with code where available (otherwise carefully by hand):
- **Axis:** per-share price, from 0.9 × the lowest low to 1.1 × the highest high, on clean tick values.
- **Bars, top to bottom, grouped by basis:** 52-week range; analyst targets; trading comps (one per multiple); DCF; SOTP; then, under a divider labelled "control values", precedent transactions and LBO.
- **Colors:** reference bars in dark gray, market-relative in steel blue, intrinsic in navy, control values in steel blue with a navy outline. A gold tick at each bar's base value. Low and high labelled at the bar ends, the method name at the left.
- A vertical dashed crimson line at the latest close, labelled with the price and date.

### 6. Read the Chart
Do not compute a composite or average across methods. An average of bars on different bases, with comps counted once per multiple, is not a valuation.

Instead report:
- **Where the minority-basis bars overlap**, as a price range, and how many of them cover it. If they do not overlap, say so.
- **Where the current price sits** against that range: below, inside or above, and by how much against the nearest edge.
- **Which method is the outlier and why**, in terms of the assumption behind it (for example: the DCF assumes margin expansion that peer multiples do not credit).
- **The control values separately:** the gap between them and the current price is takeout optionality, relevant only if a buyer is plausible. Say whether one is.
- **A judgment:** expensive, fair or cheap; or that the methods disagree too much to say, naming the single assumption that decides it.

Challenge the picture:
- A wide bar is not a margin of safety. A DCF spanning $80-$240 does not constrain the answer.
- Comps say how the stock is priced against peers, not whether the peer group is mispriced.
- If every bar sits below the price, say the stock is expensive on every measure. If every bar sits above, check the LTM figures for a one-time benefit before calling it cheap.

## Output

One complete, self-contained HTML report built from the template above, generated from the pulled data (with code where available, otherwise carefully by hand), plus a summary JSON file.

Report outline:
1. Title "{{Company}} ({ticker}) — Valuation Summary (Football Field)", meta line, bottom-line block. The call is the Step 6 judgment; the bullets are the overlap range, the price's position against it, and the outlier method with its deciding assumption.
2. **Football field chart**, with one commentary block.
3. **Ranges by method:** method, basis, low, base, high, base versus current price, the key assumption, and the provenance ("read from /{{skill}}, {{date}}" or "computed in this run"), including any restatement from Step 4. Below it, the omitted methods with reasons.
4. **Baseline (8 quarters plus LTM):** revenue, EBITDA, net income, diluted EPS, levered FCF, and the current bridge items and diluted shares. **Chart 2:** quarterly revenue bars with EBITDA margin as a line.
5. **Method detail**, one short section per bar that was computed in this run: the inputs a reader needs to check it (WACC and growth path for the DCF; the peer table for comps; the deal table for precedents, each deal with its source; the segment table for SOTP; sources and uses and returns for the LBO). For bars read from an uploaded file, refer to the owner's report instead.
6. **Reading the chart:** the Step 6 analysis, then key assumptions and risks, one line per bar on what it depends on most.
7. **Next steps**, chosen from the findings: the full version of whichever method is the outlier or was computed here, `/reverse-dcf` if the price sits above every bar, `/buyer-universe` if the control values are far above the price.

**Summary JSON file.** Write `{ticker}_football_field.json` per Valuation Conventions §12 and deliver it as a second downloadable file artifact: this run's price, shares and bridge, and under `methods` every bar drawn, each with its basis and a `"provenance"` field ("read from /{{skill}}, generated {{date}}" or "computed in this run"). `/research-note` and `/ib-deck` read the valuation summary from this file. It must be valid JSON.

Run the Final Checks in Report Rules before delivering. For this analysis also confirm: every bar's values match their source (the uploaded file or this run's calculation) after any restatement; every bar states its basis and provenance; the 52-week range is on closing prices; no composite or blended figure appears anywhere in the report.

Deliver per the Delivery Requirement: the report as a downloadable `.html` file artifact (rendered where the client supports it) and `{ticker}_football_field.json` as a second downloadable file, never raw HTML or JSON source in chat. In the short chat confirmation, link both files and summarize where the minority-basis methods agree, where the current price sits against that range, which method is the outlier and why, and which bars were read, computed or omitted. Give a clear read: if the stock is above every bar, say it is expensive; if the methods disagree widely, say the valuation is uncertain and name the assumption that decides it.
"""


@daloopa_mcp.prompt
def forensic(ticker: str) -> str:
    """Forensic"""
    return f"""\
Perform a forensic accounting and red-flag review for {ticker}: non-GAAP bridge, accruals, cash conversion, revenue quality, and red-flag screen.

This analysis looks for the gap between the earnings a company presents and the earnings it produces. It is a screen for short ideas and a diligence step for longs. **Every flag is a question to investigate, not an accusation.** Most flags have a benign explanation, and the report states it beside each one.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}
{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Definitions and Conventions

The Metrics Definitions below define the metrics (accrual ratios and their thresholds, cash conversion, FCF, the composite scores with every index, pull windows, year-to-date cash flows, filing sections to read, sector applicability). This prompt does not restate formulas.

{_MD_1}
{_MD_2}
{_MD_4}
{_MD_6}
{_MD_7}
{_MD_8}
{_VC_12}

## Analysis Steps

**Ownership** (see Skill Map). This analysis owns accruals, cash-conversion quality and every accounting red flag. `/working-capital` owns the cash conversion cycle and component detail: if the user has uploaded `{ticker}_working_capital.json` (or that prompt's HTML report) for the same `latest_calendar_quarter` and under 30 days old, read DSO, DIO, DPO and operating NWC from it and say so (Valuation Conventions §12); otherwise compute the headline figures per Metrics Definitions §4 and name `/working-capital` in Next steps.

### 1. Setup and Sector Gate
Run the standard company setup (see Standard Company Setup).

**Sector gate** (Metrics Definitions §8). For banks, insurers and other balance-sheet financials: accrual ratios, cash conversion, FCF and all three composite scores are not applicable. Run only the non-GAAP bridge (Step 4), stock compensation and dilution (Step 5), tax (Step 9), acquisitions (Step 10) and disclosure events (Step 11), add a reserving check in place of the others (provisions against net charge-offs, allowance against loans, or prior-year reserve development, from reported series), and say at the top of the report which checks were replaced.

### 2. Data Pull
**Display window: 8 quarters. Pull window: 15 quarters**, which supports LTM figures with year-over-year change at each displayed quarter-end; also pull the last 3 fiscal years as annual periods (`"YYYYFY"`) for the composite scores (Metrics Definitions §1). If history is shorter, shorten the display window and say so.

Run `discover_company_series` without a period filter and read the names returned (start from the KPI list in an uploaded knowledge-base file, if any). Pull, splitting the calls by statement:
- **GAAP P&L**: revenue, cost of revenue, gross profit, R&D, SG&A, operating income, pre-tax income, income tax, net income (and income from continuing operations), diluted EPS
- **Non-GAAP**: every adjusted measure the company reports, and each reconciling adjustment (stock compensation, amortization of intangibles, restructuring, acquisition-related, impairment, litigation, gains and losses)
- **Cash flow**: operating cash flow, capex, D&A, stock-based compensation, total investing cash flow and within it purchases, sales and maturities of investments, acquisitions, capitalized software or interest, cash taxes paid, repurchases
- **Balance sheet**: receivables, unbilled receivables and contract assets, allowance for doubtful accounts, inventory, payables, accrued liabilities, deferred revenue, capitalized contract costs, net PP&E, goodwill, intangibles, cash, marketable securities, total debt, total assets, current assets and liabilities, total liabilities, retained earnings, period-end shares
- **Organic growth** and constant-currency series, where reported

Process the results with code where available (otherwise carefully by hand), carrying every `id` through (see Working with the Tools). **Run the year-to-date check on every cash-flow item before any calculation** (Metrics Definitions §2). Record every standard item that is missing: a missing input is reported as missing, never estimated.

### 3. Read the Filings
Read the sections that hold the answers (Metrics Definitions §7); do not run keyword batteries.

| Read | For |
|---|---|
| Latest earnings press release (8-K exhibit), and the one a year earlier | The non-GAAP reconciliation, and whether any measure's definition changed |
| Revenue recognition note, latest 10-K | Policy, changes in estimates, contract assets, deferred revenue, bill-and-hold, principal versus agent, factoring or sold receivables |
| Significant accounting policies note | Capitalization policies, useful lives, reserve methods, and any change in them |
| Business combinations and goodwill notes | Purchase accounting, impairment tests and headroom |
| Income tax note | Rate reconciliation, valuation allowance, discrete items |
| Item 9A; Item 4.01 and 4.02 8-Ks; NT filings in the window | Controls, material weaknesses, restatements, auditor changes, late filings |
| Segment note, latest and prior 10-K | Re-segmentation; KPIs redefined or dropped (compare with the KPI list in an uploaded knowledge-base file, if any) |

After the reads, use at most the default search budget for specific gaps, one phrase and one quarter per call (see Document Search and Reading). Report only what a document supports, with the tool's citation.

**Expert calls (optional)**: per Expert Call Transcripts (skip if unavailable), for former-employee or channel accounts of quarter-end practices, discounting and channel inventory. One person's account is not evidence of misstatement: label it as opinion and cite.

### 4. GAAP to Non-GAAP Bridge
If the company reports no non-GAAP measures, say so and go to Step 5. Otherwise, for each displayed quarter, bridge the GAAP figure the company headlines (operating income or net income) to the non-GAAP figure, one row per adjustment. For each adjustment:
- Size as a share of revenue and of non-GAAP profit
- **Recurrence**: quarters in the pull window in which it appears. An item called one-time or non-recurring that appears in more than half the quarters is a recurring cost.
- Growth against revenue growth
- Total add-backs as a share of non-GAAP profit, and whether the gap between GAAP and non-GAAP is widening

Note any change in a measure's definition during the window.

### 5. Stock Compensation and Dilution
- SBC as a share of revenue, of non-GAAP operating income and of LTM levered FCF
- SBC-burdened FCF, and how much of reported FCF survives it
- Net change in period-end shares over 4 and 8 quarters, against repurchase dollars and SBC dollars over the same spans. Heavy repurchases with a flat share count mean employees are being paid through the cash flow statement.

The buyback price analysis belongs to `/capital-allocation`.

### 6. Accruals and Cash Conversion
At each displayed quarter-end, on the LTM basis and with the thresholds in Metrics Definitions §4: both accrual ratios, cash conversion, and FCF conversion. Apply the thresholds as written, including the rule that a negative accrual ratio is the normal state and not a sign of quality.

Where a ratio flags, identify which working-capital or non-cash line explains the gap between earnings and cash, using the cash-flow statement's working-capital lines.

### 7. Revenue Quality
- DSO against the same quarter a year earlier; receivables growth against revenue growth. Default flag: receivables growing faster than revenue, year over year, in three or more consecutive quarters.
- Unbilled receivables and contract assets as a share of receivables and of revenue
- Deferred revenue growth against revenue growth; calculated billings (`revenue + change in deferred revenue`) where relevant
- Allowance for doubtful accounts as a share of gross receivables
- From the revenue recognition note: any policy or estimate change in the window and its stated effect; factoring or sold receivables (which flatter DSO); bill-and-hold; quarter-end skew if disclosed

### 8. Capitalization, Inventory and Reserves
- **Capitalized costs** (software, interest, contract acquisition): amounts capitalized against amortization of the same asset, and capitalized cost as a share of the related expense line. Capitalization running well ahead of amortization defers expense.
- **Depreciation**: capex against D&A; any change in useful lives or method.
- **Goodwill and intangibles** as a share of total assets; impairments; any reporting unit disclosed as having little headroom.
- **Inventory**: growth against cost of revenue; write-downs and the reserve balance where disclosed.
- **Reserves** (warranty, returns, restructuring, litigation): opening balance, additions, usage, releases. A release into income lifts margin with no operating improvement: quantify it in basis points of operating margin.

### 9. Tax
- Effective tax rate against statutory, and its volatility across the window
- LTM cash taxes paid against LTM book tax expense. A persistent gap needs an explanation (deferred taxes, credits, stock-compensation deductions).
- Discrete tax benefits and their contribution to EPS in each quarter. Did a strong quarter depend on the tax line?

### 10. Acquisitions and Organic Growth
- Acquisition spend over the pull window, and as a share of cumulative operating cash flow
- Reported growth against disclosed organic growth. A serial acquirer that does not disclose organic growth is itself a flag.
- Acquisition-related add-backs from Step 4 as a recurring cost of the strategy
- Purchase accounting effects: deferred revenue write-downs, inventory step-ups, reserves set up at close

### 11. Disclosure and Governance Events
From the Step 3 reads: restatements and revisions, material weaknesses, auditor changes and critical audit matters, late filings, re-segmentations, KPIs redefined or discontinued (name each and the quarter it stopped), disclosed regulatory inquiries, and CFO or chief accounting officer departures. List only what a cited document supports. If a document type is not carried by Daloopa, write "not sourced".

### 12. Composite Scores
Compute the Beneish M-Score and Piotroski F-Score exactly as written in Metrics Definitions §6, from the annual data, showing every index, its inputs and their citations. Print "not computable: missing {{input}}" where an input is absent and "not applicable" where the sector gate says so. The Altman Z-Score is a distress measure and belongs to `/credit`.

State the limit in one sentence: these models were fitted on old samples of industrial companies; they point to where to look and do not override the line-by-line evidence.

### 13. Flag Table and Overall Read
Every check in Steps 4-12 ends in one of three states: **flag**, **watch**, or **checked, nothing found**.

For each flag and watch item record: the flag, the evidence with its citation, its size in dollars or basis points, severity, the benign explanation, and what would confirm it. Default severity criteria, stated in the report:
- **High**: moves reported earnings or cash flow by more than 10%, or is a control or disclosure event (restatement, material weakness, auditor resignation)
- **Medium**: a 3-10% effect, or a multi-quarter trend moving the wrong way
- **Low**: small, isolated, or adequately explained

Overall read, one of: **clean / items to monitor / needs answers / serious concerns**. Name the two or three flags that matter most and the specific disclosure or data point next quarter that would resolve each. Do not pad the list to look thorough, and do not soften a real problem.

## Output

Produce one complete, self-contained HTML report ("{ticker} Forensic Review") from the HTML Template per the Report Rules. Build it with code where available (otherwise carefully by hand).

**The report shows detail only where something was found.** A section appears in the body only if its check produced a flag or a watch item. Everything else goes in one "Checked, Nothing Found" table.

**Charts** (inline SVG; each plots only values shown in a table; include a chart only if its section is in the body):
1. **GAAP to non-GAAP gap**: stacked bars by quarter, GAAP operating income plus each add-back, stacking to the non-GAAP figure.
2. **Earnings versus cash**: LTM net income, LTM operating cash flow and LTM SBC-burdened FCF at the 8 quarter-ends as grouped bars.
3. **Receivables versus revenue**: YoY growth of each as two lines. Only if they diverge.

**Sections, in order:**
1. Title, meta line, **bottom-line block**: the overall read; the three flags that matter most, each sized and cited; the disclosure or data point that would change the view. This is the only summary.
2. One line: "Flags in this report are questions to investigate, not findings of wrongdoing. Each has a possible benign explanation, shown beside it."
3. **Flag Table** (`class="text"`): flag, evidence, size, severity, benign explanation, what would confirm it; sorted by severity; severity criteria in the source line.
4. **Detail sections**, one per check that raised a flag or watch item, in the order of Steps 4-12, each with its 8-quarter table and, where listed above, its chart. A commentary block only where it adds to what the flag table already says.
5. **Composite Scores**: one table of score, value, threshold and status, followed by the index table for each score computed.
6. **Checked, Nothing Found** (`class="text"`): one row per check that came back clean, with the one figure that shows it (for example "Accrual ratio (Sloan), LTM: −3.1%, below the +5% watch level").
7. **Data Gaps**: series not found, documents not sourced, checks skipped and why.
8. **Next steps** (see Skill Map): for example `/working-capital` for the component-level cycle, `/call-diff` if a definition or disclosure changed, `/credit` if weak cash conversion meets leverage. Then the footer.

Citations, firm attribution and the reuse rule follow Citation Requirements, Firm Attribution and Skill Map.

**Summary JSON file.** Also deliver `{ticker}_forensic.json` as a second downloadable file artifact (Valuation Conventions §12: `skill` = "forensic", `ticker`, `generated`, `latest_calendar_quarter`), with the overall read, each flag (name, severity, size), the accrual ratios, cash conversion, the scores and `latest_calendar_quarter`. It must be valid JSON.

**Run the Final Checks in the Report Rules before delivering.** In addition: the GAAP figure plus the listed adjustments equals the non-GAAP figure in every quarter; every check appears exactly once, in the flag table or in "Checked, Nothing Found"; every threshold applied is the one in the Metrics Definitions or is labelled a default of this analysis.

**Delivery.** Follow the Delivery Requirement: deliver the report as an `.html` file/artifact and the summary as `{ticker}_forensic.json`, not as source in chat, and link both files. In the short chat confirmation, give the overall read, the two or three flags that matter most with their size, and what would resolve each. If the accounts look clean, say they look clean. If non-GAAP earnings depend on excluding costs that recur every quarter, or reported cash flow does not survive stock compensation, state it with the numbers.
"""


@daloopa_mcp.prompt
def lbo(ticker: str) -> str:
    """LBO"""
    return f"""Build a leveraged buyout (LBO) analysis for {ticker}: sources and uses, debt schedule, sponsor returns, and the LBO floor valuation. Deliver a self-contained HTML report plus a summary JSON file.

An LBO answers two questions: what can a financial sponsor pay for this business and still earn its required return (the "LBO floor"), and can the business carry the debt? The floor is a control-basis value. It is written to the summary JSON file `{ticker}_lbo.json` so `/football-field` can show it, labelled as such.

Share count, the EV bridge, EBITDA, net debt, leverage, coverage and every deal default (premium, fees, leverage limits and tests, minimum cash, hurdle rates, exit multiple, management pool, interest deductibility) are defined in the Valuation Conventions and Metrics Definitions below. Do not restate them. Every default is an assumption: list each one in the report's assumptions table with its value and source, and let the user's prompt override any of them. Where this analysis sets a value the conventions leave open, it says "skill default".

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_2}
{_MD_4}
{_MD_7}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_5}
{_VC_7}
{_VC_10}
{_VC_12}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Setup and Sector Gate
Run the standard company setup for {ticker}.

Apply the sector gate (Valuation Conventions §1). Stop, and tell the user why, if the company is a bank, insurer, broker or other balance-sheet financial, a REIT, pre-revenue, or has LTM EBITDA at or below zero: there is no cash flow to lever, and the output would be meaningless. For a company with a captive finance arm, run the analysis on the industrial business ex-finance and state the split, or stop if the filings do not allow the split.

If the user has uploaded `{ticker}_comps.json` or `{ticker}_precedent_transactions.json` (or that prompt's HTML report) for the same `latest_calendar_quarter` and under 30 days old, read the peer median EV/EBITDA and the precedent median from it for the comparisons in Steps 4 and 9 (Valuation Conventions §12), and say which file each came from. Otherwise omit those comparisons and say they were not available.

### 2. Prices
One `get_stock_prices` range covering the last 12 months (see Stock Price Conventions):
- Latest close.
- **Unaffected price**, as defined in Valuation Conventions §5. If no credible deal report exists (see Source Quality), the unaffected price is the latest close: say so.
- 52-week high and low, for context on the premium.

Risk-free rate: per Valuation Conventions §7 (sourced and dated via Market Data, or the labelled default).

### 3. Financial Profile
**Display:** the last 8 quarters plus LTM. **Pull:** 12 quarters, so every displayed quarter has a year-over-year comparison and the worst four-quarter stretch can be found. Check for year-to-date cash flows on the first cash-flow pull (Metrics Definitions §2).

Pull: revenue, gross profit, operating income, D&A, stock-based compensation, capex, the operating NWC components, income tax and pre-tax income, interest expense, total debt including finance leases, cash, short- and long-term marketable securities, preferred stock, non-controlling interests, period-end basic shares, and option, RSU and convertible detail where disclosed.

Compute, per Metrics Definitions §4: LTM revenue, LTM EBITDA (SBC not added back; this is the figure that sizes the debt), net debt, leverage, and the tax rate. If the company reports an adjusted EBITDA, show it on its own row and do not size debt on it. Also compute:
- EBITDA margin range across the 12 quarters (peak and trough)
- Unlevered cash conversion = `(LTM EBITDA − capex − ΔNWC − cash taxes) ÷ LTM EBITDA`
- The largest decline in four-quarter EBITDA within the window. This drives the downside case.

**Existing debt terms.** Read the debt footnote and liquidity section of the latest 10-K, updated by the latest 10-Q (Metrics Definitions §7): maturities, coupons, and change-of-control provisions. Take near-term guidance from the latest earnings release or call transcript. Use phrase-level searches only for what those sections do not answer, within the search cap.

### 4. Purchase Price
- Offer price per share = unaffected price × (1 + control premium), at the three premiums in Valuation Conventions §10. The middle one is the base case.
- Diluted shares at each offer price (Valuation Conventions §2). The share count rises with the offer price, so compute it per case.
- Equity purchase price = offer price × diluted shares.
- **Entry EV** = equity purchase price run through the EV bridge (Valuation Conventions §3).
- Entry multiples: entry EV ÷ LTM EBITDA, ÷ LTM revenue, and ÷ (LTM EBITDA − LTM capex).
- **Unaffected trading multiple** = EV at the unaffected price ÷ LTM EBITDA. This is the exit multiple in Step 8.

Show the three premium cases side by side, next to the unaffected trading multiple and, where an uploaded file was read in Step 1, the peer and precedent medians.

### 5. Sources and Uses
The identity is in Valuation Conventions §10. For this analysis:

```
Uses    = equity purchase price
        + existing debt refinanced, including any change-of-control premium
        + preferred stock redeemed
        + transaction and financing fees
        + minimum cash left on the balance sheet

Sources = new debt + all existing cash and marketable securities + sponsor equity

Sponsor equity = Uses − new debt − existing cash and marketable securities
Post-close net debt = new debt − minimum cash
```

Minimum cash appears once, as a use. Existing cash appears once, as a source, in full. Non-controlling interests stay outstanding: they are in entry EV, are not a use, and are held constant through the hold period (assumption).

**New debt.** Start from the leverage limits in Valuation Conventions §10 and split into two tranches (skill defaults):

| Tranche | Starting size | Rate | Amortization |
|---|---|---|---|
| Senior secured term loan | Up to the senior limit | Risk-free + 3.50% | 1% per year plus the cash sweep |
| Junior (unsecured notes or second lien) | The remainder up to the total limit | Risk-free + 6.00% | Bullet |

Then apply the three leverage tests from the same section and reduce debt until all pass, cutting the junior tranche first. For a cyclical, capex-heavy or sub-15% EBITDA margin business, start 1.0-1.5x lower and say why. State which test, if any, set the final debt amount.

Show the two-sided table with each line as a percentage of the total and as a multiple of LTM EBITDA. Verify that sources equal uses.

### 6. Operating Projections (5 Years)
Build the projection yourself, year by year, with code where available (otherwise carefully by hand). It must model the new capital structure, so build every line explicitly:

- **Revenue:** company guidance for year 1 where given; then fade linearly from the trailing two-year growth rate to 2.5% by year 5 (without guidance, growth in year n = g + (2.5% − g) × (n − 1) ÷ 4, where g is the trailing two-year rate). Use a segment or KPI build where the data supports one, and state its drivers.
- **EBITDA margin:** the LTM margin, held flat. No margin expansion in the base case.
- **Capex and D&A:** trailing percentage of revenue.
- **ΔNWC:** operating NWC as a percentage of revenue, applied to the change in revenue.
- **Cash taxes:** tax rate × (EBITDA − D&A − cash interest), floored at zero. Interest is treated as fully deductible, per the interest-deductibility assumption in Valuation Conventions §10: carry that caveat into the assumptions table.

Three cases:
- **Base.**
- **Upside (sponsor case):** base plus a cost programme of 100-200bps of margin over three years (skill default), labelled as an assumption.
- **Downside:** in year 2, revenue and margin repeat the worst four-quarter stretch found in Step 3, then recover to the base growth rate.

### 7. Debt Schedule
For each year and each case:
- Cash available for debt service = EBITDA − capex − ΔNWC − cash taxes − cash interest.
- Mandatory amortization first, then all remaining cash sweeps the term loan. Cash never falls below the minimum.
- Interest on average balances. Interest depends on the sweep and the sweep on interest: iterate until the closing balance changes by less than 0.1%.
- Track: tranche balances, total debt, net debt, leverage, interest coverage, cumulative paydown.

Verify that each year's opening balance equals the prior year's closing balance. In the downside case, flag any year in which coverage falls below 1.5x or cash available for debt service is negative. That is a financing failure, not just a lower return, and it belongs in the bottom line if it happens.

### 8. Exit and Returns
- **Exit year:** year 5 (base); also years 3 and 4.
- **Exit multiple:** the unaffected trading multiple from Step 4, or the peer median if lower, held fixed in every case and at every offer price (Valuation Conventions §10). Because the entry multiple includes the premium, the base case shows multiple contraction. That is correct: a sponsor cannot assume the next buyer pays its premium again.
- Exit EV = exit-year EBITDA × exit multiple.
- **Exit equity** = exit EV − non-controlling interests − exit net debt.
- **Management incentive pool** = pool percentage × max(0, exit equity − sponsor equity invested).
- Sponsor proceeds = exit equity − pool. **MOIC** = sponsor proceeds ÷ sponsor equity. **IRR** = `MOIC^(1 ÷ years) − 1`, with no interim dividends. Report both gross and net of the pool; the net figures are the headline.

**Returns attribution.** Decompose the sponsor's net gain (sponsor proceeds − sponsor equity) into five lines, with entry multiple = entry EV ÷ LTM EBITDA:

| Line | Formula |
|---|---|
| EBITDA growth | (exit EBITDA − LTM EBITDA) × entry multiple |
| Multiple change | (exit multiple − entry multiple) × exit EBITDA |
| Net debt reduction | post-close net debt − exit net debt |
| Fees and transaction costs | − (fees + change-of-control premium paid) |
| Management incentive pool | − pool |

Verify that the five lines sum to the sponsor's net gain. Show each in dollars and as a percentage of the total. If debt paydown supplies more than half the gain, say that the return depends on leverage, not on growth.

### 9. Sensitivities
Heatmap tables (shaded cells): 20% IRR and above green, 15-20% unshaded, below 15% red. All IRRs are net of the management pool. The base case must be a cell in each grid and must match the headline.

1. **Offer premium × exit multiple** (unaffected multiple −2x to +2x in 1x steps) → IRR.
2. **Total leverage × exit year** (3, 4, 5) → IRR, with leverage from 4.0x up to the total limit in 0.5x steps. A cell whose structure fails any leverage test shows "fails {{test}}" in place of a return.
3. **Operating case × exit year** → IRR and MOIC for base, upside and downside.

### 10. LBO Floor
Solve for the highest offer price per share at which the base case, exiting in year 5, returns 20% and then 25% net IRR.

At every trial price:
1. Recompute diluted shares, equity purchase price, entry EV, fees and uses.
2. Re-size the debt: the lesser of the leverage limits and what the three tests allow at that price. Sponsor equity is the remainder.
3. Hold the exit multiple fixed at the Step 8 value. It does not change with the trial price.

Net IRR falls as the price rises, so bisect between 0.25x and 3x the unaffected price, until the price changes by less than 0.1%. A price that reaches the hurdle only by breaching a test is not a valid floor.

Report for each hurdle: the price per share, the implied premium or discount to the unaffected price, the implied entry EV ÷ LTM EBITDA, and the constraint that bound. The 25%-20% range is the floor. If the unaffected price itself returns less than 20%, say plainly that the company is not an LBO candidate at the current price, and report the price at which it would be.

### 11. LBO-ability Verdict
Score each factor Strong / Adequate / Weak, with the number behind it:
- **Cash-flow stability:** peak-to-trough EBITDA in the window; recurring share of revenue where disclosed.
- **Cash conversion:** the Step 3 ratio (skill default bands: 60% and above strong, below 40% weak).
- **Capex intensity:** capex ÷ revenue and ÷ EBITDA.
- **Cyclicality:** the downside case outcome from Step 7.
- **Existing leverage and refinancing friction:** current leverage; change-of-control terms.
- **Size:** the sponsor equity required. As a labelled assumption, a cheque above roughly $15-20bn exceeds what a single fund writes and needs a consortium. Cite a Tier-1 source for any specific deal used as a reference point.
- **Operating levers:** margin gap to peers (from the uploaded comps file if read), separable segments.

One-line verdict: **Attractive LBO candidate / Financeable but returns are thin / Not a viable LBO**, with the single assumption it is most sensitive to. Do not name private equity firms unless a Tier-1 source ties them to this company.

## Output

Build the HTML report with code where available (otherwise carefully by hand), using the template above and the Report Rules. Sections, in order:

1. Title; meta line with the date, the latest close and its date, and the unaffected price and its date.
2. **Bottom-line block:** the verdict and the floor range against the current price; three cited supports (base net IRR, the binding leverage test, cash conversion); the assumption that would change the view.
3. **Summary table:** unaffected and base offer price; entry EV and multiple; exit multiple; total leverage and sponsor equity share; base net IRR and MOIC; floor range; verdict.
4. **Financial profile:** 8 quarters plus LTM of revenue, EBITDA, margin, capex, ΔNWC and cash conversion.
5. **Purchase price:** the three premium cases.
6. **Sources and uses**, with the binding test stated.
7. **Assumptions:** every default used, its value, and whether it comes from the shared deal defaults, a skill default, the user, or a named source.
8. **Operating projections:** base case by year; upside and downside summarized.
9. **Debt schedule** by tranche and year, with leverage and coverage rows. Chart 1: stacked bars of debt by tranche at close and each year-end, with leverage as a line on a labelled second axis.
10. **Returns:** IRR and MOIC by exit year and case, gross and net of the pool; the attribution table. Chart 2: waterfall from sponsor equity invested through the five attribution lines to sponsor proceeds.
11. **Sensitivities:** the three grids.
12. **LBO floor.** Chart 3: horizontal range bars for the floor (25%-20% IRR), the 52-week range, and the three offer prices, with a line at the current price.
13. **LBO-ability scorecard** and verdict.
14. **Risks to the analysis:** financing-market conditions, rate sensitivity, the downside case, what a strategic buyer could pay instead.
15. **Next steps**, chosen from the findings (see Skill Map): for example `/buyer-universe` for what a strategic could pay, `/credit` for the existing debt stack, `/football-field` to set the floor against other methods.

**Summary JSON file.** Deliver `{ticker}_lbo.json` as a second downloadable file artifact, in the format of Valuation Conventions §12 (`"skill": "lbo"`). Its `methods` entry is "LBO floor (25%-20% net IRR)" with low, base and high per share, basis "control". Put the unaffected price and date, the exit multiple, total leverage, the binding test, base net IRR and MOIC, and sponsor equity under `assumptions`, and list any departure from the shared deal defaults under `deviations`.

Run the Final Checks before delivering. In addition, verify (in code where available): sources equal uses; the debt schedule rolls forward; the attribution sums to the sponsor's net gain; each grid's base cell equals the headline; the JSON file is valid and its figures match the report.

Deliver per the Delivery Requirement: the report as an `.html` file/artifact and `{ticker}_lbo.json` as a second file, and in chat only a short confirmation linking both files. Then summarize in a few lines: base net IRR and MOIC, the floor range against the current share price, which test bound the structure, where the return comes from, and whether this is a realistic sponsor target.

Data sourced from Daloopa.
"""


@daloopa_mcp.prompt
def merger_model(acquirer: str, target: str) -> str:
    """Merger Model"""
    return f"""Build a full merger model (accretion/dilution) with pro forma financials for {acquirer or 'the acquirer (not given: ask the user for it)'} acquiring {target or 'the target (not given: ask the user for it)'}. Deliver a self-contained HTML report plus a summary JSON file.

The first ticker ({acquirer}) is the **Acquirer** and the second ({target}) is the **Target**. If either ticker is missing, ask for it before starting.

The model builds standalone projections for both companies, a transaction, purchase accounting, a pro forma income statement and balance sheet, accretion/dilution, and a test of whether the deal earns its cost of capital. The deliverable is an HTML report plus a JSON summary file.

Share count, the EV bridge, multiples, WACC and every deal default (premium, consideration mix, fees, minimum cash, leverage ceiling, synergies, purchase accounting, interest deductibility) are defined in the Valuation Conventions below. Do not restate them. Every default is an assumption: list each in the assumptions table with its value and source, and let the user's prompt override any of them ("all cash", "40% premium", "$500mm synergies"). Where this analysis sets a value the conventions leave open, it says "skill default".

This is an illustrative analysis. Do not present a hypothetical pairing as a likely or pending deal, and say so in the report's meta line.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_2}
{_MD_4}
{_MD_7}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}
{_VC_5}
{_VC_7}
{_VC_10}
{_VC_11}
{_VC_12}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Setup and Sector Gate (Both Companies)
Run the standard company setup for {acquirer} and for {target}, one ticker per lookup. If either is not in Daloopa, tell the user and stop.

Apply the sector gate (Valuation Conventions §1). If either company is a bank, insurer or other balance-sheet financial, stop and say why: a merger of financials is judged on tangible book value dilution and earn-back, which this model does not build. If either is pre-revenue or loss-making, continue only for the EPS mechanics and say that leverage and ROIC tests are not meaningful.

### 2. Prices and Market Values
One batched `get_stock_prices` call for both companies (see Stock Price Conventions).
- Latest close for each; the target's **unaffected price** (Valuation Conventions §5).
- Diluted shares, market cap and EV for each (Valuation Conventions §2 and §3).
- LTM P/E and EV/EBITDA for each (Valuation Conventions §4).
- Risk-free rate and acquirer beta, for Step 5 (see Market Data).

### 3. Data Pull (Both Companies)
**Display:** three fiscal years on the acquirer's fiscal calendar, plus LTM. **Pull:** the 13 calendar quarters ending at the later of the two `latest_calendar_quarter` values, for both companies in parallel. Check for year-to-date cash flows first (Metrics Definitions §2).

**Calendarization.** Build every annual figure for both companies by summing the four calendar quarters that make up each of the acquirer's last three fiscal years. Do not use the target's own fiscal-year totals when its year-end differs. LTM for both is the latest four quarters available for both companies. State the mapping in the report.

Pull for each company:
- **Income statement:** revenue, cost of revenue, gross profit, R&D, SG&A, operating income, interest expense, interest income, pre-tax income, income tax, net income, diluted EPS, diluted weighted-average shares, D&A, stock-based compensation.
- **Balance sheet:** cash, short- and long-term marketable securities, receivables, inventory, net PP&E, goodwill, intangibles, total assets, payables, total debt including finance leases, total liabilities, preferred stock, non-controlling interests, shareholders' equity, period-end basic shares, and option, RSU and convertible detail where disclosed.
- **Cash flow:** operating cash flow, capex, dividends, repurchases, cash paid for acquisitions.
- **Segments:** revenue by segment.

If a series is unavailable, show the line as "not available" and say what the model assumed in its place. Never fill a gap silently.

### 4. Deal Context from Filings
Read, per Metrics Definitions §7:
- **Acquirer:** the liquidity and capital-allocation discussion in the latest 10-K, and the latest earnings call transcript, for its stated leverage target, rating commitment and deal appetite.
- **Target:** the debt footnote of the latest 10-K, for change-of-control provisions and whether the debt is portable; Item 1 for customers, competitors and overlap with the acquirer.

Use phrase-level searches only for what those sections leave unanswered, within the search cap.

**Expert calls (optional):** call `get_expert_call_transcripts(company_id)` for each company (see Expert Call Transcripts). Skip if unavailable. Otherwise use insider views on integration difficulty, customer overlap and cost structure to test the synergy assumptions, labelled as opinion and cited `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 5. Acquirer WACC
Compute the acquirer's WACC per Valuation Conventions §7, showing every input. It is the hurdle for the deal ROIC test in Step 12 and the capitalization rate for synergies. The tax rate `t` from that section is the pro forma tax rate throughout.

### 6. Standalone Projections (3 Years, Both Companies)
Build the projections yourself, year by year, with code where available (otherwise carefully by hand). They must carry interest and capital structure explicitly, so build every line:

- **Revenue:** company guidance for year 1 where given, then fade toward 2.5% long-term growth; by segment where the data allows. State the per-year growth rates.
- **Gross margin, SG&A, R&D, capex, D&A:** trailing three-year average percentage of revenue, adjusted for a clear trend and stated.
- **Interest expense and income:** LTM rates applied to projected debt and cash balances.
- **Tax:** rate `t` on pre-tax income.
- **Working capital:** operating NWC as a percentage of revenue, applied to the change in revenue.

**One capital-return policy for both the standalone and the pro forma case.** Default (skill default): dividends per share held flat and no share repurchases in either case, so the standalone share count stays at the latest diluted count. In the standalone case, free cash flow after dividends accumulates as cash earning the LTM yield on cash. In the pro forma case it repays acquisition debt first. If the user wants a buyback programme modelled, apply the same dollar repurchases in both cases. Never model buybacks on one side only: the comparison would then measure the buyback, not the deal.

Standalone acquirer EPS for years 1-3 is the baseline for accretion/dilution. If sourced consensus exists (see Consensus Estimates), show it beside the projections.

### 7. Transaction
All defaults from Valuation Conventions §10 unless the user overrides them.

- **Offer price** = unaffected target price × (1 + control premium). Base case at the default premium; show the two flanking premiums.
- **Target diluted shares at the offer price** (Valuation Conventions §2); equity purchase price; **transaction EV** via the EV bridge.
- **Implied multiples** on the target's LTM figures (Valuation Conventions §4), beside the target's own trading multiples and, where the user has uploaded `{target}_precedent_transactions.json` (or the Precedent Transactions HTML report) for the same `latest_calendar_quarter` and under 30 days old (Valuation Conventions §12), the precedent median read from it. Otherwise omit the precedent median and say so.
- **Consideration mix** at the default; show all-cash and all-stock.
- **Exchange ratio** = (offer price × % stock) ÷ acquirer price. New acquirer shares = exchange ratio × target diluted shares.
- **Target debt:** refinanced at close with the default call premium, unless the filing read in Step 4 shows it is portable.
- **Fees.** Advisory and transaction fees are expensed at close: they reduce pro forma equity on the closing balance sheet and are not in year 1-3 run-rate EPS. Financing fees are capitalized and amortized over the life of the new debt, inside interest expense.
- **New debt rate:** risk-free + 2.0% (skill default), five-year tenor.
- **Close:** start of projection year 1.

**Sources and uses** (the identity in Valuation Conventions §10, for a strategic buyer):

```
Uses    = equity purchase price
        + target debt refinanced, including call premium
        + advisory fees + financing fees

Sources = new acquirer shares issued (at the acquirer's price)
        + combined cash and marketable securities above the combined minimum cash
        + new debt (the balancing item)
```

Minimum cash for the combined company stays on the balance sheet and is never a source. Verify that sources equal uses.

**Financing check.** Compute pro forma net leverage at close and compare it with the acquirer's stated target from Step 4, or the default strategic ceiling. If the base mix breaches it, say so in the bottom line and show the stock percentage at which it is met (Valuation Conventions §11).

**Pro forma ownership:** acquirer holders and target holders, as percentages of pro forma shares.

### 8. Purchase Accounting
Using the purchase-accounting defaults in Valuation Conventions §10:
- Adjusted book value = target book value of net assets − target's existing goodwill.
- Intangible step-up and its annual amortization.
- Deferred tax liability on the step-up, at `t`.
- **Goodwill** (the balancing item) = equity purchase price − adjusted book value − step-up + deferred tax liability. The step-up reduces goodwill; the deferred tax liability increases it.

Verify: adjusted book value + step-up − deferred tax liability + goodwill = equity purchase price. Show the allocation as a bridge. Flag goodwill above about half of pro forma equity as an impairment risk.

### 9. Synergies
Cost synergies, phase-in and one-time cost to achieve at the defaults in Valuation Conventions §10. R&D synergies are zero unless the overlap found in Step 4 clearly supports them. Revenue synergies are off unless the user asks; if included, show them separately and haircut them.

Spread the cost to achieve over years 1-2. It is in GAAP EPS and excluded from adjusted EPS.

Sanity check: run-rate synergies as a percentage of target revenue and of combined operating expenses. Above about 5% of target revenue needs explicit justification. Cite the acquirer's disclosed synergy outcomes on past deals if the Step 4 reading found any.

### 10. Pro Forma Model (Years 1-3)
For each year, four columns: Acquirer standalone | Target standalone | Adjustments | Pro forma.

**Income statement adjustments:** phased synergies; cost to achieve; amortization of the intangible step-up; interest on new debt, including amortized financing fees; interest income foregone on cash used, at the LTM yield on cash; removal of interest on refinanced target debt; tax on all adjustments at `t`. Interest is treated as fully deductible, per the interest-deductibility assumption in Valuation Conventions §10: carry that caveat into the assumptions table.

**Pro forma shares in year t** = standalone acquirer shares in year t + new shares issued.

**Balance sheet at close:** combined assets, plus goodwill and the step-up, less cash used; new debt; target equity eliminated; new equity issued; advisory fees charged to equity. Verify that it balances.

**Leverage path:** pro forma net leverage at close and at the end of years 1-3 (Metrics Definitions §4), with free cash flow after dividends repaying acquisition debt.

### 11. Accretion / Dilution
For years 1-3:
- Standalone acquirer EPS, pro forma GAAP EPS, and pro forma cash EPS (adding back step-up amortization after tax). Accretion or dilution in dollars and percent for each.
- **Breakeven synergies** = `(standalone EPS − pro forma EPS excluding synergies) × pro forma shares ÷ (1 − t)`: the pre-tax synergies at which dilution is zero. Compare with the base synergy assumption.
- **Accretion test before synergies**, for the actual consideration mix: the inequality in Valuation Conventions §10. State both sides as percentages. The simple comparison of acquirer P/E with P/E paid is valid only for an all-stock deal: do not use it for a mixed or cash deal.
- **Contribution analysis:** each company's share of combined LTM revenue, EBITDA and net income against its pro forma ownership.

**Sensitivity grids** on year-2 GAAP EPS accretion, as heatmap tables (accretive green, dilutive red). The base case must be a cell in each grid and must match the headline.
1. Offer premium × percentage stock.
2. Run-rate synergies (0% to 200% of base) × offer premium.
3. Offer premium × cost of new debt.

### 12. Does the Deal Create Value?
Accretion is not value creation. State:
- **Deal ROIC** = `(target LTM NOPAT + after-tax run-rate synergies) ÷ (transaction EV + advisory fees + financing fees + cost to achieve)`, against the acquirer's WACC from Step 5. An accretive deal that earns less than WACC destroys value. Show ROIC without synergies as well.
- **Value of synergies** = after-tax run-rate synergies ÷ WACC, less the cost to achieve, against the premium paid in dollars. Who captures the synergies: the target's holders through the premium, or the acquirer's?
- Pro forma leverage against the acquirer's stated target or rating commitment.
- Antitrust overlap from the segment data, and integration risk.
- Whether this is a model exercise or a plausible deal.

## Output

Build the HTML report with code where available (otherwise carefully by hand), using the template above and the Report Rules. Sections, in order:

1. Title; meta line with the date, both closes and their date, and "Illustrative analysis: not a reported or announced transaction".
2. **Bottom-line block:** accretive or dilutive at the base assumptions, and whether the deal earns its cost of capital; three cited supports (year-2 accretion, breakeven against base synergies, deal ROIC against WACC); the assumption that would change the view.
3. **Summary table:** offer price and premium; transaction EV and EV/EBITDA; consideration and exchange ratio; EPS accretion for years 1-3; breakeven synergies; pro forma leverage at close; pro forma ownership; deal ROIC against WACC.
4. **Standalone profiles:** side by side, three years of history and three projected, on the acquirer's fiscal calendar.
5. **Transaction:** assumptions table (shared default, skill default, user override or named source for each line); sources and uses.
6. **Purchase price allocation.** Chart 1: waterfall of the bridge from adjusted book value to equity purchase price.
7. **Synergies:** run-rate by line, phase-in, cost to achieve.
8. **Pro forma income statement**, years 1-3.
9. **Pro forma balance sheet and leverage path.**
10. **Accretion / dilution:** EPS table, breakeven synergies, the accretion test, contribution analysis. Chart 2: grouped bars of standalone against pro forma EPS for years 1-3, with accretion labelled. Chart 3: horizontal 100% bars of each company's share of revenue, EBITDA and net income, against pro forma ownership.
11. **Sensitivities:** the three grids.
12. **Value creation:** the Step 12 assessment.
13. **Data and assumptions log:** series used for each company; lines marked not available; uploaded files used; expert-call sources if used.
14. **Next steps**, chosen from the findings (see Skill Map): for example `/precedent-transactions` to test the premium, `/credit` on the acquirer for leverage headroom, `/buyer-universe` on the target for competing bidders.

**Summary JSON file.** Deliver `{acquirer}_{target}_merger_model.json` as a second downloadable file artifact, in the format of Valuation Conventions §12 (`"skill": "merger_model"`), with both tickers recorded. Its `methods` entry is "Offer price per target share" with the three premium cases as low, base and high, basis "control". Put the consideration mix, exchange ratio, synergies, WACC, tax rate, EPS accretion by year, breakeven synergies, deal ROIC and pro forma leverage under `assumptions`, and any departure from the shared deal defaults under `deviations`.

Run the Final Checks before delivering. In addition, verify (in code where available): sources equal uses; the purchase price allocation foots; the closing balance sheet balances; pro forma net income equals the two standalones plus the listed adjustments; each grid's base cell equals the headline; the JSON file is valid and its figures match the report.

Deliver per the Delivery Requirement: the report as an `.html` file/artifact and `{acquirer}_{target}_merger_model.json` as a second file, and in chat only a short confirmation linking both files. Then summarize in a few lines: accretion or dilution by year, breakeven against base synergies, pro forma leverage and ownership, deal ROIC against WACC, and the defaults the user should review first.

Data sourced from Daloopa.
"""


@daloopa_mcp.prompt
def read_across(ticker: str) -> str:
    """Read-Across"""
    return f"""\
Build a read-across analysis from the latest earnings report of {ticker} to its suppliers, customers and peers.

When one company reports, it reveals information about the companies it buys from, sells to and competes with. This analysis takes the reporter's results, guidance and commentary and turns them into a ranked list of implications for related companies: direction, magnitude, confidence, and the KPI to watch at each related company's next report. The names that have **not yet reported** this cycle are the actionable ones.

This analysis owns outbound read-throughs (see Skill Map). Other analyses summarize in two or three lines and point here.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_PEERS_V2}
{_SOURCE_QUALITY_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_1}
{_MD_2}
{_MD_7}
{_EM_1}
{_EM_2}
{_EM_3}
{_EM_5}
{_EM_7}
{_EM_8}
{_EM_10}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Company Setup and Ingestion Gate
Run the standard company setup for the reporter. Then run the ingestion gate in Earnings Methods §1: confirm that the quarter being read across is in Daloopa, or work from the filed release with figures labelled "(per filing)", or stop.

The reporter's `latest_calendar_quarter` is the **reference quarter**. Record the filing date of its results release as the release date `D` (Earnings Methods §2).

### 2. Reporter's Results
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from the reference quarter (Metrics Definitions §1). If cash-flow items are pulled, run the year-to-date check in Metrics Definitions §2 first.
- Pull: revenue, gross margin, operating income and margin, diluted EPS; **segment and geographic revenue** (every segment is a potential channel); and the series that transmit to other companies, chosen with the KPI Taxonomy:

| Signal | What to pull | Travels to |
|---|---|---|
| Demand | Backlog, bookings, book-to-bill, RPO, units, shipments, volumes | Peers, suppliers |
| Pricing | ASP, price / mix, take rate, ARPU | Peers, customers |
| Spending | Capex, purchase obligations, R&D, content spend | Suppliers |
| Inventory | Inventory by stage where disclosed, days of inventory, channel inventory | Suppliers |

- **Guidance:** pull the guidance series for the next quarter and full year, plus the prior quarter's guidance for the same target periods. Pair guidance with actuals, and classify raise / cut / maintain, by Earnings Methods §5.

For every series compute year-over-year growth and the change in growth versus the prior quarter (percentage points for growth, bps for ratios), labelled "(calc.)".

### 3. Reporter's Commentary
Read the reference quarter's earnings call transcript in full, and the results press release, by the method in Earnings Methods §7. Take from them what management said about end-market demand, supply and lead times, pricing and input costs, capex and spending plans, inventory and channel, competition and share, and any supplier, customer or competitor named.

Use the capped fallback searches in that section only for a specific phrase in the prior quarter (for example to confirm that a capex plan changed).

Distill **8-15 reporter datapoints**: discrete, sourced facts, each tagged with the channel it travels through (supplier / customer / peer) and its type (number / guidance change / commentary). Numbers outrank commentary.

**Expert calls (optional, skip if unavailable):** per Earnings Methods §8. Use them only to identify or weight relationships, labelled as expert opinion and cited `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})` (see Expert Call Transcripts).

### 4. Identify the Related Set
Build the list from these sources, in this order:

1. **Knowledge base and prior work.** A knowledge-base supply-chain or industry file the user uploaded, if any (names only; every figure is pulled fresh), and a `/supply-chain` or `/comps` output (its HTML report or summary file) the user uploaded or pasted that passes the reuse rule (see Skill Map: same `latest_calendar_quarter`; otherwise build the set below).
2. **The reporter's 10-K.** Read Item 1 and the concentrations or segment note (Metrics Definitions §7) for named suppliers, customers and competitors.
3. **Peers** from `discover_companies(industry_id=...)`, by the peer rules in Peers. Reuse the `/comps` peer set where one was uploaded.
4. **Named counterparties** from the Step 3 transcript.
5. **Web search**, only to fill a gap, under Source Quality. Attribute each relationship.

A relationship that rests only on reasoning about the business model, with no filing, transcript or permitted source naming it, is labelled "inferred relationship" and capped at Low confidence.

Classify each related company:

| Category | Definition | What transmits |
|---|---|---|
| **Supplier** | Sells inputs, equipment or services to the reporter | Reporter's capex, purchase commitments, inventory build or draw, unit volumes |
| **Customer** | Buys the reporter's output | Reporter's pricing, supply availability, lead times, product roadmap |
| **Peer** | Competes for the same end demand | Reporter's end-market growth, pricing, share commentary, guidance tone |

Look up each candidate with `discover_companies`, one name per lookup, checking the returned name. Keep those Daloopa covers: target **8-12 names**. List private or uncovered names under "Not covered" with one qualitative line each.

### 5. Related Company Exposure
For each covered related company:
- Pull 8 quarters (12 where a year-over-year rate is shown for all 8) of revenue, gross margin, the segment exposed to the reporter, and the KPI that mirrors the reporter's datapoint (reporter's capex ↔ supplier's equipment bookings or backlog; reporter's units ↔ supplier's shipments; reporter's ASP ↔ peer's ASP; reporter's inventory ↔ supplier's inventory and receivables). Use the comparable-company tools (see Peers) for the common lines.
- Its latest guidance for the upcoming period.
- **Disclosed concentration:** read the concentrations note or Item 1 of the related company's latest 10-K for any statement naming the reporter or giving a largest-customer percentage.

**Exposure sizing. Three cases, and no others:**

| Case | What to show |
|---|---|
| **Disclosed** — the related company (or the reporter) states the relationship's size | The disclosed figure, cited. A dollar translation is allowed: disclosed share × the related company's reported revenue, labelled "(calc.)". |
| **Not disclosed, relationship confirmed** | Direction, plus a range labelled "assumption" with its basis in one line (for example "assumed 5-15% of segment revenue; the company lists the reporter among its principal customers without a figure"). No point estimate, no dollar figure, no percentage of the related company's guide. Confidence capped at Medium. |
| **Inferred relationship** | "Exposure not disclosed". Direction only. Confidence Low. |

Never multiply a reporter spending line by a share you chose in order to produce a dollar impact.

**Reported status.** Determine from filing dates whether each related company has released results for the reference quarter (Earnings Methods §2), and label the status "per Daloopa coverage as of {{date}}".
- **Already reported:** the read is a cross-check. Does what it reported agree with the reporter's datapoints?
- **Not yet reported:** the actionable set. Give its next report date only if the company has announced it.

Batch the calls and run the related companies in parallel.

### 6. Price Reaction
One batched `get_stock_prices` range around the reporter's release date `D`, for the reporter and every covered related company. Compute each move by the convention in Earnings Methods §3, and state the convention in the report.
- Show each related name's move and its move relative to the median of the related set.
- **Contamination:** flag any related name whose own results release falls inside the window, and exclude it from the median. Its move is about its own print.

A related name that already moved in line with the read has less left. One that has not moved, or moved the other way, is where the read has the most value.

### 7. Build the Read-Across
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

## Output

Produce one self-contained HTML report (see HTML Report Output), with the quarter tag in the `<head>` (Earnings Methods §10) set to the reference quarter. Suggested file name: `{ticker}_read_across_{{YYYYQn}}.html`, where `{{YYYYQn}}` is the reference quarter. This report compares companies, so its cross-company tables use calendar labels; the reporter's own results table uses its fiscal labels.

Report outline:
1. **Title and meta line**: "{{Company}} ({ticker}) — Earnings Read-Across", date, reference quarter (fiscal and calendar), release date, which documents were read in full.
2. **Bottom-line block**: the call is the single strongest read among not-yet-reported names (or that the print carries little information for anyone else); the three bullets are the cited reporter datapoints behind it; the flip line names what would change it.
3. **What {ticker} reported**: one results table (headline, segments and the transmitting series, 8 quarters with year-over-year sub-rows) and one guidance table (item, target period, prior guide, current guide, change). One commentary block.
4. **Reporter datapoints**: a prose table (`class="text"`) of the 8-15 datapoints with type, channel and source.
5. **Ranked read-across**: one table: rank, company, relationship, exposure (disclosed figure / assumed range / not disclosed), direction, magnitude, confidence, status, price move, relative move, watch item. Contaminated moves are marked.
6. **Suppliers, Customers, Peers**: per company, the datapoints linked, the mechanism and lag, the exposure evidence with citation, and the watch item. Peers add the end-market versus share-shift reading.
7. **Cross-check: names that already reported**: what the read implies, what the company reported, agree or not.
8. **Expert views** (only if used), **Not covered**, and **Caveats** (assumed ranges, inferred relationships, lag assumptions).
9. **Next steps**, then the footer.

**Charts**, inline SVG built with code where available (otherwise carefully by hand) per Charts in HTML Reports:
1. **Price reaction**: sorted horizontal bars of the move over the reaction window for the reporter and each related company, green or crimson by sign, not-yet-reported names marked, contaminated names shown in gray.
2. **The reporter's key transmitting metric** (for example capex or the relevant segment's revenue): bars for 8 quarters with a year-over-year growth line.

**Next steps.** Choose 2-3 (see Skill Map): for example `/earnings-prep` on the top not-yet-reported name, `/supply-chain` for the full relationship map, `/expert-synthesis` to test a low-confidence read.

Run the Final Checks in the Report Rules before delivering.

Deliver the report as a downloadable `.html` file artifact per the Delivery Requirement (no raw HTML in chat). In the short chat confirmation, give the two or three strongest reads among names that have not yet reported, each with direction, the datapoint behind it and the KPI to watch; any already-reported name whose results contradict the reporter; and where the price reaction suggests the market has or has not applied the read. A read built on an undisclosed exposure and management commentary is a hypothesis: label it that way. If the quarter carries little information for anyone else, say so.
"""


@daloopa_mcp.prompt
def reverse_dcf(ticker: str) -> str:
    """Reverse DCF"""
    return f"""Build a reverse DCF (market-implied expectations analysis) for {ticker}: the growth, margins and duration the current stock price implies, delivered as a self-contained HTML report plus a summary JSON file.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_PEERS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

The Valuation Conventions ("Conventions") define the share count, EV bridge, unlevered free cash flow (UFCF), WACC and discounting. This analysis uses them unchanged, so that it reconciles with `/dcf` (Step 5).

{_VC_1}
{_VC_2}
{_VC_3}
{_VC_5}
{_VC_6}
{_VC_7}
{_VC_8}
{_VC_9}
{_VC_12}
{_MD_1}
{_MD_2}
{_MD_4}
{_MD_7}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

A forward DCF asks what a company is worth and buries the answer in assumptions. A reverse DCF fixes the price and asks what the market has to believe. The output is a set of implied operating numbers to compare with history, guidance and peers. This analysis never produces a price target; `/dcf` gives the forward version.

### 1. Setup and Sector Gate
Run the standard company setup (see Standard Company Setup).

Apply the sector gate (Valuation Conventions §1) and state the outcome:
- **Banks, insurers and other balance-sheet financials:** the cash-flow solve does not apply. Report the one implied number that does: the sustainable ROE the price requires, from `P/TBV = (ROE − g) ÷ (cost of equity − g)` with cost of equity per Valuation Conventions §7 and `g` = 2.5%. Compare it with ROE over the last 12 quarters and with any stated ROE target, write a short report on that basis, and skip Steps 4-9.
- **REITs and pre-revenue companies:** stop and say the analysis does not apply.
- **Loss-making with revenue:** continue. The margin-held solves use a normalized margin (Step 6).

### 2. Data Pull
**Display window: 12 quarters. Pull window: 16 quarters** back from `latest_calendar_quarter` (Metrics Definitions §1), which supports LTM figures at the 12 displayed quarter-ends, the 3-year revenue CAGR, and the history in Step 9. Also pull annual revenue (`"{{year}}FY"`) for the fiscal year five years back, for the 5-year CAGR. Check cash flow items for year-to-date reporting first (Metrics Definitions §2).

- Revenue (total and by segment), gross profit, operating income (EBIT), D&A, stock-based compensation, interest expense and income, pre-tax income, income tax, net income
- Operating cash flow, capex, and the operating NWC components (Metrics Definitions §4)
- At each quarter-end: the EV bridge items (Valuation Conventions §3) and the share-count inputs (Valuation Conventions §2)

Compute, all "(calc.)":
- LTM revenue, EBIT margin, UFCF and **UFCF margin** (`UFCF ÷ revenue`, Valuation Conventions §6) at each displayed quarter-end. UFCF is after SBC by definition; show the margin with SBC added back as a reference row only.
- Revenue growth: latest quarter YoY, LTM YoY, 3-year CAGR, 5-year CAGR
- UFCF margin: LTM, 3-year average, and the high and low over the window

### 3. Market Inputs — the Fixed Point
- Latest close, and a 3-year price history in one range call (see Stock Price Conventions). Check the window for a split (Valuation Conventions §5).
- Beta and the risk-free rate (see Market Data).
- **Target EV** = the Valuation Conventions §3 bridge at the latest close, with diluted shares per Valuation Conventions §2.

### 4. Discount Rate and Terminal Growth
If the user has uploaded `{ticker}_dcf.json` (or the `/dcf` HTML report) for the same `latest_calendar_quarter` and under 30 days old (reuse rule in Skill Map, checks in Valuation Conventions §12), take its WACC, tax rate and terminal growth and say so. Otherwise build WACC per Valuation Conventions §7 and use the default terminal growth in Valuation Conventions §8.

These inputs are fixed for the whole solve. Do not tune them to make the implied numbers look reasonable.

### 5. The Valuation Function
One function produces every number in this report. It is the `/dcf` calculation with a parametric cash flow path:

```
EV_qe(path) = Σ t=1..H  UFCF_t ÷ (1 + WACC)^(t − 0.5)
            + [ UFCF_H × (1 + gT) ÷ (WACC − gT) ] ÷ (1 + WACC)^(H − 0.5)
EV(path)    = EV_qe(path) × (1 + WACC)^(days since quarter-end ÷ 365)

UFCF_t = Rev_t × m          Rev_0 = LTM revenue          gT = terminal growth
```

**Parametric path `(g, m, N)`**, with horizon `H = N + 5`:
- Years 1 to N: revenue grows at `g`.
- Fade years N+1 to N+5: growth in year N+k is `g + (gT − g) × k ÷ 5`, so growth equals `gT` in year N+5 and the terminal value continues at `gT`.
- UFCF margin is `m` in every year.

The discounting, terminal value and roll-forward are those of Valuation Conventions §8 and §5. State the mechanics in the report: a reader with a spreadsheet must be able to reproduce every implied number.

**Reconciliation check.** If a reusable `{ticker}_dcf.json` was uploaded and carries its five-year `revenue` and `ufcf` arrays and `ev_quarter_end` under `assumptions`, feed those arrays through `EV_qe` (H = 5, no fade). The result must equal its `ev_quarter_end` within 0.5%. If it does not, find the difference before solving and, if it cannot be removed, state the gap in dollars in the report. If only the HTML report was uploaded, run the check from its projection table and stated quarter-end EV where it shows them; if neither is available, say the check was not run.

**Solving.** Run the solves in code where available (otherwise carefully by hand, showing iterations) and report each converged value with the EV it reproduces (tolerance 0.1% of Target EV). Each solve has a feasibility gate; when a gate fails, write "not solvable on this basis" with the reason, and use the stated alternative. A bound returned by a failed solve is never reported as a finding.

| Solve | Unknown | Feasible when | Method |
|---|---|---|---|
| 6a | `g`, holding `m` and `N` | `m > 0` | Bisection on `g` between −10% and +60% (EV rises with `g` when `m > 0`) |
| 6b | `m`, holding `g` and `N` | always | Closed form: EV is linear in `m`, so `m = Target EV ÷ EV(g, 1, N)` |
| 6c | `N`, holding `g` and `m` | `m > 0` and `g > gT`, and `EV(N=0) < Target EV < EV(N=40)` | Bisection on `N` between 0 and 40 (EV rises with `N` only when `g > gT`) |

If the target lies above the upper bound of a feasible solve, report that the price cannot be justified within the bound ("no growth rate below 60% justifies the price at this margin").

### 6. Solve for the Implied Expectations

**Margin and growth held in the solves:**
- *Held margin* = LTM UFCF margin. If it is zero or negative, the held margin is the **normalized margin**: the 3-year average UFCF margin if positive, otherwise the peer median UFCF margin (Step 7), labelled as such. Say in the bottom line that the result rests on a margin the company has not yet earned.
- *Trend growth* = the lower of the 3-year revenue CAGR and LTM YoY growth. State which was used.

**6a. Implied revenue CAGR at the held margin.** Solve for `g` with `N = 10`, and again with `N = 5`. Report implied year-10 revenue in dollars, as a multiple of today's, and against any total addressable market the company itself cites.

**6b. Implied steady-state margin at trend growth.** Solve for `m` with `N = 10`. Translate it to an EBIT margin using LTM ratios: `EBIT margin ≈ (m + capex % − D&A % + ΔNWC %) ÷ (1 − t)`, labelled "(calc., approximate)".

**6c. Implied duration of above-terminal growth.** Solve for `N` at trend growth and the held margin. Below 3 years, the price implies growth is nearly over. Above 20, it implies a durability few companies have achieved. If `EV(N=0)` already exceeds the target, report that the price implies no growth period at all.

**6d. Value without growth.** `EV_no-growth = LTM UFCF ÷ WACC` (a zero-growth perpetuity). `Share of EV from future growth = 1 − EV_no-growth ÷ Target EV`. If LTM UFCF is negative, report 100% and say why.

### 7. Benchmark Each Implied Number
Express every comparison as a gap: "the price requires an 18.4% revenue CAGR for 10 years against 11.2% over the last 3 years, a 720bps gap".

- **Company history:** the growth and margin statistics from Step 2.
- **Guidance and long-term targets:** guidance series from `discover_company_series`, and the latest earnings call transcript or investor-day document read in full (Metrics Definitions §7). Use capped phrase searches only for what those do not cover ("long-term target", "financial framework", "total addressable market"). Targets are aspirations: check how the company performed against earlier ones.
- **Peers:** the peer set recorded in an uploaded `{ticker}_comps.json` (or `/comps` HTML report) for the same `latest_calendar_quarter` and under 30 days old, otherwise built as in Valuation Conventions §9 (see Peers). For each peer compute LTM growth, 3-year CAGR where history allows, and UFCF margin, on calendar-period labels. Outside industry forecasts follow Source Quality.
- **Expert calls (optional):** see Expert Call Transcripts, for views on demand durability, pricing power and competitive entry.
- **Consensus (if available):** implied near-term growth against consensus, with the source named (see Market Data, Consensus Estimates).

### 8. Implied-Expectations Grid
Hold `N = 10`. Rows: 7 revenue CAGRs centred on the 6a result, in 2-3 point steps. Columns: 6 UFCF margins centred on the held margin, in 2-3 point steps. Each cell is `EV(g, m, 10) ÷ Target EV − 1`. Cells near zero trace every combination the market could be believing.

Mark the current-trajectory cell (trend growth, LTM margin), the management-target cell if targets exist, and the best-peer cell. If the current-trajectory cell is deeply negative, the stock needs acceleration, margin expansion, or both.

### 9. How Expectations Have Moved
Recompute the 6a implied CAGR at six past dates: every second quarter-end over the last three years. At each date use that quarter-end close, that quarter's bridge and share count, and LTM revenue and held margin as of that quarter, with WACC held constant so the series isolates the change in expectations. Plot it against the LTM growth actually delivered at each date. This shows whether the stock moved because fundamentals changed or because belief about the future changed.

### 10. Verdict
Classify the implied expectations:
- **Beatable:** below what the company has already delivered and below credible guidance
- **Fair:** in line with the current trajectory; returns will come from execution, not re-rating
- **Demanding:** above company history, above peers, or needing a growth period few companies sustain

Support the verdict with the two or three widest gaps. State what has to happen operationally (which segment, which KPI, by when) and the earliest reported datapoint that will show whether it is happening.

Challenge the result:
- A low implied growth rate does not make a stock cheap if margins are at a cyclical high. Re-run 6a at the 3-year average margin and report both.
- A high implied growth rate does not make a short if the company has a record of exceeding it. Check the record.
- If more than 80% of EV depends on future growth, small changes in belief move the price a lot.
- Show the 6a result at WACC ± 1 point, so the reader sees how much rests on the discount rate.

## Output

One complete, self-contained HTML report built from the template above, generated from the same calculations that ran the solves (with code where available, otherwise carefully by hand), plus a summary JSON file.

Report outline:
1. Title "{{Company}} ({ticker}) — Reverse DCF: What the Price Implies", meta line, bottom-line block. The call is the verdict, stated as what the price requires against what the company has delivered; the bullets are the three widest gaps.
2. **Summary table:** each implied number beside its trailing counterpart and the gap; share of EV from future growth.
3. **The fixed point:** price and date, diluted shares and basis, every bridge item, Target EV, the WACC inputs, terminal growth, and whether they were read from an uploaded `/dcf` file. The reconciliation check result, if one was run.
4. **Method:** the valuation function, the fade formula, the feasibility gates and which solves passed.
5. **Historical baseline (12 quarters):** revenue, YoY growth, EBIT margin, UFCF, UFCF margin, and the SBC-added-back reference row.
6. **Implied revenue growth:** a table of benchmarks (implied 10-year, implied 5-year, trailing YoY, 3- and 5-year CAGR, management target, consensus if sourced, peer median, best peer) with each gap. **Chart 1:** sorted horizontal bars of those growth rates, the implied 10-year bar in gold.
7. **Implied margin:** the same comparison for UFCF and EBIT margin.
8. **Implied growth duration** and **value without growth**.
9. **Implied-expectations grid** as a heatmap table with the three marked cells.
10. **Peer comparison** table.
11. **How expectations have moved:** table of the six dates. **Chart 2:** two lines over those dates, implied CAGR and LTM growth delivered.
12. **WACC sensitivity** of the implied CAGR, the **verdict**, expert views if available.
13. **Next steps:** chosen from the findings, for example `/dcf` for the forward valuation, `/thesis-tracker` for the KPIs the price depends on, `/bull-bear` to frame what has to go right.

**Summary JSON file.** Write `{ticker}_reverse_dcf.json` per Valuation Conventions §12 and deliver it as a second downloadable file artifact. It has no price `methods`; record the implied values under `assumptions` (`implied_cagr_10y`, `implied_cagr_5y`, `implied_margin`, `implied_years`, `growth_share_of_ev`, `held_margin` and its basis, `verdict`). It must be valid JSON.

Run the Final Checks in Report Rules before delivering. For this analysis also verify, in the same code that ran the solves: each converged solve reproduces Target EV within tolerance; the grid cell at the 6a solution is zero; the reconciliation check passed or its gap is reported.

Deliver per the Delivery Requirement: the report as a downloadable `.html` file artifact (rendered where the client supports it) and `{ticker}_reverse_dcf.json` as a second downloadable file, never raw HTML or JSON source in chat. In the short chat confirmation, link both files and summarize: the verdict, the implied growth and margin against what the company has delivered, and how much of the enterprise value depends on growth that has not happened yet. If the price requires the company to outperform its own history and every peer, say plainly that expectations are demanding.
"""


@daloopa_mcp.prompt
def screen(tickers: str, criteria: str = "") -> str:
    """Screen"""
    return f"""\
Run an idea-generation screen across a universe of companies for long and short candidates.

- **Universe argument:** {tickers}
- **Criteria argument:** {criteria} (if blank: none given — use any criteria written into the universe argument; if there are none, run the default screens in Step 6)

`/inflection` finds what is changing inside one company. This analysis runs the same test across many companies and ranks them, so the analyst knows which three or four names deserve a full day of work. It is a filter: its output is a short list with reasons, and every candidate still needs the follow-up prompt named beside it.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_PEERS_V2}
{_MARKET_DATA_V2}
{_SKILL_MAP_V2}
{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Definitions and Conventions

Definitions come from the sections below; the steps say which to use, not how to compute them.

{_KPI_TAXONOMY_V2}
{_MD_1}
{_MD_2}
{_MD_4}
{_MD_7}
{_MD_9}
{_EM_5}
{_EM_7}
{_EM_10}
{_EM_11}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}

## Analysis Steps

### 1. Parse the Request
Split the arguments into:
- **Universe:** a list of tickers, or one seed company whose industry is to be screened (for example "NVDA industry", or a sector description that names a company).
- **Criteria** (optional): conditions the user states ("revenue accelerating and EV/EBITDA under 15x", "guidance raised last quarter", "shorts only").
- **Firm name**, if the user gave one (see Firm Attribution).

If the user gives only a sector or theme with no ticker ("semicap equipment"), ask for one representative company to seed the universe, or a ticker list. Do not assemble a universe from memory.

Derive a short **universe label** for the title (for example "Semicap", "US restaurants", "Custom 12 names").

### 2. Build and State the Universe
Do these in order. No screening data is pulled until the universe is stated.

1. **Candidates.**
   - Tickers given: look up each with `discover_companies`, one ticker per lookup, checking the returned name. Report any not found.
   - Seed given: look up the seed, take its `industry_id`, and list the industry with `discover_companies(industry_id=...)` (see Peers). Keep companies whose primary business matches the seed's; drop those for which it is a minor segment, and say which were dropped. A company from outside the list may be added only as a labelled out-of-industry addition with a one-line reason.
2. **Sector gate.** Classify every candidate by Valuation Conventions §1. Banks, insurers and other balance-sheet financials are screened on the financials metric set in Step 4 and ranked in their own table, never together with operating companies. REITs, pre-revenue and loss-making companies are flagged, and the multiples that do not apply to them show "n/m".
3. **Cap.** The default cap is 25 companies (the user may change it). If more qualify, make one preliminary pull of latest-quarter revenue for the candidates (`get_comparable_companies_fundamentals`), keep the 25 largest, and list the rest under "Universe exclusions" with the reason. This sizing pull is the only data pulled before the universe is stated.
4. **State the final universe** to the user: the names, the count, the sector-gate groups, and any exclusions. Then proceed.

**Anchor quarter.** Set it to the most common `latest_calendar_quarter` across the universe. A company whose latest quarter is earlier is screened on its own latest quarter and marked "one quarter behind, per Daloopa coverage as of {{date}}". Its older quarter is never compared silently against peers' newer one, and it is left out of universe medians.

For every company, note whether the user has uploaded or pasted a knowledge-base file or a recent Daloopa report or summary JSON file on it in this conversation (see Skill Map); mention these beside the candidates in Step 8.

### 3. Pull the Common Metric Set
- **Display window:** the latest 4 quarters per company in the tables. **Pull window:** 12 calendar quarters ending at the anchor quarter (Earnings Methods §11; Metrics Definitions §1). All periods are calendar quarters and all labels are calendar labels: this is cross-company work.
- **Common lines.** Use `discover_comparable_companies_metrics` to find the metrics the universe shares and `get_comparable_companies_fundamentals` to pull them: revenue, gross profit, operating income, net income, diluted EPS, operating cash flow, capex, D&A. For lines the common set lacks (debt, cash, marketable securities, shares), pull per company with `discover_company_series` (see Peers).
- **Year-to-date cash flows:** run the check in Metrics Definitions §2 on every company's cash-flow items before computing anything from them.
- **Guidance series** where they exist: revenue and EPS or margin guidance, with the prior quarter's guide for the same target periods.
- **Sector KPIs.** Choose 2-4 from the KPI Taxonomy and use the same ones for every company so they rank together. A KPI reported by fewer than half the universe goes in a secondary table and is not used for ranking.
- **Prices.** One batched `get_stock_prices` call for all `company_ids`, as a range covering the last 7 days (see Stock Price Conventions).
- **Currency.** For companies that report in another currency, compare ratios, growth rates and margins only (Metrics Definitions §9).

Run the companies in parallel. Process the results with code where available (otherwise carefully by hand) and carry every `id` through so table cells are cited (see Citation Requirements and Working with the Tools).

### 4. Compute Screening Metrics
All computed values are labelled "(calc.)". Definitions come from the shared conventions; this table says which to use, not how to compute them.

**Operating companies:**

| Metric | Definition |
|---|---|
| Revenue growth | Year over year, for each of the latest 4 quarters |
| Change in growth, and its score | Earnings Methods §11: latest growth minus the prior quarter's, in points, and that change ÷ the standard deviation of the company's own prior changes |
| Gross and operating margin, and change | Latest quarter, and the year-over-year change in bps, with its Earnings Methods §11 score |
| Incremental operating margin | Year-over-year change in operating income ÷ year-over-year change in revenue. **"n/m" when revenue declined.** |
| FCF margin | LTM levered FCF ÷ LTM revenue (Metrics Definitions §4) |
| KPI growth | Year over year, with the Earnings Methods §11 change and score, for each ranking KPI |
| Guidance direction | Step 5 |
| Market cap, EV | Valuation Conventions §2 and §3. A screen normally uses the reported-diluted fallback share basis for every company: say so in the table's source line. |
| EV/Sales, EV/EBITDA, P/E, FCF yield | LTM, per Valuation Conventions §4, including its not-meaningful rules |
| Growth-adjusted multiple | EV/Sales ÷ LTM revenue growth %, and EV/EBITDA ÷ LTM EBITDA growth %. "n/m" when growth is below 1% or negative. |

**Financials** (banks, insurers; own table): revenue and EPS growth with the Earnings Methods §11 change and score; return on equity; the sector KPIs from the KPI Taxonomy (net interest margin, efficiency ratio and credit costs for banks; combined ratio and book value per share growth for insurers); P/E and P/TBV. No gross margin, EBITDA, EV multiples or FCF.

Forward multiples are added only with sourced consensus (see Market Data, Consensus Estimates). Do not estimate forward numbers.

### 5. Guidance Direction
Classify each company's latest guidance as **Raised / Lowered / Maintained / Initiated / None**, under Earnings Methods §5 (5.2): raise and cut are defined only between two guides for the **same target period**, issued in consecutive quarters. A quarterly guide has no prior value for its period and is never "raised".

- Use guidance series where they exist, and record the size of the change ("FY revenue midpoint +2.1%").
- Where a company has no guidance series, mark it "None / not determinable" at this stage. Do not search documents for all 25 companies: the document check is done for candidates only, in Step 8.

### 6. Apply the Screens
**If the user gave criteria:** translate each into an explicit test on the Step 4 metrics, state the test as you read it, apply it, and report pass or fail per company. If a criterion needs data the screen does not have, say so and apply the rest.

**Otherwise run the default screens.** A company can appear in more than one. Thresholds are defaults.

| Screen | Test | Needs |
|---|---|---|
| 1. Accelerating growth | Change-in-growth score above the Earnings Methods §11 threshold, favorable direction, sustained (same direction for two consecutive quarters); stronger if a ranking KPI also scores | Any universe size |
| 2. Margin inflection | Operating-margin change score above the threshold, favorable, after flat or unfavorable changes in the prior two quarters | Any universe size |
| 3. Guidance movers | Raised (long list) and Lowered (short list), ranked by size of change | Any universe size |
| 4. Growth versus multiple | LTM growth and FCF margin both above the universe median while EV/EBITDA or EV/Sales is below it; ranked by growth-adjusted multiple | At least 8 companies with meaningful values |
| 5. Deteriorating quality (short candidates) | Growth decelerating for two consecutive quarters with a score beyond the threshold, operating margin down year over year, and a multiple above the universe median | At least 8 companies |

Screens 1 and 2 rank on each company's score against its own history, so a slow-growth sector and a volatile one are judged on the same footing. Growth-rate changes and ratio changes are ranked separately (Earnings Methods §11).

**Small universes.** With fewer than 8 companies in a group (the default in Earnings Methods §11), skip the median-relative screens and the composite rank for that group, state the universe size, and present the table with screens 1-3 only.

**Composite rank** (8 or more companies): the sum of each company's percentile ranks on change-in-growth score, operating-margin change score, FCF margin and inverse growth-adjusted multiple, with a guidance adjustment (Raised up, Lowered down). It sets the default sort of the main table. It is an ordering aid, and the report says so.

### 7. Data Coverage
List every company dropped or partly screened, with the reason: not found; fewer than the quarters needed to score a change ("insufficient history"); missing series for a ranking metric; one quarter behind; price unavailable. A company missing one metric stays in the table with that cell blank and is excluded only from the screens that need it.

### 8. Select Candidates
Pick the **top 3-5 long candidates** and the **top 3-5 short candidates**, or fewer: do not fill slots with weak names, and "no shorts pass" is a valid result. For each candidate, and only for candidates:
- **Why:** the specific numbers that put it on the list, cited.
- **False-positive check:** read the guidance and results sections of its latest results press release (Metrics Definitions §7; Earnings Methods §7) for the causes that fake a signal: an acquisition or divestiture, a 53-week period, currency, an easy comparison, a one-time item, a redefined KPI. If the acceleration is inorganic, say so and demote the name. If the company's guidance direction was "not determinable" in Step 5, settle it from the same read.
- **Follow-up prompt:** `/tearsheet` for an unfamiliar name, `/inflection` when the signal is a change in trend, `/bull-bear` or `/reverse-dcf` when it is a valuation gap, `/forensic` when the short case rests on quality of earnings.

## Output

Produce one complete, self-contained HTML report from the HTML Template per the Report Rules, with the anchor-quarter tag in the `<head>` (`<meta name="daloopa-quarter" content="{{anchor quarter, e.g. 2025Q3}}">`, Earnings Methods §10).

**Sortable table.** The ranked-universe table is a plain HTML table with a small inline vanilla-JS script that sorts rows when a header is clicked. This is the one script in the report (an exception to the no-JavaScript chart rule; it never calls any tool or endpoint); charts remain static SVG.
- Every `<td>` carries a numeric `data-sort` attribute (the raw number; empty when blank), so sorting never parses formatted text. Blank values sort last in both directions.
- Clicking a header toggles ascending and descending and marks the active column with an arrow.
- **DOM safety:** reorder existing rows with `appendChild()`; create the sort arrow with `createElement()` and set it with `textContent`. Never use `innerHTML`, `outerHTML` or `insertAdjacentHTML`. No external libraries.
- The table is fully readable with JavaScript disabled, pre-sorted by composite rank (or by change-in-growth score for a small universe).

Report outline:
1. **Title and meta line**: "Screen — {{Universe label}}", date, number of companies, anchor quarter, price date.
2. **Bottom-line block**: the call names the one or two companies that most deserve a full day of work and why, or says that nothing stands out; the three bullets are cited supporting numbers; the flip line says what would change the view.
3. **Long candidates** and **Short candidates**: prose tables (`class="text"`): rank, company, screens passed, why (key numbers, cited), false-positive check result, follow-up prompt. One commentary block.
4. **Ranked universe** (sortable, `class="wide"`): rank, company, revenue growth, change in growth (pts) and score, gross margin, operating margin, margin change (bps) and score, FCF margin, guidance, EV/Sales, EV/EBITDA, P/E, growth-adjusted multiple, composite. Split into two tables if it does not fit (growth and margins; valuation). Financials, if any, get their own table with their own columns.
5. **Screen results**: one sub-section per screen (or per user criterion): the test and thresholds used, the companies passing, ranked, with the deciding numbers. A screen skipped for universe size says so.
6. **Sector KPIs**: companies as rows, each KPI and its year-over-year growth as columns.
7. **Universe and data coverage**: how the universe was built (tickers given, or seed and `industry_id`), out-of-industry additions with reasons, exclusions, companies partly screened or one quarter behind.
8. **Method**: windows, the Earnings Methods §11 scoring, thresholds used, composite definition, share basis, price source and date.
9. **Next steps**, then the footer.

**Charts**, inline SVG with geometry computed by code where available, per Charts in HTML Reports:
1. **Change in growth by company**: sorted horizontal bars of the latest change in year-over-year revenue growth (points), green or crimson by sign, candidates marked. With more than 12 companies, show the six largest in each direction.
2. **Growth versus multiple** (8 or more operating companies): LTM revenue growth on the horizontal axis against EV/EBITDA (or EV/Sales) on the vertical, universe medians as dashed lines, long candidates green, short candidates crimson. Label only the candidates and the extremes, so the label-gap check in the Report Rules passes; every plotted company is in the ranked table.

**Next steps.** Choose 2-3 from the Skill Map: the follow-up prompt named beside each top candidate, plus `/industry` or `/comp-sheet` for a full side-by-side of the short list.

Run the Final Checks in the Report Rules before delivering.

**Delivery.** Follow the Delivery Requirement: deliver the report as an `.html` file/artifact, not as source in chat. In the short chat confirmation, give the top long and short candidates with the one number that earned each its place, the follow-up prompt for each, and which companies were dropped for missing data. Be selective: a screen that flags half the universe has found nothing, and if only one name stands out, name one. Say so when a cheap stock is cheap for a reason and when an accelerating one is already priced for it.
"""


@daloopa_mcp.prompt
def sotp(ticker: str) -> str:
    """SOTP"""
    return f"""Build a sum-of-the-parts (SOTP) valuation for {ticker}: segment multiples, conglomerate discount and stub analysis, delivered as a self-contained HTML report plus a summary JSON file.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_MARKET_DATA_V2}
{_SOURCE_QUALITY_V2}
{_PEERS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

The Valuation Conventions ("Conventions") define the share count, EV bridge and multiples; this analysis applies them to the target and to every peer alike. The Metrics Definitions cover pull windows, year-to-date cash flows, EBITDA and reading filings; the KPI Taxonomy covers operating KPIs.

{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}
{_VC_9}
{_VC_12}
{_MD_1}
{_MD_2}
{_MD_4}
{_MD_7}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

SOTP values each business as if it traded separately, then compares the total with the market price. It is useful when segments differ enough in growth, margin or capital intensity that one blended multiple misprices the whole.

### 1. Setup, Applicability and Sector Gate
Run the standard company setup (see Standard Company Setup).

**Segment discovery.** Use `discover_company_series` for the segment series (search "segment", then the names of the business lines once known), and read the segment note of the latest 10-K (Metrics Definitions §7). List the reportable segments exactly as the company reports them, with the name and definition of its segment profit measure.

- **Single reportable segment: stop.** Tell the user SOTP does not apply and suggest `/dcf` or `/comps`. Do not invent segments from product or geographic revenue lines that have no reported profit. Write no report.
- **Segment revenue but no segment profit:** continue, valuing those segments on EV/Sales only, and flag the lower confidence.

**Sector gate (Valuation Conventions §1), applied per segment:**
- An **operating segment** is valued as an enterprise value.
- A **financial segment** (lending, insurance, asset management, a captive finance arm) is valued as **equity**, on P/E or P/TBV of segment earnings or segment equity. Its funding debt and finance receivables are excluded from the consolidated bridge in Step 6, with the amounts stated.
- If **every** segment is financial, the whole SOTP is on an equity basis: there is no EV, no corporate-cost multiple on EBITDA, and no stub on EV. Say so.

### 2. Data Pull
**Display window: 8 quarters. Pull window: 12 quarters** back from `latest_calendar_quarter` (Metrics Definitions §1). Check cash flow items for year-to-date reporting (Metrics Definitions §2).

- **Per segment:** revenue; segment profit; segment D&A, capex and assets where disclosed; segment KPIs from the KPI Taxonomy row for that segment's business model
- **Consolidated:** revenue, operating income, D&A, stock-based compensation, net income; unallocated corporate costs, eliminations, and the company's reconciliation from total segment profit to consolidated operating income
- **Balance sheet (latest quarter-end):** every EV bridge item (Valuation Conventions §3); equity-method and other long-term investments; pension deficit; for a financial segment, its debt and finance receivables
- **Shares and price:** share-count inputs (Valuation Conventions §2) and the latest close (see Stock Price Conventions)

Compute LTM for every flow item. Reconcile, with code where available (otherwise carefully by hand): segment revenue plus eliminations equals consolidated revenue, and segment profit less corporate costs equals consolidated operating income. If either is off by more than 1%, find the missing line before continuing.

### 3. Segment EBITDA and Allocations
Segment EBITDA is rarely reported. Build it and label every allocation as an estimate.

- **D&A:** use disclosed segment D&A. If not disclosed, allocate consolidated D&A by segment assets, else by segment capex, else by revenue, labelled "(est., allocated by {{basis}})".
- **Segment EBITDA** = segment operating income + segment D&A.
- **Stock-based compensation:** the definition of EBITDA in Metrics Definitions §4 leaves SBC in as an expense. If the company's segment profit measure excludes SBC, allocate consolidated SBC by revenue and deduct it, so segment EBITDA is on the same basis as the peer EBITDA in Step 5. Show the before and after.
- **Corporate costs** stay on their own line. Do not spread them across segments.

Show a table per segment: LTM revenue, YoY growth, operating income and margin, D&A, EBITDA and margin, share of total revenue and of total EBITDA.

### 4. Pure-Play Peer Sets
`/comps` owns the company-level peer set (Valuation Conventions §9). SOTP needs something different, a pure-play set per segment, and states that this is a deviation and why.

For each segment choose 3-5 public companies whose business is predominantly that segment's activity:
- Find candidates from Daloopa, not from memory: look up one known pure play for the activity, take its `industry_id`, and list that industry with `discover_companies(industry_id=...)`. If the user has uploaded `{ticker}_comps.json` (or the `/comps` HTML report) for the same `latest_calendar_quarter` and under 30 days old, reuse names from its peer set where they fit and say so.
- At least about 70% of a peer's revenue comes from the comparable activity, and its business model matches (subscription or transactional, asset-heavy or asset-light), not just the end market.
- Prefer comparable scale and growth; note when the only pure plays are much smaller or faster-growing.
- If no true pure play exists, say so, use the closest set and widen the range.

Give one line per peer on why it was chosen. A wrong peer set is the main way SOTP produces a wrong answer.

### 5. Peer Multiples
For every peer pull the last 4 quarters ending at the common calendar quarter (Valuation Conventions §4, calendarization): revenue, operating income, D&A, net income, diluted EPS, and the full set of bridge items and share inputs. Get all peer prices in one `get_stock_prices` call.

Compute each peer's EV and multiples exactly as in Valuation Conventions §3 and §4, **on the same bridge used for the target in Step 6**. A short bridge for peers and a full bridge for the target would understate the peer multiples and then deduct the target's extra claims a second time. Apply the NM and statistics rules there.

**Valuation metric per segment:**
- Profitable, mature operating segments: EV/EBITDA
- High-growth or loss-making segments: EV/Sales
- Capital-intensive segments whose D&A burden differs widely from peers: EV/EBIT
- Financial segments: P/E or P/TBV (equity basis)

**Range per segment:** low = peer 25th percentile; high = 75th percentile; base = the median, moved within that range for the segment's growth and margin relative to the peers, with the adjustment and reason stated. A segment does not earn a premium multiple because management calls it a growth business: its reported growth and margins must earn it. Add NTM multiples only with sourced consensus (see Market Data), in separate columns.

### 6. Value Each Part and Bridge to a Share Price
- **Operating segments:** segment EV (low, base, high) = LTM segment metric × multiple.
- **Financial segments:** segment equity value = LTM segment earnings × P/E, or segment equity × P/TBV. Added after the bridge, not before.
- **Corporate costs:** a negative value = LTM unallocated corporate expense × the blended base EV/EBITDA multiple (segment-EBITDA-weighted). A standalone segment would carry some of this cost itself; show the result with 100% and with 50% capitalized.
- **Non-operating assets and claims:** the Valuation Conventions §3 bridge in reverse, item for item, including the stated adjustments. Listed equity stakes at market value (shares held × price, with the filing cited for the count); unlisted and equity-method investments at carrying value, labelled; a tax haircut on any stake where a sale would trigger a material gain, with the rate stated. Debt and receivables belonging to a financial segment are excluded here because that segment was valued as equity.

Bridge, shown for low, base and high:
1. Sum of operating segment EVs
2. Less capitalized corporate costs = operating EV
3. Reverse bridge (Valuation Conventions §3) = equity value of the operating businesses
4. Plus equity value of financial segments = total equity value
5. Divided by diluted shares (Valuation Conventions §2, at the implied price) = SOTP value per share

### 7. Conglomerate Discount and Stub Analysis
**Discount.** `1 − latest close ÷ SOTP base value per share`. A negative figure means the stock trades above its parts. Also compare the consolidated LTM EV/EBITDA with the segment-EBITDA-weighted peer multiple.

**Stub.** "Current EV" is the company's EV from the Valuation Conventions §3 bridge at the latest close, the same bridge and the same exclusions as Step 6, less the equity value of any financial segments. For each operating segment in turn:
- `Stub value = current EV − (base EV of all other operating segments − capitalized corporate costs)`
- `Implied multiple = stub value ÷ that segment's LTM metric`

Report which segment the market is implicitly valuing at zero, below zero, or well below its peer range. Run the stub the way a skeptic would: value the highest-quality segment at its peer median and see what is left for the rest.

**Is the discount justified?** Not every discount is an opportunity. Check for shared costs a breakup would expose, tax leakage on a sale or spin, a record of redeploying cash from the strong segment into the weak one, intersegment revenue that would not survive separation, and a controlling holder or structure that makes separation unlikely.

Evidence comes from the segment note and Item 1 already read, then at most a few phrase searches, one phrase and one quarter per call (see Document Search and Reading): "strategic review", "spin-off", "strategic alternatives", "intersegment".

**Expert calls (optional):** see Expert Call Transcripts, for how dependent the segments are on each other and whether one could stand alone.

**Catalyst.** Name the specific event that would force the market to value the parts (spin, sale, partial IPO, better segment disclosure, activist involvement, the weak segment reaching breakeven), whether there is evidence it is in motion, and how long the discount has persisted. A discount with no catalyst can last indefinitely. Outside precedents follow Source Quality.

### 8. Sensitivity
- **Multiple grid:** for the two largest segments, segment A's multiple in rows and segment B's in columns, each cell the SOTP value per share. Mark the base case and the current price.
- **Contribution table:** each part's base value per share and share of the total. If one segment is more than 70% of the value, say that this is in effect a single-business valuation and the multiple on that segment is the whole question.

## Output

One complete, self-contained HTML report built from the template above, generated from the pulled data (with code where available, otherwise carefully by hand), plus a summary JSON file.

Report outline:
1. Title "{{Company}} ({ticker}) — Sum-of-the-Parts Valuation", meta line, bottom-line block. The call states SOTP value against the price and whether there is a real SOTP argument; the bullets are the mispriced segment, its stub multiple against peers, and the discount.
2. **Summary table:** SOTP value per share (low, base, high), current price, implied discount or premium.
3. **Segment financials (8 quarters plus LTM):** revenue, YoY growth, segment profit, margin and key KPIs per segment.
4. **Segment EBITDA build:** the Step 3 table with allocation bases, estimates labelled, and the reconciliation to consolidated.
5. **Peer sets and multiples:** one table per segment (peer, why chosen, EV, the chosen multiple, LTM growth, margin), with median, quartiles and `n`.
6. **Segment valuation:** each part's metric, LTM value, multiple (low, base, high), value, base value per share and share of total.
7. **Valuation bridge** for low, base and high. **Chart 1:** waterfall of the base bridge per share, with a line at the current price. **Chart 2:** range bar of low to high SOTP value with the base marked, against the current price.
8. **Conglomerate discount**, **stub analysis** table (segment, value of everything else, stub value, implied multiple, peer range), **is the discount justified**, **catalysts**.
9. **Sensitivity** grid as a heatmap table, contribution table, expert views if available, key assumptions and risks (peer selection, allocations, corporate-cost treatment, stake valuation).
10. **Next steps**, chosen from the findings: for example `/activism` if the discount has no catalyst, `/football-field`, `/comps`.

**Summary JSON file.** Write `{ticker}_sotp.json` per Valuation Conventions §12 and deliver it as a second downloadable file artifact, with one `methods` entry "SOTP" (low, base, high per share, `"basis": "minority, LTM"`), and under `assumptions` each part's metric, multiple and value, the corporate-cost treatment, and each segment's peer set. It must be valid JSON.

Run the Final Checks in Report Rules before delivering. For this analysis also verify, with code where available: the segment reconciliations in Step 2 hold; the bridge foots to the value per share at low, base and high; target and peer EVs use the same bridge items; the stub values plus the other parts sum to current EV.

Deliver per the Delivery Requirement: the report as a downloadable `.html` file artifact (rendered where the client supports it) and `{ticker}_sotp.json` as a second downloadable file, never raw HTML or JSON source in chat. In the short chat confirmation, link both files and summarize SOTP value against the current price, which segment the market is undervaluing or assigning no value, and whether a real catalyst exists. Be direct about weak points: if the discount depends on a generous multiple for one segment, or on allocations you had to estimate, say so. If the parts are worth no more than the whole, say there is no SOTP argument for the stock.
"""


# --- /bom ---------------------------------------------------------------------
# Skill-specific CSS, JavaScript and SVG scaffold for the BOM dashboard. Plain
# strings (not f-strings), interpolated into the prompt below.

_BOM_EXTRA_CSS = """\
```css
.toolbar { text-align: right; }
.toolbar button { font: inherit; font-size: var(--fs-small); padding: 6px 12px; border: 1px solid var(--mid-gray); background: #fff; color: var(--navy); border-radius: 4px; cursor: pointer; }
#bom-table th[data-sortable], [data-detail] { cursor: pointer; }
#appendix .detail { display: none; }
#overlay { position: fixed; inset: 0; background: rgba(27, 42, 74, 0.55); display: none; z-index: 10; overflow-y: auto; padding: 32px 16px; }
#overlay.open { display: block; }
#overlay-panel { background: #fff; max-width: 960px; margin: 0 auto; padding: 20px 28px 28px; position: relative; }
#overlay-panel .detail { display: block; }
#overlay-close { position: absolute; top: 10px; right: 14px; font: inherit; font-size: var(--fs-h3); border: 0; background: none; color: var(--dark-gray); cursor: pointer; }
@media print { .toolbar, #overlay { display: none !important; } #appendix .detail { display: block; break-inside: avoid; } }
.xv-part, .xv-label { cursor: pointer; outline: none; }
.xv-part.xv-on > use:not([href^="#d-"]) { stroke: #C5A55A; stroke-width: 2.5; stroke-dasharray: none; }
.xv-label.xv-on polyline, .xv-label.xv-on circle { stroke: #C5A55A; stroke-width: 2.2; }
```
"""

_BOM_SCRIPT = """\
```javascript
// Sorting reorders the existing rows; opening detail moves an existing static section. No HTML is built in script.
function sortTable(table, col, numeric) {
  var body = table.tBodies[0], dir = table.getAttribute("data-dir") === "asc" ? "desc" : "asc";
  var rows = Array.prototype.slice.call(body.rows).filter(function (r) { return !r.hasAttribute("data-fixed"); });
  var fixed = Array.prototype.slice.call(body.rows).filter(function (r) { return r.hasAttribute("data-fixed"); });
  var key = function (r) {
    var c = r.cells[col], v = c.getAttribute("data-sort") || c.textContent;
    return numeric ? parseFloat(v) || 0 : v.toLowerCase();
  };
  rows.sort(function (a, b) { var x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * (dir === "asc" ? 1 : -1); });
  rows.concat(fixed).forEach(function (r) { body.appendChild(r); });   // "Other" and "Unallocated" stay last
  table.setAttribute("data-dir", dir);
}
function openDetail(id) {
  var sec = document.getElementById(id);
  if (!sec) return;
  closeDetail();
  document.getElementById("overlay-panel").appendChild(sec);
  document.getElementById("overlay").classList.add("open");
}
function closeDetail() {
  var sec = document.getElementById("overlay-panel").querySelector(".detail");
  if (sec) document.getElementById("appendix").appendChild(sec);
  document.getElementById("overlay").classList.remove("open");
}
document.addEventListener("DOMContentLoaded", function () {
  var table = document.getElementById("bom-table");
  Array.prototype.forEach.call(table.tHead.rows[0].cells, function (th, i) {
    if (!th.hasAttribute("data-sortable")) return;
    th.addEventListener("click", function () { sortTable(table, i, th.getAttribute("data-sortable") === "num"); });
  });
  var openers = document.querySelectorAll("[data-detail]");            // table rows, bar segments, exploded-view parts and labels
  Array.prototype.forEach.call(openers, function (el) {
    el.addEventListener("click", function () { openDetail(el.getAttribute("data-detail")); });
    el.addEventListener("keydown", function (ev) { if (ev.key === "Enter") openDetail(el.getAttribute("data-detail")); });
  });
  var pairs = document.querySelectorAll(".xv-part, .xv-label");        // hover links a part with its label
  Array.prototype.forEach.call(pairs, function (el) {
    var set = function (on) {
      Array.prototype.forEach.call(document.querySelectorAll('[data-id="' + el.getAttribute("data-id") + '"]'),
        function (m) { m.classList.toggle("xv-on", on); });
    };
    el.addEventListener("mouseenter", function () { set(true); });  el.addEventListener("mouseleave", function () { set(false); });
    el.addEventListener("focus", function () { set(true); });       el.addEventListener("blur", function () { set(false); });
  });
  document.getElementById("overlay-close").addEventListener("click", closeDetail);
  document.getElementById("overlay").addEventListener("click", function (ev) { if (ev.target === this) closeDetail(); });
  document.addEventListener("keydown", function (ev) { if (ev.key === "Escape") closeDetail(); });
  window.addEventListener("beforeprint", closeDetail);
  document.getElementById("print-btn").addEventListener("click", function () { window.print(); });
});
```
"""

_BOM_XV_SMARTPHONE = """\
Footprint 120 × 240, rx 16. E = 532. Layers: display F = 40, internals F = 250, enclosure F = 460.

**Silhouettes (part-space), reusable for any phone:**

```html
<defs>
  <rect id="s-slab" x="0" y="0" width="120" height="240" rx="16"/>                    <!-- display and enclosure -->
  <g id="d-display"><rect x="5" y="5" width="110" height="230" rx="12" fill="#FFFFFF" opacity=".14"/><rect x="45" y="11" width="30" height="8" rx="4" fill="#0F1830"/></g>
  <g id="d-encl"><rect x="6" y="6" width="108" height="228" rx="11" fill="#ADB5BD"/><rect x="10" y="10" width="46" height="46" rx="9" fill="#F1F3F5" stroke="#6C757D" stroke-width="1"/></g>
  <rect id="s-cam" x="8" y="8" width="50" height="50" rx="10"/>                        <!-- rear camera module -->
  <g id="d-cam"><circle cx="22" cy="22" r="9" fill="#343A40"/><circle cx="44" cy="22" r="9" fill="#343A40"/><circle cx="33" cy="43" r="9" fill="#343A40"/><circle cx="22" cy="22" r="4" fill="#6C757D"/><circle cx="44" cy="22" r="4" fill="#6C757D"/><circle cx="33" cy="43" r="4" fill="#6C757D"/></g>
  <path id="s-board" d="M62,6 H114 V152 H88 V62 H62 Z"/>                              <!-- L-shaped logic board -->
  <g id="d-board"><rect x="66" y="48" width="14" height="10" fill="#CED4DA" stroke="#6C757D" stroke-width=".8"/><rect x="92" y="140" width="18" height="8" fill="#CED4DA" stroke="#6C757D" stroke-width=".8"/></g>
  <rect id="s-ap"   x="68" y="10" width="40" height="36" rx="2"/>                      <!-- processor, on the board -->
  <rect id="s-dram" x="91" y="52" width="20" height="38" rx="1.5"/>                    <!-- memory chips, on the board -->
  <rect id="s-nand" x="91" y="96" width="20" height="38" rx="1.5"/>
  <rect id="s-batt" x="8" y="66" width="74" height="124" rx="8"/>
  <g id="d-batt"><rect x="14" y="72" width="62" height="112" rx="5" fill="none" stroke="#ADB5BD" stroke-width="1"/><path d="M36,128 h18 M45,119 v18" stroke="#ADB5BD" stroke-width="2" fill="none"/></g>
  <rect id="s-spk" x="8" y="198" width="50" height="34" rx="4"/>
  <g id="d-spk"><path d="M16,206 h34 M16,212 h34 M16,218 h34 M16,224 h34" stroke="#ADB5BD" stroke-width="1.5"/></g>
  <rect id="s-hap" x="64" y="198" width="48" height="34" rx="4"/>
</defs>
```

**Guides and ghost footprint:**

```html
<line x1="324.2" y1="160" x2="324.2" y2="580" stroke="#ADB5BD" stroke-width="1" stroke-dasharray="3 5"/>
<line x1="635.9" y1="100" x2="635.9" y2="520" stroke="#ADB5BD" stroke-width="1" stroke-dasharray="3 5"/>
<use href="#s-slab" transform="translate(0,8) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="none" stroke="#CED4DA" stroke-width="1" stroke-dasharray="4 4"/>
```

**Draw order:** enclosure → camera → board → processor → DRAM → NAND → battery → speaker → haptic engine → display.

**A costed, mounted part** (DRAM, 22.3% of BOM, thickness 3, lifted 3 onto the board):

```html
<g class="xv-part" data-id="dram" data-detail="detail-c8" tabindex="0">
  <title>DRAM, 12GB LPDDR5X: $145 est., 22.3% of BOM</title>
  <use href="#s-dram" transform="translate(0,0) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#0F1830"/>
  <use href="#s-dram" transform="translate(0,-1) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#0F1830"/>
  <use href="#s-dram" transform="translate(0,-2) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#0F1830"/>
  <use href="#s-dram" transform="translate(0,-3) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#1B2A4A" stroke="#0F1830" stroke-width="1"/>
</g>
```

**An unsourced part** (battery, thickness 8): eight `<use>` copies at `translate(0,8)` … `translate(0,1)` with `fill="#CED4DA"`, then the top face with `fill="#F1F3F5" stroke="#6C757D" stroke-width="1" stroke-dasharray="4 3"`, then `<use href="#d-batt" …>`.

**Its label** (anchor at part-space (106, 66), lift 3 → screen (566.6, 333.0); right column, slot y = 370):

```html
<g class="xv-label" data-id="dram" data-detail="detail-c8" tabindex="0">
  <polyline points="566.6,333.0 654,370 684,370" fill="none" stroke="#4A6FA5" stroke-width="1.2"/>
  <circle cx="566.6" cy="333.0" r="3" fill="#FFFFFF" stroke="#4A6FA5" stroke-width="1.5"/>
  <text x="692" y="362" text-anchor="start" font-size="13" font-weight="700" fill="#1B2A4A">8. DRAM, 12GB LPDDR5X</text>
  <text x="692" y="377" text-anchor="start" font-size="11" fill="#6C757D">Samsung, SK hynix, Micron</text>
  <text x="692" y="392" text-anchor="start" font-size="12" fill="#343A40"><tspan font-weight="700">$145 est.</tspan> · 22.3% of BOM</text>
</g>
```

(The dollar figures above illustrate the markup only. Every number in your view comes from your component table.)

**Anchors used** (part-space): display (100, 40) R; camera (20, 46) L; board (101, 144) R; processor (100, 22) R; DRAM (106, 66) R; NAND (106, 110) R; battery (40, 140) L; speaker (26, 215) L; haptic engine (84, 215) L; enclosure (22, 196) L.
"""


@daloopa_mcp.prompt
def bom(ticker: str, product: str = "", teardown_data: str = "") -> str:
    """BOM"""
    return f"""\
Build an interactive bill-of-materials (BOM) dashboard for {ticker}: one physical product broken into its components, mapping suppliers, estimated unit costs, share of BOM and gross margin sensitivity, with an exploded view.

- Ticker: {ticker}
- Product: {product} (if blank: not given — choose it per Step 2 and state which product you picked and why)
- Teardown data supplied by the user: {teardown_data} (if blank: none passed as an argument — use any component cost table the user uploaded or pasted in this conversation; otherwise research costs per Step 4)

This analysis breaks one physical product (an iPhone 17 Pro, a Model Y, a PlayStation 5) into its components: who supplies each, what it is estimated to cost per unit, how much of the BOM it is, and how a change in that cost flows to the company's gross margin and EPS. `/supply-chain` maps company-to-company relationships; this analysis is product-level.

**Two kinds of data, kept visibly separate throughout:**
- **Component costs are not in Daloopa.** Companies do not disclose them. They come from third-party teardown estimates. Every cost is an estimate, labelled "est." with its source and date.
- **Daloopa provides the reported side:** the target's product revenue, units, price and gross margin, and each public supplier's revenue, margin, pricing series and customer concentration. These carry citations (see Citation Requirements).

**What to expect from public data.** Line-item teardown costs for recent products are mostly behind paywalls (TechInsights, Counterpoint, Fomalhaut). What reaches the open web is usually a handful of headline components relayed by the press. For a current-generation product this analysis therefore often produces a **key-component cost analysis with an explicit unallocated remainder**, not a full BOM. That is still useful, since the costed components are usually the ones that move margin, but the report says plainly how much of the BOM is costed. Do not pad the gap.

**User-supplied teardown data (preferred when given).** If the user uploaded or pasted a component cost table (for example an export from a teardown subscription), use it as the primary cost source: read it, map its rows to components, record it in Sources as "user-supplied: {{description}}, {{date if given}}", and still label every cost "est.". Use web research only to fill gaps and cross-check. Never reproduce more of a paid dataset than the report needs.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_SOURCE_QUALITY_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_1}
{_MD_7}
{_MD_9}
{_VC_2}
**Tax rate** (for the EPS effect): LTM income tax ÷ LTM pre-tax income, clamped to 15%-30%; outside that range or with a pre-tax loss, use the statutory rate and say so.

{_VC_12}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Output Shape

Two files:
1. A single self-contained HTML dashboard, `{{TICKER}}_{{PRODUCT_SLUG}}_bom.html`.
2. Its data file, `{{TICKER}}_{{PRODUCT_SLUG}}_bom.json`, delivered as a **second downloadable file artifact** (see Valuation Conventions §12 for how summary files are downloaded and later uploaded). It holds every reported figure with its `id` and every cost with its value, basis, source and date, plus `"skill": "bom"`, `"ticker"`, `"product"`, `"configuration"`, `"generated"` (YYYY-MM-DD) and `"latest_calendar_quarter"` so a later prompt can find and date it. It must be valid JSON.

The same data is also **embedded in the HTML** as an inert `<script type="application/json" id="bom-data">` block, so the data travels with the report. Nothing reads it to build content.

**Everything a reader can cite is static HTML or inline SVG**, generated from the data (with code where available, otherwise carefully by hand): the bottom line, exploded view, tables, charts and each component's detail section. It reads and prints with JavaScript off.

**JavaScript only adds behaviour** to that markup: sorting the component table, hover-linking the exploded view's parts and labels, and opening a component's detail section in an overlay. It builds no content. The script is in Step 11, and it is the only script the report may contain. The HTML Report Output rules still apply in full: no React, no frameworks, no code that calls MCP tools, APIs or any URL. You call the Daloopa tools yourself and the HTML carries the finished data.

## Analysis Steps

### 1. Company Setup

Run the standard company setup. If the user uploaded a knowledge-base `supply-chain.md` for {ticker}, use it as a list of suppliers to confirm against the teardown. If the user has uploaded `{ticker}_supply_chain.json` (or the Supply Chain HTML report) for the same `latest_calendar_quarter` and under 30 days old, read it and reuse its supplier financials under the reuse rule (see Skill Map; Valuation Conventions §12), saying which figures came from it; otherwise pull them in Step 5.

### 2. Product Selection

The product and any teardown data are given above; the user may also have uploaded an image for the exploded view.

- **Product given**: use it. If it names a line rather than a model ("iPhone"), pick the current flagship model with the best teardown coverage and state the choice.
- **Product omitted**: choose the company's largest hardware product by revenue (Step 3), then the current-generation model within it with the best teardown coverage. State in the report and in your final message which product you picked and why.
- **No physical product**: tell the user this BOM analysis applies only to companies with a physical product, suggest `/unit-economics`, and stop.

Fix the **configuration** (storage, trim, region) now. The BOM, the list price and the exploded view all refer to this one configuration.

`PRODUCT_SLUG` is the product name in lowercase with spaces and punctuation replaced by hyphens (`iphone-17-pro`).

### 3. Target Financials from Daloopa

Display window: 8 quarters. Pull window: 12 quarters, so LTM figures and year-over-year comparisons exist wherever they are shown (Metrics Definitions §1). Discover series without a period filter first (see Working with the Tools).

Pull:
- **Company level**: revenue, cost of revenue, gross profit, operating income, net income, diluted EPS, pre-tax income and tax expense.
- **Product or segment level**: revenue and, if disclosed, gross margin for the product line or the segment that contains it.
- **Volume and price**: units, shipments or deliveries, and ASP or revenue per unit (the Hardware, Semiconductors and Autos rows of the KPI Taxonomy).
- **Cost-side disclosures**, where they exist as series: warranty expense, inventory, purchase commitments. Otherwise read them in the filings (Step 4) or record "not disclosed".

Compute LTM revenue, gross profit, gross margin and EPS. The effective tax rate follows the tax-rate rule above and the diluted share count follows Valuation Conventions §2.

**Price: two different numbers for two jobs.**
- **List price of the stated configuration**, from the company's own site or launch release, with its date. This is the price for the BOM-implied margin, because the BOM is for that configuration.
- **Blended revenue per unit** = product-line revenue ÷ product-line units, "(calc.)". This is a cross-check and a gauge of channel margin and mix; it is normally below list. Show both and never mix them in one calculation.

**Units: say which level you have.**
- **Model-level units** exist only if a credible source publishes a model mix. Then model units = product-line units × model share, cited and labelled "est.".
- **Otherwise use product-line units** and label every result built on them an **upper-bound proxy**: the BOM is for one model, so line-level units overstate that model's effect.
- **Product-line units** are the reported figure if the company discloses one; otherwise a third-party shipment estimate under the source rules, labelled as an estimate.
- **A model on sale for fewer than four quarters** has no trailing units. Use the prior generation's first-year units, or the line's LTM units, as a stated proxy.

Record which path was used in Data Quality; it determines how much weight the margin and sensitivity math can bear.

### 4. Component Costs

If the user supplied teardown data, load it first and use the web only for gaps. Otherwise costs come from web research (see Source Quality).

Sources, in order of preference: teardown and cost-analysis firms (TechInsights, Counterpoint, Fomalhaut, Omdia, TrendForce); Tier-1 press reporting those estimates; trade press with original reporting. iFixit identifies parts and suppliers but generally does not estimate cost.

- **Relayed estimates.** The primary firms are paywalled, so their figures usually arrive through another outlet. A figure is usable when the outlet names the primary firm and the figure is specific. Cite it as "{{primary firm}} estimate, as reported by {{outlet}}, {{date}}". An outlet's own unsourced number is not an estimate: exclude it and list it under excluded figures.
- **Pages you cannot open.** Label the fact "from search summary; page not opened" and say in Data Quality that no primary page was read. Do not work around a block.

For each component capture: name, subsystem, supplier(s), estimated unit cost, basis (sourced / derived / user-supplied), source and date, and which configuration the estimate covers. Aim for 12-25 line items covering at least 85% of the BOM, with the tail grouped as "Other components". Where public data does not reach that, report what is sourced and the costed share, and move on.

**Rules for estimates:**

| Situation | What to do |
|---|---|
| Two like-for-like estimates disagree (same component, configuration, period) | Show the range, list both sources, use the midpoint |
| Estimates that are not like-for-like (different configuration, date or method; sourced vs. derived) | Do not average. Use the best-matched one, show the others as a range, say why |
| A total is published but line items are not | Use the total; allocate only to components with their own estimate; the rest is "Unallocated (no line-item estimate)" |
| Line items and percentage shares are published but no dollar total | Derive it: `total = a sourced line-item cost ÷ that item's published share`. Label it "derived (calc.)" and list every derivation with its result. Use the one whose dollar figure and share come from the same source and period; show the spread as the range; do not take a midpoint that an outlier would distort. A component known only by its share is then `share × derived total`, labelled "est., derived" |
| A component with neither a dollar estimate nor a published share | It stays in "Unallocated". Never invent a line-item cost |
| The newest teardown is for an older generation or over ~18 months old | Use it and flag it prominently: memory and display pricing move materially |
| No credible estimate at all | Say so, produce the reported-side analysis only, and draw the exploded view entirely in the unsourced style or omit it |

Also capture, if published, assembly and test cost and prior-generation estimates (Step 8).

**Sourcing status** per component (single, dual or multi source) comes from the teardown and from the target's own filings. Read Item 1 and Item 1A of the latest 10-K (Metrics Definitions §7); use a phrase search only for what those sections do not answer, in filing wording such as "single or limited sources" or "custom components", one phrase per call.

### 5. Supplier Financials from Daloopa

**Limit the set** to the suppliers of the top 6-8 components by BOM share, costed components first. Look each one up with its own `discover_companies` call and confirm the returned name.

For those with coverage: display 8 quarters, pull 8 (revenue, gross profit, gross margin as "(calc.)"; LTM revenue at the latest quarter only). Also pull:
- The segment that contains the component, if reported.
- **A pricing series**, if one exists (ASP, price per unit, bit shipments). State the basis of every series you use: level or change, sequential or year-over-year, and the unit. If the basis cannot be established from the series name or the filing, drop the series and say so.
- **Customer concentration**: read the supplier's concentrations note for the share of its revenue from the target, or its largest customer.

Suppliers that are private or not covered stay in the BOM with teardown data only, marked "not covered". List any covered supplier you chose not to pull.

**Expert calls (optional).** Call `get_expert_call_transcripts(company_id)` for the target (see Expert Call Transcripts; if unavailable, skip and omit the Expert views section). Use views on component pricing, sourcing splits and negotiating leverage as labelled, cited opinion. An expert's number is never a BOM cost input.

### 6. BOM-Implied Margin vs. Reported Margin

All "(calc.)":
- **Total BOM** = component estimates + Unallocated + assembly and test if estimated (or the published or derived total).
- **Costed share** = components with their own estimate ÷ total BOM. State it beside the total everywhere.
- **% of BOM** per component; **BOM as % of list price**.
- **BOM-implied hardware gross margin** = (list price − total BOM) ÷ list price, with the same calculation on blended revenue per unit as a cross-check.

Compare the implied margin with the closest reported margin (the product segment's if disclosed, otherwise the company's) and bridge the gap. A teardown BOM always overstates margin because it omits real costs.

| Bridge item | Treatment |
|---|---|
| Assembly, test and packaging | Teardown estimate if published; otherwise unquantified |
| Warranty | Warranty expense ÷ product revenue, if disclosed |
| Freight, logistics, tariffs | Only if a filing quantifies them |
| Royalties and licensing | Only if a filing quantifies them |
| Inventory write-downs, purchase-commitment charges | From Daloopa or filings if disclosed |
| Channel margin | List price vs. blended revenue per unit, where both are known |
| Product mix | Direction only: the teardown covers one configuration |
| Services mix in a company-level margin | Strip services out using segment data |
| **Unexplained residual** | State it. Do not force the bridge to close |

Quantify only what the data supports and mark the rest "not disclosed" with its expected direction. If the residual is large, say the teardown or the unit and price estimate is probably wrong; do not invent explanations.

### 7. Component Cost Sensitivity

For the 5-8 largest costed components (or as many as have a sourced or derived cost) and for total BOM, compute the effect of a cost change of −30%, −20%, −10%, +10%, +20% and +30%, holding price and volume constant:

- Cost change per unit = component cost × % change
- Annual gross profit effect = cost change per unit × units (the basis chosen in Step 3)
- Company gross margin effect (bps) = annual gross profit effect ÷ LTM company revenue × 10,000
- EPS effect = annual gross profit effect × (1 − tax rate) ÷ diluted shares

Head the table with the unit basis; on product-line units, title it "upper bound: assumes the cost change applies across the product line". State the assumptions (no pass-through to price, no volume response, no hedging or long-term supply agreements) and say which is least realistic for this company.

Tie the shocks to reality: where a supplier reports a pricing series, show its actual change over the last 4-8 quarters beside the row, with the basis stated, so the reader can see which shock sizes are plausible.

### 8. Generation-over-Generation

Include this when a credible prior-generation estimate exists for at least one costed component: prior cost, current cost, dollar and percentage change, supplier changes (design wins and losses, components brought in-house), and total BOM change against the price change if both totals exist. If only some components have prior figures, show those rows and title the table "Partial: {{n}} of {{m}} components". Cross-check against the reported margin trend across the two cycles. Omit the section if no prior figure exists.

### 9. Supplier-Side Exposure

For each covered supplier, "(calc., est.)":
- Implied revenue from this product = component cost × supplier's share of that component × units (same basis and caveat as Step 7).
- % of supplier revenue = implied revenue ÷ supplier LTM revenue, in one currency (Metrics Definitions §9).

Compute it only where the supplier's share of the component is sourced or the supplier is the single source. Otherwise show the range implied by the plausible shares, or leave the supplier unranked. Where the supplier discloses the target as a customer, compare: the disclosed figure covers all of the target's products, so it should be at least as large as the single-product estimate. If it is not, say which input is most likely wrong. Flag any supplier for which this product is plausibly over 10% of revenue.

### 10. Exploded View

The exploded view is the hero visual: the product "blown apart" into its main parts, each tied by a leader line to a label giving the component, its supplier(s), its estimated cost and its share of the BOM. It sits directly under the bottom-line block. Build it from the construction rules below; start from the checked smartphone scaffold (10i) and change the silhouettes and data rather than inventing a new construction.

- **Default: a schematic inline SVG** from the template for the product type (10j). Map every costed component onto a part and fill it by its share of BOM. Draw the product's remaining generic parts in the "cost not sourced" style. Label each part with component, supplier(s), "$XXX est." and "XX.X% of BOM", or "cost not sourced".
- **User-supplied image**: if the user uploaded an image they have the rights to use, use it as the backdrop with numbered callouts (10k) and caption it as user-supplied.
- **Never embed or hotlink a third-party teardown photo.** You may link to a public teardown page in the caption.
- Numbers in the view match the component table exactly, and label numbers match the table's # column.
- Wrap it in `<figure class="chart wide" id="exploded-view">`, the template's wide variant, so its 960-unit drawing renders at native size.

**10a. What it is and is not.**
- A **schematic drawn as inline SVG**: simplified, recognizable silhouettes in an isometric projection, separated along one axis. Self-contained, prints, needs no JavaScript to be read.
- **Not a photograph and not an accurate internal layout.** Caption: "Schematic exploded view, not to scale and not a depiction of the actual internal layout."
- **Never embed, copy or hotlink a third-party teardown photo** (copyrighted). You may link to the page in the caption or Sources ("see teardown photos at {{source}}"), nothing more.
- **Only draw what the BOM supports.** Every part is either a costed component from the component table or a generic part of that product type drawn in the "cost not sourced" style. Do not label a part with a supplier or cost that is not in the table.

| Mode | When | What to build |
|---|---|---|
| **Schematic (default)** | Always, unless the user supplies an image | The inline SVG described in 10b-10h |
| **User-supplied image** | The user uploads an image they have the rights to use | The image as backdrop, numbered callout markers placed on it, and the same two label columns (10k) |
| **Link only** | In addition to either mode, when a public teardown page exists | A text link in the caption. Never an `<img>` pointing at someone else's server |

**10b. Canvas and projection.**
- `viewBox="0 0 960 690"`, `width="100%"`, inside `<figure class="chart wide" id="exploded-view">`. (In the ordinary `figure.chart` it would be scaled down to 75% and the labels would be too small to read.)
- **Text sizes: three only** for this fixed-canvas graphic (an exception to the two-size chart rule): 13 bold for label titles, 12 for cost lines and the legend, 11 for supplier lines and callout numbers. No inline `font-size` styles outside the SVG's own `font-size` attributes.
- Three vertical bands: left label column (x 20-270), drawing (x 300-660, centred on x = 480), right label column (x 690-940). The legend sits at y ≈ 660.
- Draw every part **flat, in its own simple 2D part-space** (plain `<rect>`, `<circle>`, `<path>` with ordinary coordinates), define it once in `<defs>`, and place it with an isometric transform. Do not hand-project polygons.

The isometric transform maps part-space (x, y) to the screen: `screenX = E + 0.866·x − 0.866·y`, `screenY = F + 0.5·x + 0.5·y`. As an SVG attribute: `transform="matrix(0.866,0.5,-0.866,0.5,E,F)"`.
- `E` centres the drawing. For a footprint of width W and height H in part-space, the projected shape spans screen x from `E − 0.866·H` to `E + 0.866·W`, so `E = 480 + 0.433·(H − W)`.
- `F` is the screen y of the layer's back corner. Each layer has its own `F`.
- The projected footprint is `0.866·(W + H)` wide and `0.5·(W + H)` tall. Size the footprint so the width is 280-340px. For a phone, W = 120 and H = 240 gives 312 × 180 and E = 532.

**10c. Layers and the explode axis.** Parts are separated **vertically on screen**, as layers. Parts that are coplanar in the real product share one layer and sit side by side on it, which is what makes the drawing read as the product.
- Use **3 to 5 layers**. Top layer = the outer face the user sees (display, lid, hood, cover). Bottom layer = the enclosure, chassis or tray. Middle layers = internals.
- **Layer spacing**: each layer's `F` is the previous `F` plus the projected footprint height plus a 25-35px gap, so layers do not overlap on screen. For the phone: F = 40, 250, 460.
- Draw two dashed vertical guide lines from the extreme left and right corners of the top layer to the same corners of the bottom layer (`stroke="#ADB5BD" stroke-dasharray="3 5"`).
- On an internals layer, draw a dashed ghost outline of the footprint beneath the parts so they read as sitting inside the product.

**10d. Drawing a part.** Each part is one `<g class="xv-part" data-id="{{component id}}" data-detail="detail-c{{n}}" tabindex="0">` containing, in order:
1. A `<title>` with the name and cost (or "cost not sourced").
2. **Thickness**: the part's shape repeated with `<use>`, shifted down the screen one pixel at a time, in the dark shade. For thickness `t`: `translate(0,t)`, `translate(0,t−1)` … `translate(0,1)`.
3. **Top face**: the same `<use>` at `translate(0,0)` in the fill colour, with a 1px stroke.
4. **Detail** (optional): a second `<use>` of a small detail group (lens circles, speaker grille, screen inset) with the same transform as the top face.

The `translate` goes **before** the matrix in the attribute, which makes it a screen-space shift, e.g. `<use href="#s-batt" transform="translate(0,3) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#CED4DA"/>`.
- **Parts mounted on another part** (chips on a board) are lifted by the lower part's visual height: use `translate(0,−lift)` for the top face and count the thickness down from there.
- **Typical thickness**: slabs and glass 6, enclosure 12, battery and modules 8-10, boards 4, chips 3.
- **Draw order** is back to front. Within a layer, draw parts in increasing order of (x + y) of their nearest corner; draw mounted parts immediately after the part they sit on. Across layers, draw the bottom layer first and the top layer last.
- Stylize sizes for legibility. Draw costed chips at least 20 × 36 in part-space so the colour can be read.

**10e. Colour: cost share.** Fill encodes the part's share of total BOM. Use only these steps:

| Share of BOM | Top face | Sides and stroke |
|---|---|---|
| 20% or more | `#1B2A4A` | `#0F1830` |
| 10% to under 20% | `#3D5A8A` | `#263B5E` |
| 5% to under 10% | `#7C97C2` | `#56719C` |
| Under 5% | `#B9C7DE` | `#8C9DB8` |
| **Cost not sourced** | `#F1F3F5`, stroke `#6C757D` dashed `4 3` | `#CED4DA` |

- Derived estimates use the same scale as sourced ones; the label says "derived".
- Detail overlays must not hide the fill. Use low-opacity white or a thin stroke, not an opaque dark panel.
- Always include the legend row, and state what the unsourced parts represent: "cost not sourced: these parts share the $XXX est. unallocated remainder (XX.X% of BOM)" (with your real figures).

**10f. Labels and leader lines.** One label per part, in two columns. Each label is a `<g class="xv-label" data-id="{{same id}}" data-detail="detail-c{{n}}" tabindex="0">` with a leader, an anchor dot and three text lines:

| Line | Content | Style |
|---|---|---|
| 1 | `{{n}}. {{Component}}` | 13px bold navy |
| 2 | Supplier(s), or "Not identified" | 11px dark gray |
| 3 | `$145 est. · 22.3% of BOM` (add `· derived` where it applies), or *cost not sourced* | 12px; the dollar figure bold; unsourced in italic gray |

Layout rules, in this order:
1. **Anchor**: pick a point on the part in part-space and project it with the 10b formula (subtract any lift from screenY). Choose a point on the visible top face, toward the side the label will be on.
2. **Side**: anchor screenX below 480 goes left, otherwise right. Move a label to the other side only to balance the columns (aim for no more than 6 per side).
3. **Vertical slots**: sort each column's labels by anchor screenY. The first label's y is its anchor y; each later label's y is the larger of its anchor y and the previous label's y + 62. If the last label passes y = 620, pin it there and push the ones above it up to keep the 62px spacing. Sorting by anchor y is what stops leader lines crossing.
4. **Leader**: a three-point polyline, anchor → elbow → label edge: `points="{{ax}},{{ay}} {{ex}},{{ly}} {{hx}},{{ly}}"` with elbow x = 306 and label edge x = 276 on the left, 654 and 684 on the right. `stroke="#4A6FA5" stroke-width="1.2" fill="none"`.
5. **Anchor dot**: `<circle r="3" fill="#FFFFFF" stroke="#4A6FA5" stroke-width="1.5">` at the anchor. Do not put number badges on the parts: they cover small components.
6. **Text position**: left column `x="268" text-anchor="end"`, right column `x="692" text-anchor="start"`; the three lines at `ly − 8`, `ly + 7`, `ly + 22`.
7. Number the labels 1…n down the left column, then down the right. Use the same numbers in the component table's first column so the view and the table cross-reference in print.

If more than 12 parts need labels, label the 10-12 that matter (every costed component first, then the largest unsourced parts) and leave the rest unlabelled in the unsourced style.

**10g. Interaction, accessibility and print.** The SVG markup is static and complete on its own. Hover or focus on a part or its label adds the `xv-on` class to both (they share `data-id`), which the CSS turns into a gold outline (`#C5A55A`). Click or Enter opens the same component detail the component table opens, via `data-detail`; do not build a second overlay or construct content in script. The `<svg>` has `role="img"`, a `<title>` and a `<desc>`; every part has its own `<title>`. Print needs nothing: the view is vector and static; overlays are hidden with `@media print`.

**10h. Computing coordinates.** With many coordinates to compute, generate the SVG with code where available (applying the 10b formula and the 10f slot rule) and put the resulting static markup in the report; otherwise compute the anchors carefully by hand: there are only about ten.

**10i. Worked example: smartphone.**

{_BOM_XV_SMARTPHONE}

**10j. Part-layout templates by product type.** Layers top to bottom, with the parts on each layer, a silhouette hint and relative part-space sizes. Map BOM components onto these parts; anything in the BOM without a matching part goes on the nearest board as a chip. Parts with no costed component are drawn in the unsourced style.

- **Smartphone / tablet** — footprint 120 × 240 (tablet 180 × 240), rx 16. (1) Display and cover glass: full slab, t 6. (2) Internals: rear camera module (rounded square with 2-3 lens circles), L-shaped logic board with processor / memory / storage / modem chips, battery (large rounded rect), speaker, haptic engine; optionally front camera and sensors, wireless charging coil (ring). (3) Enclosure and frame: full slab with an inset tub and camera cut-out, t 12.
- **Laptop** — footprint 240 × 160, rx 8. (1) Display panel and lid: slab, t 5. (2) Keyboard and top case: slab with a grid of small key rects and a trackpad rect, t 6. (3) Internals: logic board (wide rect) with processor, GPU, memory, SSD chips; battery (2-3 wide cells along the front edge); fans (circles in rounded squares); speakers (thin rects at the sides). (4) Bottom case: slab, t 8.
- **Electric vehicle** — footprint 110 × 260, rx 30 (plan view of the car). (1) Body and glass: car outline with windscreen and roof panels, t 14. (2) Cabin electronics: infotainment and compute module (rect near the front), harness (thin lines), seats optional. (3) Drivetrain: front and rear drive units (rounded rects with a motor circle on the axle lines), inverter and onboard charger (small rects), thermal system. (4) Battery pack: large rounded rect between the axles with a grid of module rects, t 12; colour cells by share where cell cost is sourced. (5) Chassis and wheels: frame outline with four wheel rects, t 8.
- **AI server / accelerator board** — footprint 260 × 140, rx 4. (1) Heatsinks and cold plates: finned blocks (rect with parallel lines), t 16. (2) Accelerators: 4-8 square GPU/ASIC packages in a row, each with surrounding HBM memory rects; colour each package and its memory separately. (3) Mainboard: PCB slab with CPU sockets, DIMM rows (thin parallel rects), NICs/DPUs, power stages, t 4. (4) Power supplies, fans and chassis: PSU blocks at the rear, fan row at the front (circles in squares), tray outline, t 12. For a single GPU card: cooler and shroud with fan circles; backplate; PCB with GPU package, memory chips around it, power stages along one edge, bracket.
- **Game console** — footprint 200 × 160, rx 12. (1) Top shell: slab, t 8. (2) Cooling: fan (large circle in a square) and heatsink (finned block). (3) Mainboard: PCB with SoC, memory chips, SSD/storage; optical drive (square with a disc circle) and power supply (rect block) beside it. (4) Bottom shell: slab, t 10. Add the controller as a separate small object to one side only if the BOM costs it.
- **Generic fallback (any other product)** — footprint 180 × 180, rx 10. (1) Outer cover or housing: slab. (2) One layer per cost-ranked subassembly group, largest cost first, at most three layers: draw each subassembly as a rounded rect sized by its rough physical footprint, with one identifying detail (a circle for a motor, lens or fan; parallel lines for a heatsink or grille; a small rect grid for cells or keys; chip rects for electronics). (3) Base, chassis or tray: slab. State in the caption that the layout is generic.

**10k. User-supplied image mode.** When the user uploaded an image they have the rights to use:
- Place it in the centre band: `<image href="{{data URI}}" x="300" y="40" width="360" height="580" preserveAspectRatio="xMidYMid meet"/>`, embedded as a data URI so the report stays self-contained. If it is too large to embed, say so and fall back to the schematic.
- Replace the drawn parts with **numbered callout markers** on the image: `<circle r="9" fill="#FFFFFF" stroke="#1B2A4A" stroke-width="1.5">` with the label number in 11px bold navy. Place each by estimating the part's position in the image; if you cannot see the image well enough to place a marker confidently, omit that marker and keep the label.
- Keep the two label columns, leaders, colour legend (as small colour chips beside each label, since the image cannot be tinted), interactions and caption rules unchanged.
- Caption: "Image supplied by the user. Callout positions are approximate."

**10l. Checks for the view.**
- Every costed component in the component table appears in the view, with the same cost and share to the decimal, and the same number.
- No part carries a cost or supplier that is absent from the table.
- Layers do not overlap on screen; no label overlaps another; no leader crosses another in the same column.
- Costed parts are large enough for their colour to be read, and no detail overlay hides the fill.
- The legend, the unallocated-remainder note and the "schematic, not to scale" caption are present.
- The view reads correctly with JavaScript disabled.

### 11. Build the Report and Data File

Assemble all data into `{{TICKER}}_{{PRODUCT_SLUG}}_bom.json` (every reported figure with its `id`; every cost with value, basis, source and date; the identifying fields in Output Shape) and generate the HTML from it (with code where available). Embed the same data in the HTML as the `bom-data` JSON block. Copy the template `<style>` block verbatim and append the short CSS block below. BOM, bridge and sensitivity tables are not time series, so the columns-are-periods convention does not apply to them (Report Rules, Table Conventions); the supplier financial tables do follow it.

**Report order:**

1. A print button: `<div class="toolbar"><button type="button" id="print-btn">Download as PDF</button></div>`.
2. Title "{{Company}} ({ticker}) — {{Product}} Bill of Materials" and the meta line: date, configuration, cost sources and their dates.
3. **Bottom-line block**: the call on what this BOM says about the product's margin and its largest cost or sourcing risk; three supporting numbers (estimates marked "est."); what would change the view.
4. **Exploded view** (Step 10), captioned "Schematic exploded view, not to scale and not a depiction of the actual internal layout", then the cost sources.
5. **Summary**: a table of list price, blended revenue per unit, total estimated BOM with its range and basis, costed share, BOM as % of list price, implied margin, reported margin, and units with their basis. Each row states its basis.
6. **BOM breakdown**: one inline SVG chart, a single horizontal 100% bar with one segment per component in descending cost order, each wide-enough segment labelled with its # and share, "Other" in gray and "Unallocated" in a dashed outline. Then the component table (`id="bom-table"`): #, Component, Subsystem, Supplier(s), Sourcing, Est. unit cost (range if sources disagree), % of BOM, Basis, Source and date. Costed components first, then "Other components", then "Unallocated". If the total is derived, add a short table of each derivation and which was used.
7. **Implied vs. reported margin**: the bridge table and an inline SVG waterfall, the residual as its own bar.
8. **Component cost sensitivity**: the gross-margin table and the EPS table as shaded heatmap tables, and an inline SVG of sorted horizontal bars for the +10% case.
9. **Generation-over-generation** (if any).
10. **Supplier exposure**: supplier, component(s), estimated revenue from the product, % of supplier revenue, disclosed concentration, gross margin, coverage.
11. **Sourcing risk**: single-source components, known second sources, in-sourcing.
12. **Expert views** (only if calls were available).
13. **Data quality and limitations**: costed share, whether the total is published or derived, teardown age, configuration, unit and price basis, whether source pages were opened, suppliers not pulled, the bridge residual.
14. **Sources**, including excluded figures and why.
15. **Next steps** (see Skill Map).
16. **Appendix: component detail** (`<div id="appendix">`): one static `<section class="detail" id="detail-c{{n}}">` per component with its description, every cost source, sourcing status and second sources, and, for a covered supplier, its 8-quarter table (revenue, gross margin, pricing series) with citation links and its estimated dependence on this product.
17. The overlay shell `<div id="overlay"><div id="overlay-panel"><button type="button" id="overlay-close" aria-label="Close">&times;</button></div></div>`, then the footer, then the `bom-data` JSON block and the script below (just before `</body>`).

**Interaction.** Mark every element that should open a component's detail with `data-detail="detail-c{{n}}"`: its table row, its bar segment, and its part and label in the exploded view (which also share `data-id`). Sortable header cells carry `data-sortable="text"` or `data-sortable="num"`, and numeric cells carry the raw number in `data-sort`. The "Other" and "Unallocated" rows carry `data-fixed` so they stay last. Detail sections are static markup that the script moves into the overlay and back.

**CSS to append after the template's style rules (inside the same `<style>` element):**

{_BOM_EXTRA_CSS}
**The script** (in one `<script>` element, copied as is):

{_BOM_SCRIPT}
**DOM safety.** JavaScript never writes HTML strings: no `innerHTML`, `outerHTML` or `document.write`. The script above only reorders and moves existing elements. If you add anything, use `createElement`, `textContent`, `setAttribute` and `appendChild`. It never fetches anything and never calls an MCP tool or API.

**Run the Final Checks (Report Rules) before delivering**, and the view checks in 10l. For the arithmetic check: component costs plus Unallocated sum to the total BOM; each derived figure recomputes from its stated inputs; the bridge foots to the reported margin plus the stated residual. Confirm every cost reads "est." with a source and date, that the print preview shows the appendix, and that the JSON file is valid and matches the HTML.

## Output

Deliver two downloadable file artifacts (see Delivery Requirement): the HTML dashboard `{{TICKER}}_{{PRODUCT_SLUG}}_bom.html`, rendered when the client supports it, and the data file `{{TICKER}}_{{PRODUCT_SLUG}}_bom.json`. Keep the chat response short: a confirmation with links to both files, then a brief summary of the product and configuration analyzed (and why, if you chose it); the total estimated BOM and how much of it is actually costed; implied versus reported margin; the component that matters most to gross margin; and the supplier most dependent on this product. Be direct about reliability: a teardown BOM is a third-party estimate of a number the company never discloses. If most of the BOM is unallocated, say this is a key-component analysis and that user-supplied teardown data would close the gap. If the bridge does not close, units or price were proxied, the total is derived, or the teardown is stale, say so and tell the reader how much weight the sensitivity math can bear.

The report ends with "Next steps", then the footer "Data sourced from Daloopa".
"""


# Profile pages use their own fixed 1280 x 720 slide layout, so this prompt does
# not include _HTML_TEMPLATE_V2 (whose report CSS would conflict). _PROFILE_OUTPUT
# keeps that block's anti-hallucination guard and Delivery Requirement verbatim.
_PROFILE_CSS = """\
<style>
@page { size: 13.333in 7.5in; margin: 0; }
* { box-sizing: border-box; }
:root { --navy: #1B2A4A; --steel-blue: #4A6FA5; --gold: #C5A55A; --light-gray: #F8F9FA; --mid-gray: #E9ECEF; --dark-gray: #6C757D; --near-black: #343A40;
        --fs-title: 24px; --fs-kpi: 15px; --fs-head: 12px; --fs-text: 11px; }
body { margin: 0; font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif; font-size: var(--fs-text); line-height: 1.4; color: var(--near-black); background: var(--mid-gray); }
.page { width: 1280px; height: 720px; padding: 22px 32px 34px; margin: 16px auto; background: #fff; position: relative; overflow: hidden;
        page-break-after: always; break-after: page;
        display: grid; grid-template-columns: 290px 1fr 290px; grid-template-rows: 62px 1fr 1fr; gap: 12px 18px; }
.hdr { grid-column: 1 / -1; border-bottom: 3px solid var(--navy); display: flex; justify-content: space-between; align-items: flex-end; gap: 16px; padding-bottom: 6px; }
.hdr h1 { margin: 0; font-size: var(--fs-title); color: var(--navy); white-space: nowrap; }
.hdr .bottom-line { flex: 1; padding: 4px 10px; border-left: 4px solid var(--gold); background: var(--light-gray); font-size: var(--fs-head); font-weight: 600; color: var(--navy); }
.hdr .facts { white-space: nowrap; color: var(--dark-gray); }
.box { overflow: hidden; min-width: 0; }
.box h2 { margin: 0 0 6px; font-size: var(--fs-head); text-transform: uppercase; letter-spacing: 0.5px; color: #fff; background: var(--navy); padding: 4px 8px; }
.box p, .box ul { margin: 0 0 6px; }
.box ul { padding-left: 16px; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; table-layout: fixed; }
td, th { padding: 3px 4px; border-bottom: 1px solid var(--mid-gray); text-align: right; white-space: nowrap; overflow: hidden; }
th { font-weight: 600; color: var(--navy); }
td:first-child, th:first-child { text-align: left; }
table.fin td:first-child, table.fin th:first-child { width: 132px; }
table.stats td:first-child { width: 55%; }
tr.sub td { font-style: italic; color: var(--dark-gray); }
.kpi { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; margin-bottom: 8px; }
.kpi div { background: var(--light-gray); border-left: 3px solid var(--gold); padding: 5px 8px; }
.kpi b { display: block; font-size: var(--fs-kpi); color: var(--navy); }
.foot { position: absolute; left: 32px; right: 32px; bottom: 10px; color: var(--dark-gray); font-style: italic; display: flex; justify-content: space-between; }
a { color: inherit; text-decoration: none; border-bottom: 1px dotted var(--steel-blue); }
figure.chart { margin: 0 0 6px; }
figure.chart svg { display: block; width: 100%; height: auto; }
figure.chart figcaption { color: var(--dark-gray); font-style: italic; }
.next-steps { width: 1280px; margin: 16px auto; font-size: var(--fs-head); }
@media print { body { background: #fff; } .page { margin: 0; } .next-steps { display: none; } }
</style>"""

_PROFILE_OUTPUT = """\
## HTML Output (Profile Pages)

**CRITICAL — OUTPUT FORMAT:**
Your deliverable is a **complete, self-contained HTML document** (starting with `<!DOCTYPE html>`) containing the actual analysis with real data from the Daloopa MCP tools.

**DO NOT** generate any of the following instead of the HTML report:
- React/JSX components or artifacts that wrap MCP calls
- JavaScript code that programmatically calls MCP endpoints
- A "MCP client" or "MCP wrapper" application
- Any code that imports React, useState, useEffect, or similar frameworks
- Any code that defines API URLs like `https://mcp.daloopa.com/...`

You must **call the Daloopa MCP tools yourself**, gather the data, and then produce the final HTML report with that data already embedded.

For this output, the stylesheet in Step 6 below is the template: copy it into the `<head>` **verbatim** — do not retype it from memory and do not edit it. All CSS is inlined: no external dependencies. Then fill the `<body>` following Steps 6, 7 and 9.

### Delivery Requirement

Do not paste raw HTML source in the chat response.

Generate the report as a downloadable `.html` file artifact and render the HTML report for the user in the interface when possible. Where the steps also require a summary JSON file (or another file), deliver each as its own downloadable file artifact.

The chat response should only include:
1. A short confirmation that the HTML report (and any other file) was created
2. A download link to each file
3. Optional one-sentence note on what is included

The HTML document itself must be written to the file/artifact, not displayed inline as source code in chat.
If rendering is available, show the rendered HTML view rather than the raw HTML.
"""


@daloopa_mcp.prompt
def profile(tickers: str) -> str:
    """Profile"""
    return f"""\
Build pitch-book company profile pages — one print-ready landscape slide per company — for: {tickers}

A profile is the one-slide company summary bankers drop into pitch books, buyer lists and comps appendices. The output is a single HTML file with **one landscape page per company**, every page on the identical fixed layout so a stack of them reads as a set.

This is not `/tearsheet`. A tearsheet is a single-company analytical document with a view. A profile is factual, dense and uniform: no thesis, no scenarios, no paragraphs of commentary. Consistency across pages matters more than depth on any one company.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_SOURCE_QUALITY_V2}
{_SKILL_MAP_V2}
{_REPORT_RULES_V2}

**How the Report Rules apply to profiles.** The page layout in Step 6 replaces the standard report layout. From the Report Rules, use Number Formatting, Table Conventions (columns are periods, ratio rows as italic sub-rows), the color palette, the presentation variant of the Bottom Line Block, and the Final Checks that apply. The following are **overridden** by Steps 6-7: Report Structure (no meta line, executive summary or bottom-line `<div>`; the header sentence replaces it), Typography and its type scale (profiles use exactly the four sizes in Step 6), the chart sizes and text sizes in Charts in HTML Reports (profiles use the fixed viewBoxes and 11px chart text in Step 7), the source line under every table (the page footer carries the source), and the "Next steps" block (a screen-only `<div class="next-steps">` after the last page). Short formats use at most one commentary block per section; profiles use none.

{_PROFILE_OUTPUT}

## Definitions and Conventions

These sections define the metrics and valuation figures; the steps cite them and do not restate them.

{_KPI_TAXONOMY_V2}
{_MD_1}
{_MD_2}
{_MD_4}
{_MD_7}
{_MD_8}
{_MD_9}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}

## Analysis Steps

### 1. Company Setup

Run the standard company setup for every ticker (see Standard Company Setup), with **one `discover_companies` call per ticker** and a check of the returned name. Capture each company's `company_id`, `latest_calendar_quarter`, fiscal year-end and reporting currency. Use the firm name only if the user gave one.

If a ticker is not found, tell the user, skip it and continue. Run Steps 2-4 for all companies in parallel.

### 2. Financial Data

Choose **one grain for the whole file** so pages match:
- **Default:** display 8 quarters plus an LTM column; pull 12 quarters, so YoY growth exists for all 8 (Metrics Definitions §1).
- **Alternative:** 3 fiscal years plus LTM, if the user asks for annual or any company reports only semi-annually.

With several companies, anchor on the earliest `latest_calendar_quarter` and use calendar period labels so columns line up across pages; with one company, use its fiscal labels.

Pull for each company: revenue, gross profit, operating income, D&A, net income, diluted EPS, operating cash flow, capex (check the year-to-date convention first: Metrics Definitions §2), the balance sheet items the EV bridge and net debt need, segment revenue and geographic revenue (latest 4 quarters), and **4 operating KPIs** chosen with the KPI Taxonomy (latest value and YoY change).

Compute, all "(calc.)" and all per Metrics Definitions §4: YoY revenue growth, gross and EBITDA margins, levered FCF, LTM totals, net debt and net debt ÷ LTM EBITDA.

**One EBITDA basis on every page:** operating income + D&A, as Metrics Definitions §4 defines it. Do not substitute a company's reported adjusted EBITDA on some pages: it would make the pages incomparable.

Apply the sector rules (Metrics Definitions §8, Valuation Conventions §1). For a bank or insurer, the EBITDA, EV-multiple and leverage rows read "n/m (financial)", and the rows stay in place.

### 3. Market Data

One batched `get_stock_prices` range call for all companies covering the last 12 months (see Stock Price Conventions). From it take each latest close, the 52-week high and low on a closing basis, and weekly closes for the price chart.

Market cap, enterprise value, EV ÷ LTM sales, EV ÷ LTM EBITDA and P/E follow Valuation Conventions §2, §3 and §4 exactly, including "NM" for a multiple that is not meaningful.

### 4. Description and Recent Developments

- **Description (at most 55 words):** what the company sells, to whom, and how it makes money, from Item 1 of the latest 10-K read with `get_document_content` (Metrics Definitions §7). Factual: no "leading" unless the filing substantiates it.
- **Corporate facts:** headquarters, founding year, employees, CEO and CFO, from the same filing.
- **Recent developments (4 bullets, each at most 18 words and dated):** latest results, a guidance change, M&A, a management change, a major product or contract. Take them from the latest two quarters of 8-Ks and earnings releases listed by `discover_company_documents`. Use the web only under Source Quality, attributed "(Source, Mon YYYY)".
- **Ownership** (top holders, insider percentage) only from a proxy statement or a permitted source.

### 5. Normalize Across Companies

Every page has the same rows in the same order. That is what makes the set usable.

- **Fixed rows.** A fact that cannot be sourced reads "not disclosed" in its row. Do not delete the row and do not guess.
- **Units.** Pick one unit for the file so the largest figure on any page has at most five digits: $mm if the largest LTM revenue is below $100bn, otherwise $bn with one decimal. State it in the table heading.
- **Currency.** A company that reports in another currency is shown in its reporting currency with the currency code in the table heading and the statistics box (Metrics Definitions §9). Convert nothing silently.
- **KPI tiles.** Four on every page. If a company has only three, the fourth tile reads "not disclosed".
- **Length.** Hold descriptions and bullets to their word limits so nothing overflows.

### 6. Page Layout

Each company is one `<section class="page">` at 1280 × 720px. Use this stylesheet as written. It was rendered and checked: a 10-column table (label, 8 quarters, LTM) fits its zone at the smallest text size.

**Text sizes: four, and no others.** 24px company name, 15px KPI values, 12px box headings and the header sentence, 11px everything else (body, tables, chart text, captions, footer). 11px is the floor. If content does not fit, shorten the content; do not add a smaller size and do not write inline font sizes.

```html
{_PROFILE_CSS}
```

**Zones, identical on every page.** The middle column is 600px wide, the side columns 290px.

| Zone | Position | Content |
|---|---|---|
| Header (`.hdr`) | Row 1, full width | `<h1>` company name and ticker; `.bottom-line` sentence; `.facts`: exchange, headquarters, fiscal year-end |
| Business Description | Row 2, left | The description, then one line each for founded / employees and CEO / CFO |
| Financial Summary | Row 2, middle | `<table class="fin">`: Revenue, *YoY % (calc.)*, *Gross margin (calc.)*, EBITDA (calc.), *EBITDA margin (calc.)*, Net income, Diluted EPS, FCF (calc.), across 8 quarters and LTM. Ratio rows take `class="sub"` |
| Key Statistics | Row 2, right | `<table class="stats">`: share price and date, 52-week range (close), market cap, enterprise value, LTM revenue, LTM EBITDA, EV / LTM sales, EV / LTM EBITDA, P/E (LTM), net debt / EBITDA, ownership |
| Revenue Mix (LTM) | Row 3, left | Segment donut with its legend, above geographic bars |
| Key Metrics & Recent Developments | Row 3, middle | `.kpi` with four tiles (value in `<b>`, then the KPI name and YoY change), then the four dated bullets |
| Share Price, Last 12 Months | Row 3, right | Price line chart |
| Footer (`.foot`) | Bottom | Left: "Data sourced from Daloopa", preceded by "Prepared by {{FIRM_NAME}} \\| " only if the user gave a firm name. Right: "As of {{price date}}; LTM through {{period}} \\| {{n}} of {{N}}" |

**Header sentence.** A profile presents material and argues no view, so it uses the presentation variant of the bottom line (Report Rules, Bottom Line Block): one sentence of at most 22 words saying what the company is and its single most important figure, cited. No call, no bullets.

### 7. Charts

Inline SVG only, no libraries and no images, each in `<figure class="chart">` with a `<title>`. Palette colors only, all text at `font-size="11"`, and every plotted value shown on the page or taken from the cited pull. Same chart type and dimensions on every page. Compute the geometry with code where available (otherwise carefully by hand).

- **Segment donut** (`viewBox="0 0 290 110"`): one `<circle cx="55" cy="55" r="40" fill="none" stroke-width="18">` per segment. With circumference `C = 2π × 40 = 251.33` and `share` as a fraction of LTM revenue:
  - `stroke-dasharray = "{{share × C}} {{C − share × C}}"`
  - `stroke-dashoffset = −(sum of the shares drawn before it) × C`
  - `transform="rotate(-90 55 55)"` on every circle, so the first segment starts at 12 o'clock and they run clockwise.

  Order segments largest first. Colors in sequence: `#1B2A4A`, `#4A6FA5`, `#C5A55A`, `#6C757D`, `#ADB5BD`; group anything under 5% as "Other" and use at most five segments. The legend sits to the right from x = 120: a 10px swatch and "{{Segment}} {{XX}}%" per row, 19px apart. A single-segment company gets one full navy ring labelled "Single reportable segment".
- **Geographic bars** (`viewBox="0 0 290 96"`): up to five rows 18px apart: region name at x = 0, a steel-blue bar starting at x = 92 with width `share% × 1.5`, and the percentage after the bar.
- **Share price** (`viewBox="0 0 290 140"`): a `<polyline>` of weekly closes in navy, x from 34 to 280, y from 118 (period low) to 18 (period high); three mid-gray gridlines at y = 18, 68 and 118 with the high and low prices labelled at the left; start and end month below; a `<figcaption>` reading "Daloopa stock prices, weekly closes (adjusted)".

Static HTML and SVG need no JavaScript. Do not add any.

### 8. Checks

Before delivering, verify for every page:
- **Nothing overflows its zone.** Render the file and look at it if a browser is available; otherwise check that the description, bullets and tile labels are within their limits and that no table figure exceeds five digits plus separators. Fix overflow by shortening text, never by shrinking type or changing the grid.
- Segment shares sum to 100% (±0.5%), and segment revenue reconciles to total revenue within 2% or the difference is footnoted as eliminations or corporate.
- EV, the multiples and leverage recompute from the cited inputs on the shared definitions; LTM equals the sum of the four quarters.
- Every reported number in the financial table and the statistics box is a citation link; computed rows say "(calc.)"; every development has a date and a source.
- Row order, units and period columns are identical on all pages, and unsourced facts read "not disclosed".
- The applicable Final Checks in the Report Rules pass, and the Firm Attribution rule is followed.

## Output

### 9. Deliver the Profile File

Produce one self-contained HTML file covering every company found, in the order the tickers were given. Build it with code where available (otherwise carefully by hand), carrying every `id` through (see Working with the Tools).

Structure: the stylesheet from Step 6 in `<head>`; one `<section class="page">` per company containing the header and the six `<div class="box">` zones in the order of the zone table, then the `.foot`; and after the last page a `<div class="next-steps">` (screen only) naming two or three follow-on prompts, such as `/tearsheet` for an analytical view of one name, `/comps` or `/comp-sheet` to compare the set, or `/ib-deck` for a full pitch.

**PDF.** The HTML prints to PDF from any browser (landscape, no margins, background graphics on).

**Delivery.** Follow the Delivery Requirement: deliver the file as an `.html` file/artifact, not as source in chat. In the short chat confirmation, summarize: how many pages were generated and for which companies; the grain, unit and currencies used; any tickers skipped; and which fields read "not disclosed" (ownership, management, a KPI). Mention that it prints to PDF from any browser (landscape, no margins, background graphics on).
"""


_THESIS_TRACKER_FILE_FORMAT = """\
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
"""

_THESIS_TRACKER_LOG_FORMAT = """\
```markdown
### {YYYYQN} ({fiscal label}) — scored YYYY-MM-DD
- **Overall:** Intact | Under pressure | Broken
- **P1 — {title}:** {On track | Watch | Broken | Not scored} — {metric} [{value}]({citation URL}) vs confirm {X} / break {Y} (prior: {value}, {status})
- **P2 — ...**
- **Kill criteria:** {none triggered | K# triggered: detail}
- **Drift:** {None | Early signs | Drift} — {one sentence} (latest quarter only; "not assessed" for a quarter scored late)
- **Notes:** {one-time items, disclosure changes, series changes; "scored late, on YYYY-MM-DD" where applicable}
```
"""


@daloopa_mcp.prompt
def thesis_tracker(ticker: str, thesis: str = "") -> str:
    """Thesis Tracker"""
    return f"""\
Define or score the investment thesis for {ticker}: turn it into testable pillars and score it against reported KPIs each quarter.

User's thesis text: {thesis} (if blank: not given — see Step 2 for what to do (score an uploaded thesis file, or draft one from the data))

A thesis is only useful if it can be proven wrong. This analysis turns a thesis into 3-6 pillars, each tied to specific reported series with a confirm threshold and a break threshold set in advance. Each quarter it scores the pillars against the numbers and appends the result to a permanent log. The thresholds are written down before the results arrive, so the thesis cannot be quietly reinterpreted afterward.

**Two deliverables every run:** (a) the thesis state file, `{ticker}_thesis.md`, in exactly the format in Step 4, delivered as a downloadable markdown file artifact; and (b) the HTML report. There is no persistent storage: the state file exists only if the user keeps it and uploads it to the next run.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_SKILL_MAP_V2}

## Definitions and Conventions

{_MD_1}
{_MD_2}
{_EM_1}
{_EM_5}
{_EM_7}
{_EM_8}
{_VC_5}
{_KPI_TAXONOMY_V2}

{_REPORT_RULES_V2}
{_HTML_TEMPLATE_V2}

## Analysis Steps

### 1. Company Setup
Run the standard company setup, then the ingestion gate in Earnings Methods §1. A quarter is scored only from ingested fundamentals: if the newest print is filed but not yet in Daloopa, tell the user and score through the latest ingested quarter.

### 2. Determine the Mode
The thesis state lives in a markdown file (`{ticker}_thesis.md`, the format in Step 4). Look in this conversation for one the user uploaded or pasted for {ticker}. That file is the only state this analysis writes; any other knowledge-base file the user uploaded is context only, never modified.

| Situation | Mode |
|---|---|
| No thesis file uploaded, and thesis text given | **Define** (Steps 3-4) from the user's text, then report. Nothing is scored in the run that sets the thresholds. |
| No thesis file uploaded, and no thesis text | **Define** (Steps 3-4) with a **draft** thesis from the data (`status: draft`), then report, and ask the user to confirm or edit it. Nothing is scored. |
| Thesis file uploaded and `last_scored_quarter` is earlier than `latest_calendar_quarter` | **Score** (Steps 5-8) |
| Thesis file uploaded and `last_scored_quarter` equals `latest_calendar_quarter` | Tell the user the latest quarter is already scored, rebuild the HTML scorecard from the log, and stop. Append nothing; the file is unchanged, so do not issue a new version of it. |

If the user supplies new thesis text when a thesis file is uploaded, do not overwrite the file. Treat the text as a proposed revision (Step 8).

If the user uploaded a `status: draft` file and confirms or edits it, set `status: active`, apply the edits, and append a dated "Thesis confirmed" entry to the log; then deliver the updated file.

### 3. Define — Gather the Evidence Base
- **Display window:** 8 quarters. **Pull window:** 12 quarters back from `latest_calendar_quarter` (Metrics Definitions §1). Run the year-to-date check in Metrics Definitions §2 on the first cash-flow pull.
- Pull: revenue (total and by segment), gross and operating margin, diluted EPS; operating cash flow, capex, levered FCF (`operating cash flow − capex`); share count, buybacks, net debt (`total debt (short-term + long-term + finance leases) − cash and equivalents − short-term and long-term marketable securities`); guidance series; and the operating KPIs that drive this business, chosen with the KPI Taxonomy. If the user uploaded a knowledge-base KPI series map, start from it.
- Record the exact series name and `series_id` for every candidate test metric. A pillar tied to a metric the company does not report cannot be scored.
- Read the latest earnings call transcript in full (Earnings Methods §7) for management's outlook, the drivers it emphasizes and the risks it names.
- **Expert calls (optional, skip if unavailable):** per Earnings Methods §8 and Expert Call Transcripts. They can inform which pillars matter. They are never a pillar's test metric. Cite each as `[Expert call: {{interviewed_affiliation}}, {{call_date}}]({{url}})`.

### 4. Define — Structure the Thesis

**If the user supplied thesis text:** break it into pillars. Preserve the user's claims and direction; do not substitute your own view. Where a claim is too vague to test ("AI will be a tailwind"), convert it to the nearest measurable form ("data center revenue grows above 40% year over year") and list the conversion under "Interpretations" so the user can correct it. A claim no reported series can test is left out of the pillars and recorded under "Untestable claims". Set `status: active`.

**If the user supplied no thesis text:** draft a thesis from the data, in the direction the evidence supports. Set `status: draft`, put the draft notice at the top of the file, and say in your reply that it is a draft generated from data, not the user's view. A draft is not treated as the user's thesis by any other analysis. It becomes `active` only when the user confirms it or edits it; record that in the log as a dated "Thesis confirmed" entry.

**Pillar rules:**
- 3 to 6 pillars. Fewer than 3 is a single bet; more than 6 is not a focused thesis.
- Each pillar is one sentence stating a claim a number can contradict.
- Each pillar names 1-3 Daloopa series (exact name and `series_id`) that test it.
- **Confirm threshold:** the level or trend that shows the pillar is working, stated numerically ("NRR ≥ 115%", "gross margin up ≥ 50bps year over year", "segment growth ≥ 20% for two consecutive quarters").
- **Break threshold:** the level that shows it has failed. The gap between confirm and break is the Watch zone, and there must be one.
- Set thresholds from the trailing 8-quarter range and from what the thesis needs to be true. A confirm threshold the company cleared in every one of the last 8 quarters tests nothing.
- **For a short thesis, thresholds point the other way**: confirm is deterioration, break is improvement.

**Kill criteria:** 2-4 conditions that end the thesis outright (for example: two pillars Broken in the same quarter; one named pillar Broken for two consecutive quarters; a guidance cut below a stated level; a specific balance-sheet event).

Write the thesis file `{ticker}_thesis.md` in exactly this format:

{_THESIS_TRACKER_FILE_FORMAT}
Set both `baseline_quarter` and `last_scored_quarter` to `latest_calendar_quarter`. The first scored entry is the next quarter the company reports.

**No price is stored in the file.** Prices from `get_stock_prices` are adjusted and a stored figure goes stale after a split or dividend (Valuation Conventions §5). The file stores dates; returns are computed fresh on each run (Step 7).

After writing the file, go to the Output section and produce the report in its baseline form.

### 5. Score — Pull the Data
- Read the uploaded thesis file in full. The **quarters to score** are every calendar quarter after `last_scored_quarter` through `latest_calendar_quarter`, in order. If the tracker was not run for a quarter, that quarter is still scored now: kill criteria that count consecutive quarters depend on an unbroken log.
- For each test metric, call `get_company_fundamentals` with the recorded `series_ids` over a 12-quarter pull window ending at `latest_calendar_quarter`, extended back if needed to cover the baseline quarter. If a `series_id` no longer returns data, re-run `discover_company_series` with the series name and note any change in the log entry.
- Context for the latest quarter: revenue, operating margin, EPS, levered FCF, current guidance.
- Read the latest earnings call transcript in full (Earnings Methods §7). For an earlier unscored quarter, read that quarter's transcript only if a pillar changed status in it.
- **Prices:** one `get_stock_prices` range from five trading days before `created` to today. Take the close on or before `created`, on or before each scoring date in the log, and the latest close.

### 6. Score Each Pillar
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

### 7. Thesis Drift Check
Drift is when the reasons for holding the position change while the original reasons are failing. Check the latest quarter for:
- **Narrative shift:** set what management emphasized this quarter against the pillars. Is the company now pointing to metrics or businesses the thesis never relied on, while the pillar metrics go against the thesis or are no longer discussed? A full quarter-over-quarter language comparison belongs to `/call-diff`; note here only a change that bears on a pillar.
- **Goalpost moves:** has guidance or a long-term target tied to a pillar been changed, pushed out or redefined in a way that makes the pillar easier or harder to read? Compare guides only for the same target period (Earnings Methods §5).
- **Disclosure changes:** has a pillar's metric been discontinued, redefined or folded into a broader line?
- **Price versus pillars:** compute the stock's return since `created` and since the last scoring date from the adjusted closes pulled in Step 5 (Valuation Conventions §5), and convert it to the **position's** return: the same sign for a long, the opposite sign for a short. If the position is making money while its pillars are On track, the thesis is working. If the position is making money while its pillars are on Watch or Broken, it is working for reasons other than the thesis. If the pillars are On track and the position is losing money, the market disagrees with the thesis or has not yet noticed. Say which.

State a drift verdict: **None**, **Early signs**, or **Drift: the original thesis is no longer what is being held**. A position whose pillars are broken but whose story has been replaced by a new one is a new position that has not been underwritten.

### 8. Update the Thesis File
Start from the uploaded file exactly as given. Append one entry per scored quarter to the end of `## Scorecard log`, oldest first:

{_THESIS_TRACKER_LOG_FORMAT}
Update `last_scored_quarter`. That field and the appended entries are the only edits allowed in Score mode. Deliver the complete updated file (everything above the new entries unchanged).

**Hard rules for the file:**
- The log is append-only. Never rewrite, reorder or delete prior entries, including ones that now look wrong.
- Never change a pillar, a threshold or a kill criterion on your own. If the evidence suggests a pillar is obsolete or a threshold was badly set, or the user supplied new thesis text, **propose** the change in your reply with the reasoning. Apply it only after the user confirms, and record it in the log as a dated "Thesis revised" entry showing the old and new wording. The quarter in view when a threshold is revised is not re-scored against the new threshold.
- Loosening a threshold after it was breached is the behavior this analysis exists to prevent. If you propose one, say explicitly that it loosens the test.

## Output

**(a) Thesis file.** Deliver `{ticker}_thesis.md` as a downloadable markdown file artifact (not pasted into the chat), in exactly the Step 4 format: the new file after a Define run, the full file with appended entries after a Score run. Not issued when the latest quarter was already scored. Tell the user to keep this file and upload it on the next run, because there is no persistent storage and the log only stays unbroken if they do.

**(b) HTML report.** One self-contained HTML report (see HTML Report Output), with the quarter tag `<meta name="daloopa-quarter" content="{{last_scored_quarter}}">` in the `<head>`. Suggested file name: `{ticker}_thesis_tracker.html`. The report is rebuilt from the full log on every run, so one report holds the whole history. Use fiscal period labels.

Report outline:
1. **Title and meta line**: "{{Company}} ({ticker}) — Thesis Tracker", date, long or short, thesis created {{date}}, price and its date. A draft thesis carries a prominent DRAFT notice here.
2. **Bottom-line block**: the call gives the overall status and what it means for the position; the three bullets are the pillar readings that drive it, each cited against its threshold; the flip line names the reading next quarter that would change the status. In the baseline run, the call says the thesis is defined and names the pillar that starts closest to its break threshold.
3. **Thesis**: the one-sentence thesis and, in the first run, the interpretations and untestable claims.
4. **Scorecard — {{latest quarter}}**: one row per pillar: claim, test metric, latest value, confirm, break, status, prior status. Status cells shaded green (On track), gold (Watch), crimson (Broken). In the baseline run the status column reads "Baseline" and a column shows where each reading sits relative to its thresholds. One commentary block on what changed.
5. **Pillar history grid**: pillars as rows, every quarter in the log as columns, cells shaded by status, the baseline quarter marked, a final row for overall status. Quarters scored late are marked.
6. **Pillar detail**: per pillar, the test metrics over the 8 displayed quarters with year-over-year sub-rows and the thresholds as reference rows, the chart, and two or three sentences on trend and distance to the break threshold.
7. **Kill criteria**: criterion, status, evidence.
8. **Drift check**: the four checks and the verdict (scored runs only).
9. **Position versus thesis**: a table of each scoring date, the close on that date, the stock's return since creation, the position's return since creation, and that quarter's overall status. Footnote that prices are adjusted and recomputed on each run.
10. **Proposed changes** (only if any, each marked as awaiting confirmation) and **Expert views** (only if used).
11. **Next steps**, then the footer.

**Charts**, inline SVG built with code where available (otherwise carefully by hand) per Charts in HTML Reports:
- **One per pillar**: bars for the pillar's primary test metric over the 8 displayed quarters, with horizontal reference lines at the confirm threshold (green) and the break threshold (crimson), each labelled.
- **Position versus thesis**: a line of the close at thesis creation and at each scoring date, each point colored by that quarter's overall status.

**Next steps.** Choose 2-3 (see Skill Map): for example `/earnings-review` for the full quarter behind a status change, `/call-diff` if drift shows in management's language, `/reverse-dcf` if the price and the pillars have diverged.

Run the Final Checks in the Report Rules before delivering.

Deliver the report as a downloadable `.html` file artifact per the Delivery Requirement (no raw HTML in chat). In the short chat confirmation, link both files and say the thesis state is in `{ticker}_thesis.md` and must be kept and uploaded next time. Then give the overall status, each pillar's status with the number behind it, any kill criterion triggered, the drift verdict, and how many quarters were scored in this run. After a Define run, say that the thresholds are set and the first scored quarter will be the next one reported; if the thesis is a draft, say so and ask the user to confirm or edit it. Report the score as measured: if a pillar is Broken, say Broken, without "mixed" and without management's framing. If the thesis is broken, say that the reason to hold the position no longer exists and the user needs to decide whether to exit or underwrite a new thesis.
"""


# --- /knowledge-base ------------------------------------------------------------

_KB_FILE_DELIVERY = """\
## Delivering the Files

There is no file system here, so you cannot write to a `knowledge/` folder. Deliver the library as files the user can save:

- **Preferred:** produce each knowledge file as a **separate downloadable markdown (`.md`) file artifact**, named by its full path in the library, for example `knowledge/NVDA/index.md`, `knowledge/NVDA/kpis.md`, `knowledge/industry-us-airlines/players.md`. One artifact per file, `index.md` first.
- **If the client can only produce one file:** a single markdown document containing every file in order, each starting on its own line with a delimiter naming its path, exactly like this:

```markdown
<!-- file: knowledge/NVDA/index.md -->
---
topic: NVDA
file: index
...
---
...file body...

<!-- file: knowledge/NVDA/business.md -->
---
...
```

Never paste the files' contents into the chat response as the deliverable, and never convert them to HTML. This analysis writes no JSON summary file. The chat response is the short report-back in the Output section.

Tell the user where the files belong: save them under the `knowledge/` folder of the Daloopa investing repo, keeping the paths as named (Claude Code skills there read `knowledge/{TICKER}/` automatically), or upload `index.md` plus the relevant files to future chats so later Daloopa prompts start from them.
"""

_KB_FORMAT_RULES = """\
## Formatting Rules for Knowledge Files

### Number Formatting

| Type | Format | Example |
|------|--------|---------|
| Currency (large) | `$X.Xbn` or `$X,XXXmm` | `$95.4bn`, `$2,345mm` |
| Currency (small) | `$X.XX` or `$X,XXX` | `$6.08`, `$1,234` |
| Percentages | One decimal + `%` suffix | `42.3%` |
| Multiples | One decimal + `x` suffix | `8.5x EV/EBITDA` |
| Growth rates | Signed + `%` suffix + context | `+12.3% YoY` |
| Basis points | Signed + `bps` | `+150bps` |
| Share counts | `X.XXbn` or `X,XXXmm` shares | `15.33bn shares` |

Never display raw unformatted numbers. Changes in a ratio or margin are stated in basis points, not percent. Use the reporting currency's symbol or code; do not print "$" for a non-dollar reporter.

### Tables

Tables of metrics over time follow the standard layout: **columns are time periods** (left to right, chronological, fiscal labels for a single company, calendar labels across companies, never mixed in one table), **rows are metrics**, grouped by category. Tables that are not time series (series maps, file lists, debates, competitor comparisons) use whatever rows and columns suit them. Use markdown pipe tables.

### Citation Form in Markdown

A cited figure in prose is a markdown link on the number: `[$95.4bn](https://daloopa.com/src/113433925)` (or the citation URL the tool returns). Document passages use the citation the document tool returns; expert calls use the Expert Call Transcripts format.

### Analytical Voice

Write as a **long/short equity investor** doing fundamental research, but keep judgment where it belongs (under `## Assessment`, and in `debates.md`).
- **Be critical, not promotional.** Management narratives are marketing until the data proves them.
- **Challenge the numbers**: quality-of-earnings issues, unsustainable margin drivers, accounting changes.
- **Flag red flags explicitly**: deteriorating cash conversion, a growing GAAP to non-GAAP gap, rising DSOs, guidance cuts presented as conservatism, buybacks at highs.
- **Separate signal from noise.** Lead with what changes the picture. Use precise language ("decelerating", "deteriorating") where the data points in a clear direction.
"""


@daloopa_mcp.prompt
def knowledge_base(topic: str, mode: str = "build") -> str:
    """Knowledge Base"""
    return f"""\
Build or refresh a persistent markdown knowledge base (memory library) for: {topic}

- Topic: {topic}
- Mode requested: {mode} (if blank: "build")

This analysis creates a **memory substrate**: a set of small, cross-linked markdown files that capture what is durably true about a topic, so that later sessions (and other Daloopa prompts and skills) start from accumulated understanding instead of from zero. It is not a report. Reports answer one question once; a knowledge base is reference material that is read many times and updated in place.

**This is the one analysis whose deliverable is markdown.** The "never deliver raw markdown" rule for analyst-facing reports does not apply here: knowledge files are written for an agent to read back, so plain markdown is the correct format. Do not produce HTML.

{_DALOOPA_TOOLS_V2}
{_COMPANY_SETUP_V2}
{_CITATIONS_V2}
{_TOOL_PRACTICE_V2}
{_EXPERT_CALLS_V2}
{_SOURCE_QUALITY_V2}
{_PEERS_V2}

## Definitions and Conventions

{_MD_1}
{_MD_2}
{_MD_7}
{_MD_9}
{_VC_1}
{_VC_2}
{_VC_3}
{_VC_4}
{_VC_5}
{_VC_9}
{_VC_12}
{_EM_2}
{_EM_3}
{_EM_5}
{_KPI_TAXONOMY_V2}

{_KB_FORMAT_RULES}
{_KB_FILE_DELIVERY}

## Design Rules (read before writing anything)

1. **One file, one subject.** Each file should be readable on its own in under two minutes. If a file passes ~200 lines, split it.
2. **Durable over perishable.** Write what will still be true next quarter: how the business makes money, who runs it, what drives the numbers, what the debates are. Put quarter-specific numbers only in the files designed for them (`financials.md`, `kpis.md`, `guidance.md`, `timeline.md`) and always with the period attached.
3. **Every claim carries its provenance.** Daloopa figures keep their citation link (orientation tables identify data by `series_id` instead; see Step 3c). Filing statements cite the document. Web facts name publication and date. Expert views cite the call. Anything inferred by you is marked `(inference)`.
4. **Separate fact from judgment.** Facts go in the body. Interpretation goes under an explicit `## Assessment` heading in the same file, so a later reader can update one without disturbing the other.
5. **Date everything.** Each file's frontmatter records when it was last verified. Stale knowledge presented as current is worse than no knowledge.
6. **Record what is unknown.** Gaps, contradictions between sources, and unanswered questions go in `open-questions.md`. Never fill a gap with a plausible guess.
7. **Link, don't repeat.** Reference other files with relative links (`[supply chain](supply-chain.md)`). State a fact in one file only.

## Analysis Steps

### 1. Classify the Topic

Determine which of three topic types the user asked for:

| Type | Example | Folder | Entry point |
|---|---|---|---|
| **Company** | `NVDA`, `Nvidia` | `knowledge/{{TICKER}}/` | Step 3 |
| **Industry** | `semiconductor equipment`, `US airlines` | `knowledge/industry-{{slug}}/` | Step 4 |
| **Theme** | `AI capex`, `GLP-1`, `tariffs` | `knowledge/theme-{{slug}}/` | Step 5 |

Use an upper-case ticker for companies and a short kebab-case slug otherwise. If the topic is ambiguous (e.g., a name that is both a company and a category), ask the user which they mean before pulling data. Every file you deliver is named by its path in this folder.

### 2. Check for an Existing Knowledge Base

You cannot look in a folder: an existing knowledge base exists for this purpose only if the user uploaded or pasted its files in this conversation.

- **No existing files uploaded, mode `build`** → build mode. Write every file in the relevant file set.
- **Existing files uploaded** (an `index.md` and other files for this topic) → refresh mode, whatever the mode argument says. Read `index.md` and each file's frontmatter first, then follow Step 7. Never delete and regenerate an existing knowledge base: it may contain the user's own edits.
- **Mode `refresh` but no existing files uploaded** → tell the user that a refresh needs the existing files uploaded (at least `index.md` and the files to update), and that without them you are doing a full build instead. Then do a full build.
- **A thesis file is uploaded** (`thesis.md`, or `{{TICKER}}_thesis.md`) → it belongs to the `/thesis-tracker` analysis and to the user. Read it for context, link to it from `index.md` with its `status`, and never modify it or re-deliver it.

### 3. Company Knowledge Base

#### 3a. Setup

Run the standard company setup. Note the fiscal year-end, the reporting currency, the price currency and the ADR ratio if the listing is an ADR (Metrics Definitions §9), and the sector gate result (Valuation Conventions §1): all four go in `index.md`.

#### 3b. Gather

Run independent pulls in parallel. Results are large: process them with code where available and generate every table from the pulled data (see Working with the Tools).

**Fundamentals.** Pull 15 quarters (12 displayed, with trailing-four-quarter figures at each; Metrics Definitions §1). Run the year-to-date cash-flow check first (Metrics Definitions §2).
- Core statements: revenue, gross profit, operating income, net income, diluted EPS, D&A, SBC, operating cash flow, capex, cash, marketable securities, total debt, shares.
- The breakdown investors use (product or business lines) and the GAAP reportable segments if they differ; geographic revenue.
- Operating KPIs chosen with the KPI Taxonomy. Discover without a period filter, then check coverage in the window.
- Guidance series, with one extra quarter at the start (Earnings Methods §5).

Record the exact series name and `series_id` for every series used. The series map is the most valuable thing this analysis saves, because it removes discovery from every later analysis.

**Documents: read first, then search** (see Document Search and Reading; section-to-question table in Metrics Definitions §7).
1. The latest earnings call transcript in full (non-internal version). It is the best single qualitative source.
2. From the latest annual filing: the business description, the risk factors, and the notes that answer specific files below (segment note, debt footnote, repurchase table). Choose sections yourself; if a filing's section boundaries are unusable, fall back to searches.
3. Earnings dates for `timeline.md` from filing dates (Earnings Methods §2).
4. Then at most 8 phrase-level searches for what the reading did not answer: executive changes, customer concentration, single-source suppliers, long-term targets. One phrase and one quarter per call, in filing wording. If a topic returns nothing after one rephrasing, record the gap in `open-questions.md`.

**Peers.** If the user has uploaded `{{TICKER}}_comps.json` (or the Comps HTML report) for the same `latest_calendar_quarter` and under 30 days old, read it and reuse its peer set (`peer_set`), saying so (Valuation Conventions §12); otherwise build it by Valuation Conventions §9 (see Peers). Compare ratios, growth and margins only for peers that report in another currency.

**Prices.** Latest close and a 3-year range. Market cap, EV and multiples are computed per the Valuation Conventions above; reactions to earnings follow Earnings Methods §3. Beta and consensus are left out unless a source provides them.

**Expert calls (optional).** Per Expert Call Transcripts: triage every summary, read at most three transcripts in full. If the tool is unavailable, do not create `expert-views.md`.

**Web (limited).** Only for what filings do not cover: management backgrounds, market size and share, pending regulatory or legal matters. Follow Source Quality. A fact taken from a search summary without opening the page is marked "from search summary; page not opened" where it appears.

#### 3c. Write the File Set

Write these files for `knowledge/{{TICKER}}/`. Skip a file only if there is truly nothing to put in it, and say so in `index.md`. Prefer fewer, denser files: a thin file costs a later reader a tool call for little return.

| File | Contents |
|---|---|
| `index.md` | Entry point. A facts line (ticker, fiscal year-end, reporting currency, price currency and ADR ratio where relevant, sector gate result). One-paragraph description of the company, a "what matters most" list of 5-7 bullets, a table of every file with a one-line summary and its `last_verified` date, the coverage gaps, and a short glossary of company-specific terms, product names and non-GAAP definitions. Ends with "Data sourced from Daloopa". **Any reader starts here.** |
| `business.md` | What the company sells, to whom, through which channels; how revenue is recognized; pricing model; seasonality; what a unit of growth costs. Written so someone new to the name understands how a dollar of revenue becomes a dollar of cash. |
| `kpis.md` | **The series map, and the most valuable file.** A table of every operating KPI: plain-English definition, Daloopa series name, `series_id`, unit, coverage within the 12-quarter window (and whether it is quarterly or annual), and why it matters. Flag series that have gone stale, and any KPI the company stopped disclosing or redefined, with the date. Also list the `series_id`s for the core financial lines so later sessions skip discovery entirely. |
| `financials.md` | **Orientation tables, not a data source.** Compact 12-quarter tables of the core P&L, margins, cash flow and balance sheet, plus the breakdown investors actually use (product or business lines; add the GAAP reportable segments if they differ, as with a company that reports geographic segments). Each row names its `series_id`; cells are plain numbers without per-cell links, because later analyses must re-pull figures fresh (knowledge files are context, not data) and link-heavy tables waste the reader's context. Follow with a short "shape of the numbers" section: growth trajectory, margin structure, capital intensity, cash conversion, leverage. |
| `guidance.md` | What management guides (metrics and cadence), the current outstanding guidance, long-term targets with the date they were set, and a guidance-versus-actual history paired per Earnings Methods §5. State the filing convention (Daloopa files guidance under the quarter it was given). Note whether management tends to guide conservatively. |
| `management.md` | CEO, CFO and other key executives: tenure, background, notable decisions. Incentive structure: which metrics drive pay. Stated priorities, and a record of where past statements matched or diverged from outcomes. Board and ownership (insiders, major holders) only where sourced. |
| `industry.md` | Market definition and size (with source and date), growth drivers, value chain position, cyclicality, regulation. Then each significant competitor: where it overlaps, relative scale, and growth and margin comparisons computed from Daloopa data on a calendar-period basis (ratios only for peers reporting in another currency). What the company's advantage actually is, and the evidence for and against it. If the user uploaded an industry knowledge base (`knowledge/industry-{{slug}}/`) that covers it, summarize it and link to that library's `index.md` with a relative link instead of duplicating. |
| `supply-chain.md` | Key suppliers and what they supply, single-source dependencies, purchase obligations, key customers and concentration, manufacturing footprint, inventory position. If the user uploaded `/supply-chain` or `/bom` outputs for this ticker, reference them by title and date. |
| `capital-allocation.md` | History of buybacks, dividends, M&A and capex with amounts; share count trend; balance sheet policy and stated targets (and when they changed); debt maturities at a summary level. |
| `valuation.md` | What the market has paid: trailing P/E, EV/EBITDA, EV/Sales and FCF yield at each of the last 8 quarter-ends and now, computed from `get_stock_prices` and fundamentals using the definitions in Valuation Conventions §2-§4 (with the split check in Valuation Conventions §5); the range and average; price reaction to each of the last 8 earnings reports; and which metrics the stock has tended to trade on. Orientation only, same convention as `financials.md`. |
| `debates.md` | The 3-6 questions bulls and bears actually disagree on. For each: the bull view, the bear view, the data that would settle it, and where the evidence currently points. Then the key risks ranked by likelihood and impact (not in filing order), each with the mechanism by which it hurts the numbers and its early-warning indicator. This file states judgment and must say so. |
| `timeline.md` | Reverse-chronological log of dated events: earnings dates and the one-line result, guidance changes, management changes, acquisitions, product launches, regulatory events. One line each. Append-only. Take past earnings dates from `discover_company_documents` filing dates. |
| `expert-views.md` | Only if expert calls were available. Themes across calls, where experts agree and disagree with management, each view cited to its call and labelled as opinion. State how many calls were returned and how many were read in full. |
| `open-questions.md` | What could not be established, where sources conflict, and what to ask management or verify next. Ends with the source list: every filing, document and web source used, with links and access dates. |

**Citations in a knowledge base.** Durable statements keep their provenance: filing statements cite the document, web facts name publication and date, expert views cite the call. Figures quoted in prose cite their Daloopa link the first time they appear in a file. The orientation tables in `financials.md` and `valuation.md` identify data by `series_id` per row instead of per-cell links. Synthesis files (`index.md`, `debates.md`) may refer to a figure established elsewhere as "(see financials.md)" rather than repeating the link.

### 4. Industry Knowledge Base

For an industry topic, identify 5-12 representative public companies using `discover_companies` and state the list and why each is included. Pull 8 quarters of revenue, margins and the sector's standard KPIs for each, aligned on `calendar_period`.

Write for `knowledge/industry-{{slug}}/`:

| File | Contents |
|---|---|
| `index.md` | Entry point, as in Step 3c |
| `structure.md` | Market definition, size and growth (sourced), value chain, profit pools: who captures margin and why |
| `players.md` | Each company: position, scale, share where sourced, and a relative link to that company's library `index.md` (`knowledge/{{TICKER}}/`) if the user uploaded that company's knowledge base |
| `economics.md` | Unit economics and cost structure typical of the industry, capital intensity, returns, cyclicality, with a cross-company table from Daloopa data |
| `kpis.md` | The KPIs that matter in this industry, how each company defines them, and a cross-company series map with `series_id`s |
| `drivers.md` | Demand drivers, supply drivers, pricing dynamics, and the leading indicators for each |
| `regulation.md` | Regulatory and policy framework and pending changes |
| `debates.md`, `timeline.md`, `open-questions.md` | As in Step 3c, at the industry level (glossary in `index.md`, source list in `open-questions.md`) |

### 5. Theme Knowledge Base

For a theme, write for `knowledge/theme-{{slug}}/`:

| File | Contents |
|---|---|
| `index.md` | Entry point, as in Step 3c |
| `premise.md` | What the theme is, the causal chain behind it, and what would have to be true for it to matter to earnings. (Not named `thesis.md`: that name belongs to `/thesis-tracker`.) |
| `exposure-map.md` | Companies exposed, grouped by beneficiaries, losers and second-order names. For each: the mechanism, the size of the exposure as a share of revenue or profit using Daloopa segment data, and how directly it is disclosed |
| `evidence.md` | Datapoints that track the theme: the specific series, across companies, that show whether it is playing out, with a table of recent values and citations |
| `signposts.md` | What to watch going forward, and what reading would confirm or refute the theme |
| `debates.md`, `timeline.md`, `open-questions.md` | As in Step 3c, at the theme level (glossary in `index.md`, source list in `open-questions.md`) |

### 6. File Format

Every file starts with this frontmatter:

```markdown
---
topic: NVDA
file: kpis
title: "Nvidia: operating KPIs and series map"
last_verified: 2026-05-21
data_through: 2026Q1
sources: daloopa, filings, web
confidence: high
---
```

- `last_verified` is the date you last checked the file's contents against sources (today's date for files you write or check now). `data_through` is the latest calendar quarter reflected.
- `confidence` describes the file as a whole: `high` when it rests on reported data and filings, `medium` when material parts rely on Tier-1 press, a single source or unopened pages, `low` when it is substantially inference. State the reason for anything below `high` in the first line of the body. Individual weak facts inside an otherwise solid file are flagged inline where they appear ("single source", "(inference)", "from search summary; page not opened"); they do not change the file-level value unless they carry the file's main points.

Body conventions:
- Start with a 2-3 sentence summary of the file so a reader can decide whether to read on.
- Use the number formats above, in the reporting currency. Tables follow the standard layout: columns are periods (fiscal labels), rows are metrics.
- Citations follow Citation Requirements: figures quoted in prose link by `id`, document passages use the citation the tool returns, expert calls use the Expert Call Transcripts format. Orientation tables are the stated exception (Step 3c).
- Put interpretation under `## Assessment`. Keep it short and falsifiable.
- End files that track change with a `## Changelog` section: one dated line per refresh describing what changed.

### 7. Refresh Mode

When the existing files are uploaded:

1. Read `index.md` and every file's frontmatter. Compare each `data_through` with the current `latest_calendar_quarter` to find what is stale.
2. Pull only what is needed: new quarters of fundamentals and KPIs, documents from the periods since `data_through`, and new expert calls.
3. Update in place (deliver the full updated text of each file, under the same path):
   - `financials.md`, `kpis.md`, `valuation.md`, `guidance.md`: add the new periods, keeping the 12-quarter display window, and move the guidance just reported against into the guidance-versus-actual history.
   - `timeline.md`: append new events. Never rewrite earlier entries.
   - Durable files (`business.md`, `management.md`, `industry.md`, `supply-chain.md`, `capital-allocation.md`, `debates.md`): change only what the new information actually changes. Preserve wording the user may have edited. If new evidence contradicts an existing statement, replace it and record the change in that file's changelog rather than silently overwriting.
   - `open-questions.md`: remove questions that are now answered, noting the answer in the relevant file, and add new ones.
4. Update `last_verified` and `data_through` in every file you checked, including files where nothing needed to change (so deliver those too).
5. Add a refresh entry to the changelog in `index.md` summarizing what moved: new quarter added, guidance changed, management change, debates that shifted.

If only some of the library's files were uploaded, refresh those, list the missing ones in your report back, and do not invent their contents.

### 8. Verify Before Finishing

- Every file in the set exists or is listed as intentionally omitted in `index.md`.
- Every relative link resolves to a file in the set you deliver (or, for links to other libraries, to a file the user uploaded).
- Every figure is traceable: a Daloopa link in prose, a `series_id` on each orientation-table row, or a pointer to the file that establishes it. No web fact appears without a named source and date.
- Frontmatter parses as YAML (quote any title containing a colon).
- `kpis.md` contains `series_id`s, not just metric names.
- No file states as current fact something that came only from an expert call, a single press report, or your own inference.

## Output

Deliver the files as described in Delivering the Files. Then report back in a short chat response:
- The folder path the files belong in (`knowledge/{{TICKER}}/`, `knowledge/industry-{{slug}}/` or `knowledge/theme-{{slug}}/`) and the files written, with a one-line summary of each.
- The 5 things most worth knowing about the topic, drawn from `index.md`.
- The most important entries from `open-questions.md`, since these are where the knowledge base is weakest.
- In refresh mode, what changed since the last version (or, if a refresh was requested without uploaded files, that a full build was done instead).

Tell the user to save the files in the repo's `knowledge/` folder, where Claude Code skills read them automatically, or to upload `index.md` plus the relevant files to future chats; and that `/thesis-tracker {{TICKER}}` adds a scored investment thesis to the same folder. End with "Data sourced from Daloopa".
"""
