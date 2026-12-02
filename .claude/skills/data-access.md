# Data Access Reference

How every skill gets data, cites it, and hands work to other skills. Companion references in this directory:

| File | Covers |
|---|---|
| `design-system.md` + `report-template.html` | Formatting, report structure, charts, final checks, the HTML/CSS template |
| `kpi-taxonomy.md` | Which operating KPIs to look for, by business model |
| `valuation-conventions.md` | Share count, enterprise value bridge, multiple definitions, free cash flow, discounting, total shareholder return, split handling |
| `metrics-definitions.md` | Ratio definitions, pull windows, year-to-date cash flows, which filing sections to read |
| `earnings-methods.md` | Earnings dates, reaction windows, guidance vs. actuals pairing, the expectations bar, transcript reading |

## Rules that always apply

1. **The local skill file is the skill.** The Daloopa MCP server's own instructions say to call `list_skills` / `get_skill` before fetching data. When you are executing a `SKILL.md` from this repo, do not call them: go straight to the data tools.
2. **Anchor every period on `latest_calendar_quarter`** from `discover_companies`, never on today's date (Section 1.5).
3. **Cite per Section 4**: reported figures link by `id`; computed figures are marked "(calc.)" with their inputs cited in the same report.
4. **Never trust a single price date.** Request a window or range and take the last close on or before the target (Section 1.7).
5. **Web facts follow the source rules** in Section 2.5 and name their publication and date.
6. **Never block on optional tools or data** (expert calls, consensus, knowledge base, infra scripts). Skip, say what was skipped, continue.

---

## Section 1: Daloopa MCP Tools

If you see the Daloopa MCP tools below in your tool list, MCP is available.

| Operation | MCP Tool |
|---|---|
| Find a company by ticker or name | `discover_companies(keywords=["TICKER"])` → `company_id`, `industry_id`, `latest_calendar_quarter`, `latest_fiscal_quarter` |
| Find industry peers | `discover_companies(industry_id=...)` with the target's `industry_id` (Section 8.5) |
| Find available series | `discover_company_series(company_id, keywords, calendar_periods)` |
| Pull financial data | `get_company_fundamentals(company_id, calendar_periods, series_ids)` |
| Peer metrics on a common basis | `discover_comparable_companies_metrics`, `get_comparable_companies_fundamentals` |
| Search filings and transcripts | `search_documents(keywords, company_ids, calendar_quarters)` (Section 8.3) |
| List a company's filings for given quarters | `discover_company_documents` |
| Read a full filing or one section | `get_document_content` |
| Stock prices (daily OHLCV) | `get_stock_prices(company_ids, dates?, start_date?, end_date?)` (Section 1.7) |
| Expert call transcripts (optional, firm-gated) | `get_expert_call_transcripts(company_id)` (Section 1.8) |

**Period parameters.** `discover_company_series` and `get_company_fundamentals` take `calendar_periods` (`"2025Q4"`, or `"2025FY"` for annual). `search_documents` takes `calendar_quarters` (quarters only). Always pass calendar periods: fiscal labels such as "FQ2'25" are misread.

**If MCP is not available**, check for API credentials (`recipes/daloopa_client.py` plus a `.env` the user has set up). If present, use the recipe scripts: `python recipes/company_fundamentals.py TICKER [PERIOD ...]` for lookup, series and data, and `python recipes/document_search.py "KEYWORDS" --companies TICKER ...` for filings. If neither is available, tell the user to run `/setup`.

## Section 1.2: Standard Company Setup

Every skill starts the same way. Where a skill says "run the standard company setup", do all of the following (in parallel where independent):

1. **Lookup.** `discover_companies(keywords=["TICKER"])`, one ticker per lookup when precision matters (batched bare tickers can return fuzzy matches; check the returned name). Capture `company_id`, `industry_id`, `latest_calendar_quarter` and `latest_fiscal_quarter`.
2. **Fiscal calendar.** The lookup does not return the fiscal year-end. Infer it from the `fiscal_period` and `calendar_period` pair on the first fundamentals datapoint you pull.
3. **Firm name.** Use the one the user gave, if any (Section 4.5).
4. **Price.** Latest close via `get_stock_prices` (Section 1.7). Any report that discusses valuation, returns, buybacks or market expectations needs a real price, not a remembered one.
5. **Knowledge base.** If `knowledge/{TICKER}/` exists, read `index.md` and the relevant files (Section 6).
6. **Prior reports.** Check `reports/` for outputs on this ticker that this skill can reuse or should link to (Section 7).

For operating KPIs, use `kpi-taxonomy.md` to decide what to search for. Before the first document search, read Section 8.3: `search_documents` ANDs its keywords and matches exact phrases, so how a search is written decides whether it returns anything.

## Section 1.5: Period Determination

Calculate every period array by working backward from `latest_calendar_quarter`. Example: if it is "2025Q4", the last 8 quarters are 2024Q1 through 2025Q4.

How many quarters to pull depends on what is displayed: year-over-year growth for N displayed quarters needs N+4 quarters, and N trailing-four-quarter figures need N+3. The full table of pull windows is in `metrics-definitions.md`.

### Fiscal Year Context

`get_company_fundamentals` returns both `calendar_period` and `fiscal_period` for each datapoint.

- **Single-company analysis**: present data with the company's `fiscal_period` labels (for example "FQ1'26" for Apple's October-December quarter), in titles as well as tables.
- **Multi-company comparison**: use `calendar_period` labels, so different fiscal year-ends line up.
- **Never mix the two in one table.**
- **Guidance and annual figures follow the fiscal calendar.** "Q4" in any guidance rule means fiscal Q4. See `earnings-methods.md`.

## Section 1.7: Stock Price Conventions

`get_stock_prices` returns daily OHLCV. Use `dates` or `start_date`/`end_date`, not both, and batch all `company_ids` into one call.

| Use case | How to request it |
|---|---|
| Latest close | `start_date` 7 calendar days ago, no `end_date`; take the last close returned |
| Close at a quarter-end or other target date | A 4-5 day window ending on the target (`dates`, or a short range); take the last close on or before it |
| Earnings reaction | See `earnings-methods.md` for the dates and the window |
| History | One `start_date`/`end_date` range; compute highs, lows and returns from it with a script, on a closing basis |

**Missing dates are dropped without warning.** Non-trading days return nothing, and occasional trading days are absent from the feed. That is why every request above is a window. State the date actually used when it differs from the target.

**Prices are split- and dividend-adjusted.** Consequences:
- A return computed from two adjusted closes is already a total return. Do not add dividends back.
- An adjusted historical close is not the price that traded on the day. For "price paid" comparisons (buybacks, deals, issuance) and for any multiple at a past date after a split, follow the split and adjustment rules in `valuation-conventions.md`.
- Wherever a report shows historical prices or historical multiples, footnote that prices are adjusted.

**Prices have no citation ID.** Cite them in the table's source line: "Daloopa stock prices, close on {date}".

**Market cap, enterprise value and multiples are not returned.** Compute them, labelled "(calc.)", using the share count, EV bridge and multiple definitions in `valuation-conventions.md`. That file is the single definition: do not restate the formulas in a skill.

**Judge behavior against the price on the day.** Buyback timing, issuance timing, post-earnings reactions and "what was priced in at the time" all require the price on the relevant dates. Pull it; do not describe price qualitatively.

## Section 1.8: Expert Call Transcripts (Optional)

`get_expert_call_transcripts(company_id)` returns expert call interviews (former employees, suppliers, customers, industry insiders) sourced from BlueHeron. It is available only when the user's firm has the feature enabled.

**Never block on it.** Call it once per company where the skill asks for it. If the tool is not in your tool list, the call errors, or it returns a message string instead of a list, skip expert calls and continue. Do not retry, do not substitute web search, and omit expert-call sections rather than leaving them empty. (`/expert-synthesis` is the one skill that stops without it.)

**Using results.** Each call has `summary`, `content` (the full Q&A transcript), `url`, `call_tone`, `interviewed_affiliation` and `call_date`.
- State `interviewed_affiliation` (role and tenure) so the reader can weigh credibility. When views conflict, favor the most recent `call_date` and note the disagreement.
- Expert views are opinion, not company guidance or fact. Label them as expert views, never use them as reported figures or calculation inputs, and say where they confirm or contradict management and the numbers.
- How many calls to read in full: Section 8.4.

**Citation (mandatory).** Any content from a transcript, whether quoted, paraphrased or summarized, cites that call's `url` inline: `[Expert call: {interviewed_affiliation}, {call_date}]({url})`. Never alter or fabricate a URL.

## Section 2: External Market Data

Daloopa supplies prices and fundamentals. A few inputs come from elsewhere: beta, the risk-free rate, consensus estimates, and data for companies Daloopa does not cover.

**Resolution order for anything Daloopa does not return:**

1. **Another MCP server** the user has configured that provides market data.
2. **Infra scripts** (project repo only): `infra/market_data.py` for beta, the risk-free rate and pre-computed multiples (Section 5).
3. **Web search**, under the source rules in Section 2.5.
4. **A stated default** (beta 1.0, risk-free rate 4.5%). A default is always labelled "default assumption" next to the number.

Never use a third-party pre-computed multiple where Daloopa prices and fundamentals can produce it. If a third-party multiple is unavoidable for an uncovered peer, label its source in the table and do not blend it into a median without saying so.

## Section 2.5: Source Quality for Web Searches (MANDATORY)

These rules apply to every web search in every skill. This is the only list: skills do not restate it.

**Use, in priority order:**
1. **Primary sources**: SEC filings, company investor-relations pages, official press releases, earnings call transcripts.
2. **Tier-1 financial press**: Reuters, Bloomberg, Wall Street Journal, Financial Times, Barron's, The Economist.
3. **Reputable trade press** with original reporting, when the above do not cover the topic.

**Never use or cite:** Yahoo Finance editorial content, Benzinga, Seeking Alpha, Motley Fool, Zacks, TipRanks, InvestorPlace, GuruFocus, StockTwits, Reddit or other forums, SEO content farms, or any aggregator without a traceable primary source.

**A claim found only on low-quality sites is unverified.** Corroborate it with a permitted source or leave it out and note the gap.

**Attribution.** Every web-sourced fact names its publication and date. How to handle relayed sources, unopened pages and empty results: Section 8.6.

## Section 3: Consensus Estimates (Optional)

Daloopa does not provide consensus. Where another source does (Section 2), it adds beat/miss versus the Street, forward multiples, revision trends and price-target context. Name the source wherever a consensus figure appears.

If consensus is not available, skip those sections and say "consensus not available". Never present a guidance-derived figure as consensus or as a "whisper": the naming rules for the expectations bar are in `earnings-methods.md`.

## Section 4: Citation Requirements (MANDATORY)

A figure the reader cannot trace is useless to an analyst. One rule per kind of number:

| Kind of number | How it is cited |
|---|---|
| **Reported value** from `get_company_fundamentals` | A link on the number, built from the datapoint's `id`. Use the citation URL the tool returns if it gives one; otherwise `https://daloopa.com/src/{id}`. Use one URL form throughout a report. |
| **Computed value** (growth, margin, multiple, sum, TTM) | Marked "(calc.)" on the row or in the sentence. Its inputs must appear, cited, in the same report. A Daloopa `Derived |` series is cited by its `id` and also marked "(calc.)". |
| **Price** | The table's source line: "Daloopa stock prices, close on {date}". |
| **Filing or transcript passage** | The citation the document tool returns, used verbatim. |
| **Expert call content** | `[Expert call: {interviewed_affiliation}, {call_date}]({url})` (Section 1.8). |
| **Web fact** | Publication and date in the text (Section 2.5). |
| **Estimate or assumption** | Labelled as such, with its basis. |

In HTML, a cited figure looks like this, in design-system number format:

```html
<a href="https://daloopa.com/src/113433925">$95.4bn</a>
```

Mechanics:
1. **Capture the `id` when you pull the data**, and carry it through every table, sentence and saved JSON. Build tables with a script so no link is retyped (Section 8.1).
2. **Never fabricate an ID or use a generic link.** If a value has no `id`, it is either computed (mark it) or it does not belong in the report.
3. Knowledge-base orientation tables are the one exception to per-figure links: they identify data by `series_id` per row (Section 6).

## Section 4.5: Firm Attribution

- **If the user gives a firm name** (for example "use firm name Acme Capital"), show "Prepared by {FIRM_NAME}" in the report's meta line and footer, on a model's summary tab, and on a deck's cover and slide footers.
- **If no firm name is given, omit "Prepared by" entirely.** The output still carries "Data sourced from Daloopa".
- **Never invent a firm name**, and never present Daloopa or any bank as the preparing firm.

---

## Section 5: Infrastructure Tools (Project Repo Only)

These scripts exist in the project repo. In a plugin context they are absent: skip the step, since every skill's core analysis works without them. Each script documents its arguments with `--help`.

| Need | Command | Notes |
|---|---|---|
| Beta, quote | `python infra/market_data.py quote TICKER` | Third-party (yfinance) figures; state the source |
| Risk-free rate | `python infra/market_data.py risk-free-rate` | Returns `"is_default": true` when it falls back to 4.5%: label it a default assumption |
| Third-party multiples for uncovered peers | `python infra/market_data.py peers T1 T2 ...` | Label the source in the table |
| Projections | `python infra/projection_engine.py --context in.json --output out.json` | `projection_quarters` defaults to 8; use 20 for a 5-year DCF. Errors on an impossible projection |
| PNG charts (Word, deck) | `python infra/chart_generator.py {type} --data '{json}' --output path.png` | HTML reports use inline SVG instead |
| Excel model, comp sheet | `python infra/excel_builder.py` / `python infra/comp_builder.py`, each with `--context c.json --output out.xlsx` | |
| Word note (on request) | `python infra/docx_renderer.py --template templates/research_note.docx --context c.json --output out.docx` | |
| Context diff | `python infra/report_differ.py --old a.json --new b.json --output diff.json` | |

HTML reports need no script to render: the HTML file written from `report-template.html` is the deliverable, saved to `reports/{TICKER}_{skill}.html`. Earnings-related skills add the quarter (`reports/{TICKER}_{skill}_{YYYYQn}.html`, see `earnings-methods.md` Section 10).

---

## Section 6: Knowledge Base (Optional Memory Layer)

`/knowledge-base` writes a persistent markdown library to `knowledge/`: one folder per company (`knowledge/{TICKER}/`), industry (`knowledge/industry-{slug}/`) or theme (`knowledge/theme-{slug}/`). `/thesis-tracker` stores a scored investment thesis at `knowledge/{TICKER}/thesis.md`.

**If `knowledge/{TICKER}/` does not exist, proceed normally.** Never block on it and never tell the user to build one first.

If it exists:
1. Read `index.md` first. It summarizes the topic and lists every file with its `last_verified` date. Then read only the files relevant to the skill's question.
2. Use `kpis.md` as a series map: it records series names and `series_id`s, so you can go straight to `get_company_fundamentals`. Still run `discover_company_series` for anything not listed.
3. Use the durable files (`business.md`, `management.md`, `industry.md`, `supply-chain.md`, `debates.md`) for context, peer sets and framing.
4. If `thesis.md` exists with `status: active`, relate the skill's findings to its pillars. A thesis with `status: draft` was drafted by an agent and not yet confirmed by the user: do not treat it as the user's thesis.

**Knowledge is context, not data.**
- **Pull figures fresh from Daloopa.** Never copy a number from a knowledge file into a report. `financials.md` and `valuation.md` are orientation tables without citation links (rows are identified by `series_id`): they tell you what to expect, never what to print.
- **Check the dates.** If a file's `data_through` is older than `latest_calendar_quarter`, its quarter-specific content is stale.
- **Current data wins.** Where a fresh pull contradicts the knowledge base, use the fresh data and tell the user a refresh is due (`/knowledge-base {TICKER} refresh`).
- **Read-only.** Only `/knowledge-base` and `/thesis-tracker` write to `knowledge/`.

---

## Section 7: Skill Map — Reuse and Next Steps

Skills are building blocks. Three rules keep them consistent with each other.

**Reuse.** Before recomputing something another skill owns, check `reports/` for that skill's output on the same ticker. Reuse it only if it is less than 30 days old and covers the same `latest_calendar_quarter`. Read the figures from the JSON sidecar the skill wrote next to its HTML (`reports/{TICKER}_{skill}.json`) when one exists, and otherwise from the report itself. Say in the new report which figures came from which existing output, and link to it. If nothing reusable exists, compute a compact version inline and point the reader to the owning skill. This is the only statement of the reuse rule: skills refer to it rather than restating the conditions.

**Ownership.** The owner does the full version of an analysis. Every other skill does at most a short summary and links to the owner.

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

**Next steps.** Every report ends with a short "Next steps" section naming the 2-3 skills that follow most naturally from what this analysis found, each with one line on why. Choose from the findings, not by rote.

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
| Existing coverage that a new quarter has made stale | `/update` |
| Presentation material | `/tearsheet`, `/profile`, `/ib-deck` |

---

## Section 8: Working with the Tools

How the tools behave in practice. Definitions that depend on these behaviors live in the companion files: pull windows, year-to-date cash flows and filing sections in `metrics-definitions.md`; earnings dates, guidance pairing and transcript reading in `earnings-methods.md`.

### 8.1 Large results

`get_company_fundamentals` (roughly 20+ series × 12 periods), `search_documents`, price ranges and `get_expert_call_transcripts` routinely exceed the output limit and are saved to a file instead of returned inline.
- **Process saved results with a script** (Python or `jq`). Build tables, sums, growth rates and chart geometry from the saved data, carrying each value's `id` through. A report has hundreds of cited cells: do not retype them.
- **Batch sensibly.** Split fundamentals pulls by statement or topic.
- **Assert the arithmetic in the script** (segments sum to total, TTM equals the sum of quarters), so the Final Checks are verified rather than eyeballed.

### 8.2 Fundamentals

- **Units.** Percent series may come back as fractions (0.479 for 47.9%). Check before formatting.
- **`Derived |` series** (for example `Derived | EBITDA`) are computed by Daloopa. Use them where they exist; cite and mark them per Section 4.
- **Discover KPIs without a period filter first.** Filtering `discover_company_series` by period hides series with sparse coverage (an installed base disclosed once a year, for example). Discover unfiltered, then check coverage in the window. A KPI with too few points for a trend is reported as such, not charted.
- **Guidance is filed under the quarter in which it was given**, not the quarter it applies to. Pairing rules: `earnings-methods.md`.
- **Cash flow items may be reported year-to-date.** Detection and differencing: `metrics-definitions.md`.
- **Reported share counts and per-share figures may not be on the same split basis as adjusted prices.** See `valuation-conventions.md` before multiplying one by the other across a split.

### 8.3 Document search and reading

**Read first, search second.** List filings with `discover_company_documents` and pull text with `get_document_content`. The most recent earnings call transcript, read in full, is usually the best single qualitative source; which filing section answers which question is tabulated in `metrics-definitions.md`. In a skill run, choose the section yourself without asking the user. If a filing's section boundaries look wrong (one section holding most of the document), fall back to searches. Filing dates from `discover_company_documents` are also the source for earnings dates.

**How `search_documents` matches.** Every keyword in one call must appear in the passage (AND logic), and matching is exact-phrase and case-insensitive, so word stems do not match.

**Search rules:**
- **Alternatives go in separate calls.** A list such as "supplier", "vendor", "procurement" in a skill means three topics to try, never one call with three keywords.
- **One quarter per call.** A common term across several quarters returns hundreds of thousands of characters.
- **Phrases, not single words.** "gross margin to be", "December quarter", "single or limited sources" work. "record", "expect", "growth", "chief executive" flood. Prefer the wording filings use: "performance obligations" (revenue recognition), "outsourcing partners" (supply chain), "indirect distribution channels", "Item 5.02" (executive changes).
- **Budget: read first, then at most 8 phrase-level searches per report (default).** Skills that read whole filing sections or transcripts (`metrics-definitions.md`, `earnings-methods.md`) should need fewer. If a topic returns nothing after one rephrasing, record the gap and move on.
- **Duplicates.** A call often has two or three transcript versions, and a filing may be indexed twice. Prefer the transcript whose `document_type` is not `Transcript.Internal` (the internal version can carry wrong speaker labels), and dedupe passages before quoting.

### 8.4 Expert call depth

The full result is large. Triage on `summary` across all calls, then read the full `content` of the two or three calls that bear most directly on the question. State how many calls were returned and how many were read in full, and never present a summary of summaries as if the transcripts had been read. `/expert-synthesis` reads more, by its own stated plan.

### 8.5 Peers

- **Start from `discover_companies(industry_id=...)`**, not from memory. The industry list can be broad or off-target for a company that spans categories: you may add peers from outside it when the business overlap is clear, labelling each as an out-of-industry addition with the reason.
- **One peer set per company.** `/comps` owns it (Section 7). Other skills reuse that set or state how and why theirs differs.
- **Common-basis metrics.** `discover_comparable_companies_metrics` and `get_comparable_companies_fundamentals` return the metrics the whole set shares. These often exclude debt and D&A, so pull the missing series per peer with `discover_company_series`, or use the fallbacks in `valuation-conventions.md`.
- **Other currencies.** For peers that report in another currency, compare ratios, growth rates and margins only, unless you convert and state the rate and date.

### 8.6 Web research in practice

- **Start with primary sources you can reach**: the company's investor-relations newsroom, and Daloopa's own 8-Ks and press releases. Generic news queries ("{company} news", "analyst price target") mostly return the aggregators Section 2.5 bans, so do not run them.
- **Trade press relaying a named primary source** (a teardown firm's estimate, a research firm's share data) is usable when the primary is named. Cite it as "{primary source}, as reported by {outlet}, {date}" and treat it as medium confidence. This does not extend to the sites Section 2.5 bans by name.
- **If you cannot open the page** (no fetch tool, a blocked domain, a paywall) and are working from a search-result summary, say so next to the fact: "from search summary; page not opened".
- **If nothing citable is found**, say the section could not be sourced and keep it short. Analyst-rating changes, price targets and "sentiment" are optional everywhere: omit them rather than cite a banned source.
- **Dates of future events** (the next earnings date, a product launch) are given only when the company has announced them. Otherwise write "not yet announced".
