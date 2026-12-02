# IB Advisory Patterns

Valuation methodology templates and layouts for investment banking decks.

## DCF Layout

### Projection Table
```
| Metric           | Year 1  | Year 2  | Year 3  | Year 4  | Year 5  |
|------------------|---------|---------|---------|---------|---------|
| Revenue          | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  |
| Revenue Growth   | +X.X%   | +X.X%   | +X.X%   | +X.X%   | +X.X%   |
| EBITDA           | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  |
| EBITDA Margin    | X.X%    | X.X%    | X.X%    | X.X%    | X.X%    |
| D&A              | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  |
| EBIT             | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  |
| Tax @ X.X%       | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  |
| NOPAT            | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  | $X,XXX  |
| + D&A            | $XXX    | $XXX    | $XXX    | $XXX    | $XXX    |
| - CapEx          | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  |
| - ΔWC            | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  | ($XXX)  |
| **UFCF**         | **$X,XXX** | **$X,XXX** | **$X,XXX** | **$X,XXX** | **$X,XXX** |
```

### Valuation Bridge
```
| Component                | Value      |
|--------------------------|------------|
| PV of Projected FCFs     | $XX,XXX    |
| PV of Terminal Value      | $XX,XXX    |
| Enterprise Value          | $XX,XXX    |
| Less: Net Debt           | ($X,XXX)   |
| Equity Value              | $XX,XXX    |
| Shares Outstanding        | X,XXXmm    |
| **Implied Price/Share**   | **$XXX**   |
```

### Sensitivity Matrix
Display as color-coded heatmap:
- Green cells: above current price (upside)
- Red cells: below current price (downside)
- Bold the base case cell
- Show WACC as rows, terminal growth as columns

## Comps Table Format

Columns, in order: Company, Ticker, Mkt Cap, EV, Rev Growth, EBITDA Margin, P/E, EV/EBITDA, EV/Sales. Rows: one per peer, then **Median**, **25th-75th percentile**, then the **Target** in bold. All multiples are LTM and computed per `../../valuation-conventions.md` (share count, EV bridge, NM rules); show "NM" where a multiple is not meaningful and `n` beside each statistic. Add an NTM column only when consensus is sourced, labelled with its source and date.

Footnotes at bottom:
- Source: Daloopa (company filings); prices: Daloopa, close on {date}
- LTM figures are the four calendar quarters ending {period}
- Out-of-industry peers and any third-party multiple, each identified

## Precedent Transactions Format

```
| Date    | Acquirer    | Target      | TEV ($mm) | TEV/Revenue | TEV/EBITDA | Premium |
|---------|-------------|-------------|-----------|-------------|------------|---------|
| MM/YYYY | Company A   | Company B   | $X,XXX    | X.Xx        | XX.Xx      | XX%     |
| ...     |             |             |           |             |            |         |
| **Median** |          |             |           | X.Xx        | XX.Xx      | XX%     |
```

## SOTP (Sum-of-the-Parts) Format

```
| Segment       | Revenue | EBITDA | Applied Multiple | Implied Value | Methodology     |
|---------------|---------|--------|------------------|---------------|-----------------|
| Segment A     | $X,XXX  | $X,XXX | XX.Xx EV/EBITDA  | $XX,XXX       | Peer median     |
| Segment B     | $X,XXX  | $X,XXX | XX.Xx EV/EBITDA  | $XX,XXX       | Comp A, B avg   |
| Segment C     | $X,XXX  | n/a    | X.Xx EV/Revenue  | $XX,XXX       | High-growth SaaS|
| **Total EV**  |         |        |                  | **$XX,XXX**   |                 |
| Less: Net Debt|         |        |                  | ($X,XXX)      |                 |
| **Equity Value** |      |        |                  | **$XX,XXX**   |                 |
| Per Share     |         |        |                  | **$XXX**      |                 |
```

## Football Field Format

Horizontal bars, one per methodology, built with the football-field component in `financial-components.md`:
- Each bar spans from the low to the high value per share, with a tick at the base value
- Vertical gold line at the current price, labelled with the price and its date
- Labels: methodology name on the left, low and high values at the bar ends
- Order from top to bottom: DCF, trading comps (EV/EBITDA, then P/E), SOTP if multi-segment, precedent transactions (control), LBO (control), 52-week range
- Minority-basis methods in navy; control-basis methods in steel blue and labelled "(control)"; the 52-week range in gray
- Values come from the valuation sidecars or the methodology table on the same slide, all on one price date, share count and bridge
