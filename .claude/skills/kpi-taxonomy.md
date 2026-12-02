# KPI Taxonomy

Shared reference for choosing company-specific operating KPIs. Any skill that says "pull the company's operating KPIs" uses this file. It is a starting point for `discover_company_series` keyword searches, not a closed list: always search for what THIS company actually discloses, and prefer the metrics management leads with on its earnings call.

If `knowledge/{TICKER}/kpis.md` exists (see `data-access.md` Section 6), use its series map first and search only for what it does not list.

## KPIs by Business Model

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

## How to Use It

1. **Identify the model.** Many companies are hybrids. Use the row for each segment, not one row for the whole company.
2. **Search broadly, then narrow.** Run `discover_company_series` with the row's keywords plus the company's own terms. Record the exact series names and `series_id`s returned.
3. **Separate drivers from results.** Operating KPIs are business drivers (units, users, price, retention). Financial line items (revenue, margin, EPS) and capital return items (buybacks, dividends, share count) are not KPIs and belong in their own tables.
4. **Note disclosure gaps and changes.** If the company stopped reporting a KPI or changed its definition, say when. A dropped metric is often a signal.
5. **Use the revenue build.** Where a skill projects or decomposes revenue, start from the build in the third column and show the arithmetic.
