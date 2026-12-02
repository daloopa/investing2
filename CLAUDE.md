# Daloopa Financial Analysis Toolkit

This is a financial analysis toolkit powered by Daloopa's institutional-grade financial data, designed for analysts doing fundamental equity research and investment banking work.

## Analyst Context
- Perspective: long/short equity, fundamental analysis
- Data source: Daloopa MCP server (fundamentals, KPIs, filings and transcripts, stock prices, optional expert calls)
- Other market data (beta, risk-free rate, consensus): optional, from whatever the user has configured; see `.claude/skills/data-access.md` Section 2
- All analysis should be thorough, data-driven, and cite sources

## Shared References
Every skill reads the references it names before starting. They live in `.claude/skills/`:

| File | Covers |
|---|---|
| `data-access.md` | Tools, standard company setup, periods, prices, citations, firm attribution, knowledge base, skill map and reuse, tool behavior |
| `design-system.md` | Number formats, tables, commentary, report structure, bottom-line block, charts, final checks, typography |
| `report-template.html` | The HTML/CSS template every HTML report is written from |
| `kpi-taxonomy.md` | Operating KPIs by business model |
| `valuation-conventions.md` | Share count, enterprise value bridge, multiples, free cash flow, discounting, total shareholder return |
| `metrics-definitions.md` | Ratio definitions, pull windows, year-to-date cash flows, which filing sections to read |
| `earnings-methods.md` | Earnings dates, reaction windows, guidance vs. actuals pairing, the expectations bar, transcript reading |
| `modeling-conventions.md` | Reading a user's existing model (model maintenance skills only) |

A definition lives in exactly one of these files. Skills cite it; they do not restate it.

## MCP Tool Workflow
Every skill starts with the standard company setup in `data-access.md` Section 1.2. The Daloopa tools, in the order they are usually needed:

1. **`discover_companies`** — look up a company by ticker or name (`company_id`, `industry_id`, `latest_calendar_quarter`); with `industry_id`, list industry peers
2. **`discover_company_series`** — find the financial metrics and KPIs available for the company
3. **`get_company_fundamentals`** — pull data for specific series and periods
4. **`discover_comparable_companies_metrics`** / **`get_comparable_companies_fundamentals`** — peer metrics on a common basis
5. **`discover_company_documents`** / **`get_document_content`** — list filings and read a filing or section in full
6. **`search_documents`** — keyword search across filings and transcripts
7. **`get_stock_prices`** — daily OHLCV for current price, history, and computed multiples
8. **`get_expert_call_transcripts`** — expert call interviews (optional, firm-gated; skills never block on it)

The period parameter is `calendar_periods` on the series and fundamentals tools and `calendar_quarters` on `search_documents`. When running a skill from this repo, the local `SKILL.md` is the skill: do not call the server's `list_skills` / `get_skill`.

## Conventions in Brief
The references above are authoritative. The points most often needed:

- **Citations**: every reported Daloopa figure links to its source by the datapoint's `id`; computed figures are marked "(calc.)" with their inputs cited in the same report (`data-access.md` Section 4).
- **Tables**: columns are time periods, rows are metrics, for any table of metrics over time.
- **Every report opens with a bottom-line block** (the call, three cited numbers, what would change the view), includes inline SVG charts plotted only from figures in its tables, and ends with "Next steps".
- **Guidance vs. actuals**: the pairing rules are in `earnings-methods.md`, which is the canonical statement.
- **KPIs**: always discover and include company-specific operating KPIs beyond standard financials (`kpi-taxonomy.md`).
- **Firm attribution**: "Prepared by {firm}" appears only when the user gives a firm name. Every output carries "Data sourced from Daloopa".

## Reports
Generated analysis is saved to `reports/`, and knowledge bases to `knowledge/`. Both are gitignored, so each analyst generates their own.

## Available Commands

### Setup
- `/setup` — Walk through initial setup and authentication

### Building Block Skills (HTML reports)
- `/earnings-review TICKER` — Full earnings analysis with guidance tracking
- `/earnings-prep TICKER` — Pre-earnings preparation report for the night before a company reports
- `/earnings-flash TICKER` — Rapid first-read earnings flash
- `/tearsheet TICKER` — Quick company overview
- `/industry TICKER1 TICKER2 ...` — Cross-company industry comparison
- `/bull-bear TICKER` — Bull/bear/base scenario framework
- `/guidance-tracker TICKER` — Track management guidance accuracy
- `/inflection TICKER` — Auto-detect biggest metric accelerations/decelerations
- `/capital-allocation TICKER` — Deep dive into buybacks, dividends, shareholder yield
- `/dcf TICKER` — Discounted cash flow valuation with sensitivity analysis
- `/comps TICKER` — Trading comparables with peer multiples and implied valuation
- `/precedent-transactions TICKER` — Precedent M&A transactions with deal multiples and implied valuation
- `/supply-chain TICKER` — Interactive supply chain dashboard mapping suppliers, customers, and financial interdependencies
- `/unit-economics TICKER` — Bottoms-up unit economics decomposition
- `/working-capital TICKER` — Cash conversion cycle and working capital deep-dive
- `/reverse-dcf TICKER` — Market-implied expectations: what growth and margins the price requires
- `/sotp TICKER` — Sum-of-the-parts valuation by segment
- `/football-field TICKER` — Valuation summary across DCF, comps, precedents and trading range
- `/lbo TICKER` — Leveraged buyout analysis with sponsor returns
- `/merger-model ACQUIRER TARGET` — Accretion/dilution merger model for two public companies
- `/buyer-universe TICKER` — Strategic and financial buyers with capacity to pay
- `/profile TICKER1 [TICKER2 ...]` — Pitch-book company profile strips, one page per company
- `/activism TICKER` — Activist vulnerability assessment and likely playbook
- `/credit TICKER` — Capital structure, maturity wall, leverage and coverage
- `/forensic TICKER` — Accounting red-flag review and earnings quality screen
- `/bom TICKER [PRODUCT]` — Product bill of materials: components, suppliers, costs, margin impact
- `/read-across TICKER` — What one company's results imply for suppliers, customers and peers
- `/call-diff TICKER` — Quarter-over-quarter changes in management language
- `/expert-synthesis TICKER` — Synthesis of expert calls against management and the numbers
- `/screen TICKER1 TICKER2 ... [criteria]` — Idea-generation screen across a universe of companies

### Knowledge Base (markdown, saved to `knowledge/`)
- `/knowledge-base TOPIC [refresh]` — Build or refresh a persistent memory library for a company, industry or theme
- `/thesis-tracker TICKER [thesis text]` — Define an investment thesis once, then score it each quarter (state in `knowledge/{TICKER}/thesis.md`)

When `knowledge/{TICKER}/` exists, every skill reads it for context before pulling data (`data-access.md` Section 6). Knowledge files are context only: figures are always pulled fresh from Daloopa.

### Investment Deliverables (.html, .xlsx, .pdf)
- `/research-note TICKER` — Generate professional HTML research note (Word version on request)
- `/build-model TICKER` — Build multi-tab Excel financial model
- `/comp-sheet TICKER` — Multi-company industry comp sheet Excel model with deep KPIs
- `/initiate TICKER` — Initiate coverage: generates both research note + Excel model
- `/update TICKER` — Refresh existing coverage with latest quarter's data
- `/ib-deck TICKER` — Generate institutional-grade pitch deck (HTML → PDF)

### Model Maintenance (user's existing .xlsx; edits go to a copy in reports/)
- `/port-replicate-model TICKER [instructions]` — Replicate an existing model/template for a new company, linked to the user's data tab
- `/fix-debug-audit [RANGE] [instructions]` — Audit a model, localize a balance break, reconcile a restatement, or apply a targeted edit

### Internal
- `meta-skill` — Maintainer tool that converts skills into MCP prompt functions. Not a user-facing analysis command.

## Infrastructure
Python scripts in `infra/` (project repo only; skills work without them). Each documents its arguments with `--help`; `data-access.md` Section 5 lists the commands.

- `infra/market_data.py` — Third-party market data fallback via yfinance and FRED (beta, risk-free rate, multiples for uncovered peers)
- `infra/chart_generator.py` — PNG charts for Word and deck outputs (HTML reports use inline SVG)
- `infra/projection_engine.py` — Forward financial projections
- `infra/excel_builder.py` — Multi-tab Excel model builder (single-company)
- `infra/comp_builder.py` — Multi-company comp sheet Excel builder
- `infra/docx_renderer.py` — Word renderer for the optional Word export of a research note (template: `templates/research_note.docx`)
- `infra/deck_renderer.py` — HTML deck → PDF renderer
- `infra/pdf_renderer.py` — Markdown → styled HTML → PDF renderer
- `infra/report_differ.py` — Context JSON diff for update tracking
- `infra/workbook_tools.py` — Read/edit an existing workbook (tabs, read, refs, apply to a copy, LibreOffice recalc)

## Plugin
The skills are also distributed as standalone plugins that need no Python infrastructure. `scripts/sync_plugin.sh` is a maintainer tool that copies the skills and shared references into plugin checkouts placed next to this repo; it is not needed to use the toolkit. Plugin builds may carry a simplified `data-access.md`, so a change to a shared rule should be checked there too.

## API Documentation
The `daloopa-docs` MCP server provides direct access to Daloopa's knowledgebase for API usage questions, data coverage, and platform features. A local copy of the docs is also in `daloopa_docs/`. See also: https://docs.daloopa.com
