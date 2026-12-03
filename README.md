# Daloopa Starter Kit for AI Coding Agents

A ready-to-go financial analysis toolkit that connects your AI coding agent to [Daloopa's](https://daloopa.com) institutional-grade financial data. Built for hedge fund analysts (L/S equity, quant) and investment bankers who want AI-assisted fundamental research.

It works with **Claude Code**, **OpenAI Codex**, **Cursor**, and any other agent that supports [Agent Skills](https://agentskills.io) (`SKILL.md` folders) and remote MCP servers. The skills are plain markdown instructions and the data comes through Daloopa's MCP server, so nothing here is tied to one agent.

Produces investment deliverables: **Research Notes (.html)**, **Excel Models (.xlsx)**, **HTML Reports**, and **Pitch Decks (.pdf)**.

## Install (one command)

Inside Claude Code, run:

```
/plugin install daloopa-investing --marketplace daloopa/investing2
```

This installs every skill in this repo plus the Daloopa MCP servers. There is nothing to clone and no API key to set up: the first time a skill calls Daloopa, a browser window opens so you can log in. Then run any skill, for example `/dcf AAPL`. Reports are saved to `reports/` in whatever folder you started Claude Code in.

On Claude Code versions older than 2.1.275, use two steps instead:

```
/plugin marketplace add daloopa/investing2
/plugin install daloopa-investing@daloopa
```

**Updating:** run `/plugin marketplace update daloopa`, then `/plugin update daloopa-investing@daloopa`. **Removing:** run `/plugin uninstall daloopa-investing@daloopa`.

**When to clone instead:** the skills that build Excel models, PDF decks or Word documents (`/build-model`, `/comp-sheet`, `/initiate`, `/ib-deck`, `/research-note`, `/update`, `/lbo`, `/merger-model`) use the Python scripts in `infra/`, which expect to run from inside this repo. If you need those outputs, follow the [Quick Start](#quick-start) below. All HTML report skills work fully from the plugin.

## Prerequisites

- **An AI coding agent** that supports Agent Skills and MCP, such as [Claude Code](https://docs.claude.com/en/docs/claude-code), [OpenAI Codex](https://developers.openai.com/codex) or [Cursor](https://cursor.com)
- **Daloopa account** — Sign up at [daloopa.com](https://daloopa.com)
- **Python 3.9+** — For infrastructure scripts (Excel models, PDF decks, optional Word export, market-data fallback). The HTML report skills need no Python.

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/daloopa/investing2.git && cd investing2

# 2. Install Python dependencies (optional: only Excel, PDF and Word outputs need them)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Then connect your agent, below. The first time a skill calls a Daloopa tool, OAuth opens in your browser to log you in. No API keys or `.env` files are needed.

### Claude Code

Everything is pre-configured: skills in `.claude/skills/`, MCP servers in `.mcp.json`, project instructions in `CLAUDE.md`.

```bash
claude
/setup
```

`/setup` walks through authentication, verifies the connection and runs a first query. Run any skill as a slash command, for example `/tearsheet AAPL`.

### OpenAI Codex

Codex reads skills from `.agents/skills/` and project instructions from `AGENTS.md`. Point both at the existing files:

```bash
mkdir -p .agents && ln -s ../.claude/skills .agents/skills
ln -s CLAUDE.md AGENTS.md
```

Add the Daloopa MCP servers to `~/.codex/config.toml`:

```toml
[mcp_servers.daloopa]
url = "https://mcp.daloopa.com/server/mcp"

[mcp_servers.daloopa-docs]
url = "https://docs.daloopa.com/mcp"
```

Log in once, then start Codex in the repo:

```bash
codex mcp login daloopa
codex
```

Ask for a skill by name, for example "run the tearsheet skill for AAPL". Older Codex versions may need `experimental_use_rmcp_client = true` in `config.toml` for OAuth on remote servers. See the Codex docs on [skills](https://developers.openai.com/codex/skills) and [MCP](https://developers.openai.com/codex/mcp).

### Cursor

Cursor's agent loads skills from `.claude/skills/` automatically. Add the MCP servers to `.cursor/mcp.json` in the repo (or `~/.cursor/mcp.json` for all projects):

```json
{
  "mcpServers": {
    "daloopa": { "url": "https://mcp.daloopa.com/server/mcp" },
    "daloopa-docs": { "url": "https://docs.daloopa.com/mcp" }
  }
}
```

Agent Skills support in Cursor is newer; if skills do not appear, check that it is enabled in Cursor's settings. See [Cursor's skills docs](https://cursor.com/docs/skills).

### Other agents

Any agent that supports Agent Skills and remote MCP servers can run the toolkit:

1. **Skills:** point the agent's skills directory at `.claude/skills/` (copy or symlink it to wherever your agent looks).
2. **MCP:** add `https://mcp.daloopa.com/server/mcp` (data) and, optionally, `https://docs.daloopa.com/mcp` (documentation) as remote HTTP MCP servers.
3. **Instructions:** give the agent `CLAUDE.md` as its project instructions (many agents read `AGENTS.md`; a symlink works).

### Notes for agents other than Claude Code

- **Arguments:** the skills use Claude Code's `$ARGUMENTS` placeholder for what follows the command. In other agents, name the ticker in your request ("run the dcf skill for MSFT") and the agent uses that.
- **Commands in this README** are written as Claude Code slash commands (`/dcf AAPL`). In other agents, ask for the skill by name.
- **Shared references:** skills read files such as `../data-access.md` relative to their own folder, so keep `.claude/skills/` together as one directory when you copy or link it.

## Available Commands

In Claude Code, run `/setup` first: it walks through authentication and verifies the connection. In other agents, ask for a skill by name (see Quick Start).

### Building Block Skills (HTML Reports)

| Command | Description | Example | Output |
|---------|-------------|---------|--------|
| `/earnings-review` | Full earnings analysis with guidance tracking | `/earnings-review AAPL` | `reports/AAPL_earnings_review_2025Q3.html` |
| `/earnings-prep` | Pre-earnings preparation report | `/earnings-prep AAPL` | `reports/AAPL_earnings_prep_2026Q1.html` |
| `/earnings-flash` | Rapid first-read earnings flash | `/earnings-flash AAPL` | `reports/AAPL_earnings_flash_2025Q4.html` |
| `/tearsheet` | Quick one-page company overview | `/tearsheet MSFT` | `reports/MSFT_tearsheet.html` |
| `/industry` | Cross-company industry comparison | `/industry AAPL MSFT GOOG AMZN` | `reports/AAPL_MSFT_GOOG_AMZN_industry_comp.html` |
| `/bull-bear` | Bull/bear/base scenario framework | `/bull-bear TSLA` | `reports/TSLA_bull_bear.html` |
| `/guidance-tracker` | Track management guidance accuracy | `/guidance-tracker NVDA` | `reports/NVDA_guidance_tracker_2025Q3.html` |
| `/inflection` | Auto-detect metric accelerations/decelerations | `/inflection AAPL` | `reports/AAPL_inflection_2025Q3.html` |
| `/capital-allocation` | Buybacks, dividends, shareholder yield | `/capital-allocation MSFT` | `reports/MSFT_capital_allocation.html` |
| `/dcf` | DCF valuation with sensitivity analysis | `/dcf AAPL` | `reports/AAPL_dcf.html` |
| `/comps` | Trading comparables with peer multiples | `/comps AAPL` | `reports/AAPL_comps.html` |
| `/precedent-transactions` | Precedent M&A deal comps and multiples | `/precedent-transactions CRM` | `reports/CRM_precedent_transactions.html` |
| `/supply-chain` | Interactive supply chain dashboard | `/supply-chain AAPL` | `reports/AAPL_supply_chain.html` |
| `/unit-economics` | Bottoms-up unit economics decomposition | `/unit-economics SHAK` | `reports/SHAK_unit_economics.html` |
| `/working-capital` | Cash conversion, earnings quality & working capital | `/working-capital AAPL` | `reports/AAPL_working_capital.html` |
| `/reverse-dcf` | Market-implied expectations: what growth and margins the price requires | `/reverse-dcf NVDA` | `reports/NVDA_reverse_dcf.html` |
| `/sotp` | Sum-of-the-parts valuation by segment | `/sotp GOOG` | `reports/GOOG_sotp.html` |
| `/football-field` | Valuation summary across DCF, comps, precedents and trading range | `/football-field AAPL` | `reports/AAPL_football_field.html` |
| `/lbo` | Leveraged buyout analysis with sponsor returns | `/lbo HAS` | `reports/HAS_lbo.html` |
| `/merger-model` | Accretion/dilution merger model for two public companies | `/merger-model ADBE FIGM` | `reports/ADBE_FIGM_merger_model.html` |
| `/buyer-universe` | Strategic and financial buyers with capacity to pay | `/buyer-universe ETSY` | `reports/ETSY_buyer_universe.html` |
| `/profile` | Pitch-book company profile strips, one page per company | `/profile AAPL MSFT` | `reports/profiles_AAPL_MSFT.html` |
| `/activism` | Activist vulnerability assessment and likely playbook | `/activism DIS` | `reports/DIS_activism.html` |
| `/credit` | Capital structure, maturity wall, leverage and coverage | `/credit CCL` | `reports/CCL_credit.html` |
| `/forensic` | Accounting red-flag review and earnings quality screen | `/forensic SMCI` | `reports/SMCI_forensic.html` |
| `/bom` | Product bill of materials: components, suppliers, costs, margin impact | `/bom AAPL iPhone` | `reports/AAPL_iphone_bom.html` |
| `/read-across` | What one company's results imply for suppliers, customers and peers | `/read-across TSM` | `reports/TSM_read_across_2025Q3.html` |
| `/call-diff` | Quarter-over-quarter changes in management language | `/call-diff META` | `reports/META_call_diff_2025Q3.html` |
| `/expert-synthesis` | Synthesis of expert calls against management and the numbers | `/expert-synthesis NVDA` | `reports/NVDA_expert_synthesis.html` |
| `/screen` | Idea-generation screen across a universe of companies | `/screen NVDA AMD AVGO MRVL` | `reports/screen_{slug}_2025Q3.html` |

### Knowledge Base (persistent memory, markdown)

These write to `knowledge/` instead of `reports/`. Other skills read the folder automatically when it exists.

| Command | Description | Example | Output |
|---------|-------------|---------|--------|
| `/knowledge-base` | Build or refresh a memory library for a company, industry or theme | `/knowledge-base NVDA` | `knowledge/NVDA/*.md` |
| `/thesis-tracker` | Define an investment thesis once, then score it each quarter | `/thesis-tracker NVDA` | `knowledge/NVDA/thesis.md` + `reports/NVDA_thesis_tracker.html` |

### Investment Deliverables (.html, .xlsx, .pdf)

| Command | Description | Example | Output |
|---------|-------------|---------|--------|
| `/research-note` | Professional HTML research note (Word on request) | `/research-note AAPL` | `reports/AAPL_research_note.html` |
| `/build-model` | Multi-tab Excel financial model | `/build-model AAPL` | `reports/AAPL_model.xlsx` |
| `/comp-sheet` | Multi-company industry comp sheet model | `/comp-sheet AAPL` | `reports/AAPL_comp_sheet.xlsx` |
| `/initiate` | Initiate coverage (both outputs) | `/initiate AAPL` | `.html` + `.xlsx` |
| `/update` | Refresh coverage with latest data | `/update AAPL` | Updated `.html` + `.xlsx` |
| `/ib-deck` | Institutional-grade pitch deck | `/ib-deck AAPL` | `reports/AAPL_deck.pdf` |

### Model Maintenance (your existing .xlsx)

These work on a model you already built. Workbook, tabs, task and ticker are detected; edits always go to a copy — your original is never overwritten.

| Command | Description | Example | Output |
|---------|-------------|---------|--------|
| `/port-replicate-model` | Replicate a model/template for a new company, linked to your data tab | `/port-replicate-model HGV` | `reports/{name}_port_{date}.xlsx` |
| `/fix-debug-audit` | Audit a model, localize a balance break, reconcile a restatement, or apply a targeted edit | `/fix-debug-audit Model!B10:M80 fix it` | Findings + `reports/{name}_audit_{date}.xlsx` when fixing |

All reports are saved to the `reports/` directory. You can also just ask your agent anything about a company — the skills are shortcuts for common workflows.

## Plugin

The skills are also distributed as standalone plugins for Claude Code and Codex that work in any project with no Python infrastructure, just a Daloopa account. (`scripts/sync_plugin.sh` is a maintainer tool for building the plugins from this repo; you do not need it to use the toolkit.)

## Data Access

### MCP Server (Default — Interactive with Your Agent)

Two MCP servers are used. They are pre-configured for Claude Code in `.mcp.json`; for other agents, add them as shown in Quick Start:

| Server | URL | Purpose |
|--------|-----|---------|
| `daloopa` | `mcp.daloopa.com/server/mcp` | Financial data — fundamentals, KPIs, filings and transcripts, stock prices |
| `daloopa-docs` | `docs.daloopa.com/mcp` | Daloopa knowledgebase — API docs, how-tos, usage help |

The **data server** provides these tools:

| Tool | Purpose |
|------|---------|
| `discover_companies` | Look up companies by ticker or name; list industry peers |
| `discover_company_series` | Find available financial metrics and KPIs for a company |
| `get_company_fundamentals` | Pull financial data for specific metrics and periods |
| `discover_comparable_companies_metrics`, `get_comparable_companies_fundamentals` | Peer metrics on a common basis |
| `search_documents` | Keyword search across filings and transcripts |
| `discover_company_documents`, `get_document_content` | List a company's filings and read one in full |
| `get_stock_prices` | Daily OHLCV stock prices |
| `get_expert_call_transcripts` | Expert call interviews (optional; only for firms with the feature enabled) |

By default, authentication is via OAuth — a browser window opens on your first tool call. No API keys needed.

If you prefer API key auth for the MCP server (e.g., headless environments), send your key as an `x-api-key` header. In Claude Code, update `.mcp.json`:

```json
{
  "mcpServers": {
    "daloopa": {
      "type": "http",
      "url": "https://mcp.daloopa.com/server/mcp",
      "headers": {
        "x-api-key": "${DALOOPA_API_KEY}"
      }
    },
    "daloopa-docs": {
      "type": "http",
      "url": "https://docs.daloopa.com/mcp"
    }
  }
}
```

Then export the key in the shell you start the agent from (`export DALOOPA_API_KEY=...`). In Codex, use `http_headers` or `env_http_headers` under `[mcp_servers.daloopa]` in `config.toml`; other agents take headers in their MCP configuration.

### Direct REST API (Programmatic — Python Scripts)

The same API key also works with the [Daloopa REST API](https://docs.daloopa.com) directly. The `recipes/` directory contains Python scripts for headless automation, batch processing, or building custom pipelines.

| Script | Purpose |
|--------|---------|
| `recipes/company_fundamentals.py` | Look up companies, discover series, fetch fundamentals |
| `recipes/document_search.py` | Search SEC filings for keywords |
| `recipes/export_csv.py` | Bulk export fundamentals to CSV |
| `recipes/download_model.py` | Download pre-built Excel models |
| `recipes/industry_analysis.py` | Cross-industry comparisons via taxonomy |
| `recipes/taxonomy_comparison.py` | Standardized metric comparisons across companies |
| `recipes/poll_for_updates.py` | Monitor companies for new earnings releases |
| `recipes/series_continuation.py` | Track deprecated series and their replacements |

All scripts use `recipes/daloopa_client.py` for authentication (Basic Auth with email + API key).

**Setup for API access:**

```bash
cp .env.example .env
# Edit .env with your credentials:
#   DALOOPA_EMAIL=you@example.com
#   DALOOPA_API_KEY=your_api_key_here
```

Then run any recipe:
```bash
python3 recipes/company_fundamentals.py AAPL
python3 recipes/document_search.py "AI revenue" --companies AAPL MSFT
python3 recipes/export_csv.py AAPL
```

The skills auto-detect which access method is available and use whichever is configured. See `.claude/skills/data-access.md` for details.

Full API docs: [docs.daloopa.com](https://docs.daloopa.com)

## Project Structure

```
├── .claude/
│   └── skills/                # Skill definitions (Agent Skills format, SKILL.md per folder)
│       ├── data-access.md     # Shared data access reference
│       ├── design-system.md   # Formatting and styling conventions
│       ├── report-template.html # HTML/CSS template for every HTML report
│       ├── kpi-taxonomy.md    # Operating KPIs by business model
│       ├── valuation-conventions.md # Share count, EV bridge, multiples, FCF, discounting
│       ├── metrics-definitions.md # Ratio definitions, pull windows, filing sections to read
│       ├── earnings-methods.md # Earnings dates, guidance pairing, expectations bar
│       ├── modeling-conventions.md # Reading a user's model conventions, statement linkage
│       ├── setup/             # /setup — interactive setup wizard
│       ├── earnings-review/   # /earnings-review — earnings analysis
│       ├── earnings-prep/     # /earnings-prep — pre-earnings preparation
│       ├── earnings-flash/    # /earnings-flash — rapid first-read flash
│       ├── tearsheet/         # /tearsheet — company one-pager
│       ├── industry/          # /industry — cross-company comp
│       ├── bull-bear/         # /bull-bear — scenario analysis
│       ├── guidance-tracker/  # /guidance-tracker — guidance vs actuals
│       ├── inflection/        # /inflection — acceleration/deceleration detection
│       ├── capital-allocation/# /capital-allocation — capital deployment
│       ├── dcf/               # /dcf — DCF valuation
│       ├── comps/             # /comps — trading comparables
│       ├── precedent-transactions/ # /precedent-transactions — M&A deal comps
│       ├── comp-sheet/        # /comp-sheet — industry comp Excel model
│       ├── supply-chain/      # /supply-chain — interactive supply chain dashboard
│       ├── unit-economics/    # /unit-economics — unit economics decomposition
│       ├── working-capital/   # /working-capital — cash conversion & earnings quality
│       ├── reverse-dcf/       # /reverse-dcf — reverse DCF
│       ├── sotp/              # /sotp — sum-of-the-parts
│       ├── football-field/    # /football-field — valuation summary
│       ├── lbo/               # /lbo — LBO analysis
│       ├── merger-model/      # /merger-model — merger model
│       ├── buyer-universe/    # /buyer-universe — potential acquirers
│       ├── profile/           # /profile — company profile strips
│       ├── activism/          # /activism — activist vulnerability
│       ├── credit/            # /credit — credit analysis
│       ├── forensic/          # /forensic — accounting red flags
│       ├── bom/               # /bom — bill of materials
│       ├── read-across/       # /read-across — earnings read-across
│       ├── call-diff/         # /call-diff — management language diff
│       ├── expert-synthesis/  # /expert-synthesis — expert call synthesis
│       ├── screen/            # /screen — idea screen
│       ├── knowledge-base/    # /knowledge-base — persistent memory library
│       ├── thesis-tracker/    # /thesis-tracker — thesis definition and quarterly scoring
│       ├── meta-skill/        # Internal: convert skills to MCP prompt functions
│       ├── ib-deck/           # /ib-deck — pitch deck builder
│       ├── research-note/     # /research-note — HTML research note
│       ├── build-model/       # /build-model — Excel model output
│       ├── initiate/          # /initiate — both outputs
│       ├── update/            # /update — refresh coverage
│       ├── port-replicate-model/ # /port-replicate-model — port a model to a new company
│       └── fix-debug-audit/   # /fix-debug-audit — audit, debug and fix a model
├── recipes/                   # Python scripts for direct API access
│   ├── daloopa_client.py      # Shared HTTP client with auth
│   ├── company_fundamentals.py
│   ├── document_search.py
│   ├── export_csv.py
│   ├── download_model.py
│   ├── industry_analysis.py
│   ├── taxonomy_comparison.py
│   ├── poll_for_updates.py
│   └── series_continuation.py
├── infra/                     # Infrastructure scripts (used by skills)
│   ├── market_data.py         # Market data fallback (yfinance/FRED)
│   ├── chart_generator.py     # Professional chart generation (6 types)
│   ├── projection_engine.py   # Forward financial projections
│   ├── excel_builder.py       # Multi-tab Excel model builder (single-company)
│   ├── comp_builder.py        # Multi-company comp sheet builder (8 tabs)
│   ├── docx_renderer.py       # Word document renderer (optional export)
│   ├── pdf_renderer.py        # Markdown → styled PDF
│   ├── deck_renderer.py       # HTML deck → PDF
│   ├── report_differ.py       # Context diff for updates
│   └── workbook_tools.py      # Read/edit an existing workbook (model maintenance skills)
├── templates/
│   └── research_note.docx     # Word template (Jinja2 tags)
├── scripts/
│   ├── create_template.py     # Generate the Word template
│   ├── sync_plugin.sh         # Maintainer tool: build the plugin from this repo
│   └── docs_crawler.py        # Re-crawl Daloopa docs
├── daloopa_docs/              # API documentation (local copy)
├── knowledge/                 # Knowledge base / memory library (gitignored)
├── reports/                   # Generated reports (gitignored)
│   ├── .charts/               # Generated charts
│   └── .tmp/                  # Context JSON files
├── .mcp.json                  # MCP server config (Claude Code)
├── .env.example               # API key template
├── requirements.txt           # Python dependencies
├── CLAUDE.md                  # Agent project instructions (link as AGENTS.md for Codex and others)
└── README.md
```

## Optional API Keys

| Key | Purpose | How to Get |
|-----|---------|------------|
| `FRED_API_KEY` | Risk-free rate for DCF/WACC | Free at [fred.stlouisfed.org](https://fred.stlouisfed.org/docs/api/api_key.html) |

Add to `.env` if desired. Without FRED, DCF calculations default to a 4.5% risk-free rate.

## Refreshing Documentation

To re-crawl the Daloopa docs (e.g., after API updates):

```bash
python3 scripts/docs_crawler.py
```
