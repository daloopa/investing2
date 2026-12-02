# Valuation Conventions

The single definition of every valuation input used by `/dcf`, `/reverse-dcf`, `/comps`, `/precedent-transactions`, `/sotp`, `/football-field`, `/bull-bear`, `/lbo`, `/merger-model`, `/buyer-universe`, `/activism`, `/tearsheet`, `/research-note` and `/ib-deck`. A skill cites this file and states only its deviations. If a skill's text and this file disagree, this file wins.

Operating, cash-flow and credit metrics (EBITDA, net debt, leverage, ROIC, pull windows, year-to-date cash flows) are defined in `metrics-definitions.md`. Tool usage and citations are in `data-access.md`.

## 1. Sector Gate

Check at step 1, before pulling valuation data. When a method is skipped, the report says which and why.

| Company type | Do not use | Use instead |
|---|---|---|
| Banks, insurers, brokers, specialty finance, any company whose debt is its raw material | FCF DCF, EV-based multiples, net debt, leverage and coverage tests, LBO | P/E, P/TBV, ROE vs. cost of equity, dividend discount or excess-return model (`equity value = book value + PV of (ROE − cost of equity) × book value`) |
| Company with a captive finance arm | Consolidated EV and leverage | Value the industrial business on an ex-finance basis (exclude finance-arm debt and receivables); value the finance arm on P/TBV |
| REITs | EV/EBITDA on GAAP figures, P/E | P/FFO, P/AFFO, implied cap rate, NAV; debt/EBITDAre |
| Pre-revenue | All earnings and cash-flow multiples, LBO | EV/Sales on dated forward revenue only if sourced; cash runway; scenario or probability-weighted value |
| Loss-making with revenue | P/E, EV/EBITDA, FCF yield (all NM) | EV/Sales, EV/gross profit; DCF only with an explicit path to margin and a statement that value rests on that path |

**Financials, when a skill values rather than stops.** Excess-return model: `equity value = book value + Σ PV of (ROE − cost of equity) × beginning book value`, with a 5-year explicit period, ROE fading linearly to cost of equity by year 10, and cost of equity from CAPM (Section 7). Screening metric set for banks and insurers: P/E, P/TBV, ROE or ROTCE, net interest margin or combined ratio, loan or premium growth, and a credit-quality or reserve measure.

## 2. Share Count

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

## 3. Enterprise Value Bridge

One definition, for the target and for peers alike:

```
EV = diluted market cap
   + total debt (short-term + long-term + finance leases)
   + preferred stock
   + non-controlling interests
   − cash and equivalents
   − short-term AND long-term marketable securities
```

- `diluted market cap = close × diluted shares` (Section 2).
- **Operating leases are excluded** from debt for target and peers. A skill that includes them must do so for every company in the comparison and switch the denominator to EBITDAR.
- **Stated adjustments**, shown as separate labelled lines when material and disclosed: add unfunded pension deficit (after tax); subtract equity-method investments and other non-operating assets at stated value.
- Balance sheet items come from the latest reported balance sheet; the price is the valuation-date close.
- **Equity value from EV is the same bridge in reverse**, item for item. A skill may not add an item going one way and omit it going the other, or apply a full bridge to the target and a short one to peers.
- Net debt as a standalone metric is defined in `metrics-definitions.md` and uses the same debt and cash items.

## 4. Multiples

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
- **Implying value.** `implied EV = peer multiple × target metric`, then the Section 3 bridge to equity and Section 2 shares. Yields invert: `implied equity value = target LTM FCF ÷ peer median FCF yield`.
- **One EBITDA definition per comparison.** State whether it is operating income + D&A (the default, SBC left in as an expense) or company-adjusted. The definition behind a peer or deal multiple must match the definition of the target metric it is applied to. Do not apply a multiple of adjusted EBITDA to calculated EBITDA.
- **Calendarization.** For peers with different fiscal year-ends, use the four calendar quarters ending at the common `calendar_period`, never each company's own fiscal year.
- **Currency.** Multiples are ratios and compare across currencies; absolute values do not (`metrics-definitions.md`).

**Sector multiples named in the sector gate.** `P/FFO = price ÷ LTM FFO per share` (use the company's reported FFO; AFFO only where reported, labelled). `EV/Gross profit = EV ÷ LTM gross profit`, used for loss-making companies where EV/EBITDA is not meaningful.

## 5. Prices

- `get_stock_prices` closes are **split- and dividend-adjusted**.
- **Total shareholder return** over a window is `adjusted close(end) ÷ adjusted close(start) − 1`. Do not add dividends: they are already in the adjusted series. Compare with a total-return benchmark.
- **Splits.** Before combining prices with per-share figures or share counts from filings, check the window for a split (a step change in reported share count or EPS with no matching change in net income). If there is one, restate everything to a single basis and say which. Adjusted price × as-reported pre-split shares is wrong by the split factor.
- **Price actually paid** (buyback timing, deal premiums, issuance) needs the as-traded price. Use the price disclosed in the filing; if using the adjusted series as a proxy, label it and restrict it to windows with no split, noting the dividend adjustment.
- **Unaffected price** for a premium is the close on the last trading day before the first credible deal report, with that date stated.
- **52-week high and low** are on a closing basis.
- **Value date.** Market data is as of the valuation date; balance sheet items are as of the latest quarter-end. A DCF built as of the quarter-end is rolled forward before it is compared with today's price: `EV(today) = EV(quarter-end) × (1 + WACC)^(days since quarter-end ÷ 365)`.

## 6. Unlevered Free Cash Flow

The cash flow discounted at WACC to reach an enterprise value:

```
UFCF = EBIT × (1 − t) + D&A − capex − ΔNWC
```

- EBIT is after stock-based compensation: SBC stays in as an expense and is not added back.
- From the cash flow statement, the equivalent is `OCF + interest expense × (1 − t) − interest income × (1 − t) − capex − SBC`.
- `t` is the tax rate from Section 7. `ΔNWC` uses operating NWC from `metrics-definitions.md`.
- **`OCF − capex` is levered free cash flow.** It is after interest paid and received. It is the right figure for FCF yield, payout capacity and leverage tests, and the wrong figure to discount at WACC into an EV: doing so counts the cost of debt twice for a levered company and counts cash twice for a net-cash one.
- A skill may show unburdened UFCF (SBC added back) as a reference line, never as the base case.

## 7. WACC

| Input | Rule |
|---|---|
| Risk-free rate | 10-year government yield in the reporting currency, with source and date. If unavailable: 4.5%, labelled "default assumption". |
| Equity risk premium | 5.5% (default assumption) |
| Beta | Sourced, with provider and window stated (typically 5-year monthly or 2-year weekly vs. the local index). If unavailable: 1.0, labelled. |
| Cost of equity | `Rf + beta × ERP` |
| Pre-tax cost of debt | `LTM interest expense ÷ average total debt over the same four quarters`. Annualize nothing from one quarter. If not computable: `Rf + 2.0%`, labelled. |
| Tax rate `t` | LTM income tax ÷ LTM pre-tax income, clamped to 15%-30%; outside that range or with a pre-tax loss, use the statutory rate and say so. |
| Weights | Market values: `E` = diluted market cap, `D` = total debt as in Section 3 |

```
WACC = E/(D+E) × cost of equity + D/(D+E) × pre-tax cost of debt × (1 − t)
```

Apply `(1 − t)` once. Flag for review, with the cause, if WACC is below `Rf + 1%` or above 15%, or if cost of debt exceeds cost of equity.

## 8. Discounting and Terminal Value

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

**Comparing a model value with today's price.** Roll the model's enterprise value forward from the balance-sheet date to the price date at WACC (Section 5) before comparing; a reverse DCF does the same.

## 9. Peer Set

`/comps` owns the peer set. It starts from `discover_companies(industry_id=...)` for the target's `industry_id`, selects on business model, size and growth, and may add out-of-industry peers when each is labelled as an addition with a one-line reason. The set and the reasons are recorded in the comps summary block (Section 12).

Every other skill that needs peers reuses that set if the comps output exists and is fresh. Otherwise it builds the set by the same method and states it. A skill that deviates from the recorded set says what it changed and why. Peers are never chosen from memory.

## 10. Deal Defaults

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

## 11. Acquirer Capacity to Pay

The leverage ceiling is on net leverage, so buyer cash is counted once, inside net debt:

```
max cash consideration = ceiling × (LTM EBITDA buyer + LTM EBITDA target)
                       − net debt buyer − net debt target − fees
```

subject to pro forma cash ≥ the combined company's minimum cash. Do not add "excess cash" on top: net debt already nets it. Count synergies in EBITDA only when stated as an assumption, with the amount. Consideration above this amount is funded with stock; show the resulting ownership split.

## 12. Valuation Summary Block

Every valuation skill writes a JSON sidecar next to its HTML report: `reports/{TICKER}_{skill}.json`. `/football-field`, `/research-note`, `/ib-deck` and the reuse rule read these files; they never parse another report's HTML.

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
  "deviations": ["any departure from valuation-conventions.md, in one line each"]
}
```

- Money values are in one stated unit and the reporting currency. Rates are fractions.
- `methods` carries one entry per bar a football field could draw: low, base and high per share, and the control or minority basis where relevant (`"basis"`). Precedent-transaction and LBO values are control values and are labelled so; they are not averaged with minority-basis methods.
- A sidecar is reusable when it is under 30 days old and its `latest_calendar_quarter` matches the current one. Because price, shares and bridge are recorded, a consumer can confirm that two methods are on the same basis before combining them, and must restate or exclude one that is not.

**Naming and scope.** The sidecar takes the same name as the HTML report with a `.json` extension, including any quarter suffix (`{TICKER}_guidance_tracker_{YYYYQn}.json`) or two-company prefix (`{ACQUIRER}_{TARGET}_merger_model.json`). Readers find a sidecar by its `skill` and `ticker` fields, not by guessing the filename. Non-valuation skills whose output another skill reuses (`/guidance-tracker`, `/working-capital`, `/forensic`, `/credit`, `/capital-allocation`, `/supply-chain`, `/bom`) write a sidecar on the same pattern with their own fields.

**Fields beyond low/base/high.** Skill-specific outputs go under `assumptions` (inputs) or `outputs` (results that are not a price range, such as projection arrays, implied growth rates, scenario probabilities, or a peer list). `/bull-bear` marks its prices `"basis": "12-month target"`; all other valuation skills are `"basis": "present value"`.
