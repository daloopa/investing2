#!/usr/bin/env python3
"""
Projection Engine — CLI tool that takes historical financial data and produces
forward projections using guidance-aware, seasonally-adjusted methodology.

Usage:
    python infra/projection_engine.py --context input.json --output projections.json
    python infra/projection_engine.py --context input.json  # prints to stdout
    python infra/projection_engine.py --self-test           # run built-in sanity tests

Input JSON schema (all money values in one consistent unit, e.g. $ millions;
all arrays are quarterly, oldest first, aligned to historical.periods; use null
for a missing value):

    {
      "ticker": "AAPL",
      "projection_quarters": 8,        # optional, default 8. Use 20 for a 5-year DCF.
      "long_term_growth": 0.03,        # optional, default 0.03 (annual revenue growth
                                       #   that near-term growth decays toward)
      "decay_factor": 0.85,            # optional, default 0.85 (per-quarter decay)
      "opex_floor": 0.75,              # optional, default 0.75. Projected opex/revenue
                                       #   never falls below this share of the trailing
                                       #   four-quarter opex/revenue ratio.
      "historical": {
        "periods": ["2024Q1", ...],    # REQUIRED. Calendar quarters "YYYYQ#".
        "revenue": [...],              # REQUIRED for anything to project; >= 4 quarters,
                                       #   8+ recommended (needed for YoY trends).
        "cost_of_revenue": [...],      # gross margin, operating margin
        "operating_expenses": [...],   # operating margin (R&D + SG&A; excludes COGS)
        "net_income": [...],           # trailing effective tax rate
        "capex": [...],                # positive numbers
        "depreciation": [...],         # D&A
        "pp_and_e": [...],             # optional; enables a PP&E roll-forward for D&A
        "shares_outstanding": [...]    # diluted shares
      },
      "guidance": {                    # optional; every key optional
        "revenue_growth": 0.085,       # YoY growth for the next year, as a fraction
        "gross_margin_low": 0.45,
        "gross_margin_high": 0.46,
        "tax_rate": 0.17,
        "capex_range": [11000, 13000]  # next-four-quarter total, same unit as capex
      }
    }

Output: {"ticker", "generated_at", "projection_quarters", "assumptions": {...,
"methods": {metric: description}}, "projections": {"periods", "revenue",
"gross_margin", "gross_profit", "operating_margin", "operating_income", "capex",
"depreciation", "tax_rate", "shares_outstanding", "net_income", "net_margin",
"eps", "fcf"}}. A metric is omitted when its inputs are missing.

Method notes:
- Revenue: guidance (or trailing YoY) growth decaying toward long_term_growth,
  distributed across quarters by the trailing four-quarter seasonal pattern.
- Operating margin: projected gross margin less projected opex/revenue. Opex is
  projected year-over-year against the same quarter a year earlier, so a seasonal
  step in revenue is never read as growth. Opex/revenue is floored (opex_floor),
  which keeps operating margin below gross margin.
- D&A: PP&E roll-forward with projected capex when pp_and_e is supplied (bounded to
  75%-125% of the trailing D&A/revenue ratio), otherwise the trailing-four-quarter
  D&A/revenue ratio applied to trailing projected revenue.
- Sanity checks run on every projection and raise an error if violated
  (see validate_projections).
"""

import argparse
import json
import statistics
import sys
from datetime import date


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_period(period_str):
    """Parse '2024Q3' into (year, quarter)."""
    year = int(period_str[:4])
    quarter = int(period_str[-1])
    return year, quarter


def next_period(year, quarter):
    """Return the next (year, quarter) after the given one."""
    if quarter == 4:
        return year + 1, 1
    return year, quarter + 1


def format_period(year, quarter):
    """Format (year, quarter) back to '2024Q3'."""
    return f"{year}Q{quarter}"


def advance_periods(last_period_str, n):
    """Generate n period labels after last_period_str."""
    y, q = parse_period(last_period_str)
    periods = []
    for _ in range(n):
        y, q = next_period(y, q)
        periods.append(format_period(y, q))
    return periods


def safe_div(a, b):
    """Division returning None when b is zero or either operand is None."""
    if a is None or b is None or b == 0:
        return None
    return a / b


def trailing_avg(series, n):
    """Average of the last n non-None values in a list."""
    vals = [v for v in series[-n:] if v is not None]
    if not vals:
        return None
    return sum(vals) / len(vals)


def trailing_vals(series, n):
    """Last n values from series, filtering None."""
    return [v for v in series[-n:] if v is not None]


def is_monotonic(values):
    """Check if a sequence is monotonically increasing or decreasing.
    Returns +1 for increasing, -1 for decreasing, 0 for neither.
    Requires at least 3 values.
    """
    if len(values) < 3:
        return 0
    diffs = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    if all(d > 0 for d in diffs):
        return 1
    if all(d < 0 for d in diffs):
        return -1
    return 0


def compute_seasonal_pattern(revenue, n_quarters=4):
    """Compute each quarter's share of trailing annual revenue.

    Returns a list of n_quarters fractions that sum to ~1.0, representing the
    seasonal weighting of each quarter (most recent n_quarters).
    """
    tail = trailing_vals(revenue, n_quarters)
    if len(tail) < n_quarters:
        return [1.0 / n_quarters] * n_quarters
    total = sum(tail)
    if total == 0:
        return [1.0 / n_quarters] * n_quarters
    return [v / total for v in tail]


def qoq_growth_rates(series):
    """Compute list of quarter-over-quarter growth rates, skipping None."""
    rates = []
    for i in range(1, len(series)):
        if series[i] is not None and series[i - 1] is not None and series[i - 1] != 0:
            rates.append(series[i] / series[i - 1] - 1.0)
    return rates


def yoy_growth_rates(series):
    """Compute list of year-over-year growth rates (i vs i-4), skipping None."""
    rates = []
    for i in range(4, len(series)):
        if series[i] is not None and series[i - 4] is not None and series[i - 4] != 0:
            rates.append(series[i] / series[i - 4] - 1.0)
    return rates


# ---------------------------------------------------------------------------
# Projection functions
# ---------------------------------------------------------------------------

def project_revenue(historical, guidance, n_quarters, long_term_growth, decay):
    """Project revenue using guidance growth, geometric decay, and seasonality.

    Methodology:
    - If guidance revenue_growth provided, use it for Q+1.
    - Growth decays geometrically toward long_term_growth.
    - Seasonal pattern from trailing 4Q is applied.
    """
    revenue = historical.get("revenue")
    if not revenue or len(revenue) < 4:
        return None, "insufficient data"

    # Compute seasonal pattern from trailing 4 quarters
    seasonal = compute_seasonal_pattern(revenue, 4)

    # Determine starting growth rate
    yoy_rates = yoy_growth_rates(revenue)
    guidance_growth = guidance.get("revenue_growth") if guidance else None

    if guidance_growth is not None:
        initial_growth = guidance_growth
        method = f"guidance growth ({guidance_growth:.1%}) + geometric decay to {long_term_growth:.0%} LT growth, seasonal adjustment"
    elif yoy_rates:
        initial_growth = yoy_rates[-1]
        method = f"trailing YoY growth ({initial_growth:.1%}) + geometric decay to {long_term_growth:.0%} LT growth, seasonal adjustment"
    else:
        initial_growth = long_term_growth
        method = f"long-term growth ({long_term_growth:.0%}), seasonal adjustment"

    # Compute trailing annual revenue for seasonal base
    trailing_annual = sum(trailing_vals(revenue, 4))

    projected = []
    for t in range(n_quarters):
        # Blended growth rate: decays from initial toward long-term
        growth_rate = initial_growth * (decay ** (t + 1)) + long_term_growth * (1 - decay ** (t + 1))

        # Which seasonal slot does this quarter correspond to?
        # The seasonal pattern is aligned to the last 4 quarters.
        # Quarter index within the 4Q cycle
        season_idx = t % 4

        # For the first 4 projected quarters, apply growth to trailing annual
        # and distribute by seasonal pattern.
        # For subsequent years, apply growth to the prior projected annual.
        year_idx = t // 4
        if year_idx == 0:
            base_annual = trailing_annual
        else:
            # Sum the 4 quarters from the prior projected year
            prior_start = (year_idx - 1) * 4
            prior_end = year_idx * 4
            base_annual = sum(projected[prior_start:prior_end])

        # Cumulative growth from the base year
        if year_idx == 0:
            # For year 0, we apply 1 year of growth to trailing annual
            cumulative_factor = 1 + growth_rate
        else:
            # Already folded prior years into base_annual via the loop,
            # so just apply this year's growth
            cumulative_factor = 1 + growth_rate

        annual_projection = base_annual * cumulative_factor
        quarterly_revenue = annual_projection * seasonal[season_idx]
        projected.append(round(quarterly_revenue))

    return projected, method


def project_gross_margin(historical, guidance, n_quarters):
    """Project gross margin using guidance midpoint and mean reversion.

    If a clear 3Q+ monotonic trend exists, extrapolate with 50% dampening.
    """
    revenue = historical.get("revenue")
    cost_of_revenue = historical.get("cost_of_revenue")

    if not revenue or not cost_of_revenue:
        return None, "insufficient data"

    # Compute historical gross margins
    margins = []
    for r, c in zip(revenue, cost_of_revenue):
        if r is not None and c is not None and r != 0:
            margins.append(1 - c / r)
        else:
            margins.append(None)

    valid_margins = [m for m in margins if m is not None]
    if len(valid_margins) < 2:
        return None, "insufficient data"

    trailing_4q = trailing_vals(margins, 4)
    trailing_mean = statistics.mean(trailing_4q) if trailing_4q else valid_margins[-1]

    # Determine starting value
    guidance_gm_low = guidance.get("gross_margin_low") if guidance else None
    guidance_gm_high = guidance.get("gross_margin_high") if guidance else None

    if guidance_gm_low is not None and guidance_gm_high is not None:
        start_margin = (guidance_gm_low + guidance_gm_high) / 2
        method = f"guidance midpoint ({start_margin:.1%}) mean-reverting to trailing avg ({trailing_mean:.1%})"
    elif guidance_gm_low is not None:
        start_margin = guidance_gm_low
        method = f"guidance ({start_margin:.1%}) mean-reverting to trailing avg ({trailing_mean:.1%})"
    elif guidance_gm_high is not None:
        start_margin = guidance_gm_high
        method = f"guidance ({start_margin:.1%}) mean-reverting to trailing avg ({trailing_mean:.1%})"
    else:
        start_margin = valid_margins[-1]
        method = f"trailing margin ({start_margin:.1%}) mean-reverting to trailing avg ({trailing_mean:.1%})"

    # Check for monotonic trend in last 3+ quarters
    trend_window = trailing_vals(margins, min(6, len(valid_margins)))
    trend_dir = is_monotonic(trend_window[-3:]) if len(trend_window) >= 3 else 0

    if trend_dir != 0:
        # Compute average quarterly change over the trend window
        trend_vals = trend_window[-3:]
        avg_delta = (trend_vals[-1] - trend_vals[0]) / (len(trend_vals) - 1)
        method += f", trend-adjusted ({avg_delta:+.3%}/Q with 50% dampening)"
    else:
        avg_delta = 0

    projected = []
    current = start_margin
    dampening = 0.5

    for t in range(n_quarters):
        if t == 0:
            projected.append(current)
        else:
            # Mean reversion toward trailing average
            reversion_pull = (trailing_mean - current) * 0.15

            # Trend component with dampening
            trend_component = avg_delta * (dampening ** t)

            current = current + reversion_pull + trend_component
            projected.append(current)

    # Round to 4 decimal places
    projected = [round(m, 4) for m in projected]
    return projected, method


def _quarterly_ratio(numerators, denominators):
    """Element-wise ratio of two aligned quarterly series (None where undefined)."""
    out = []
    for n, d in zip(numerators, denominators):
        out.append(n / d if n is not None and d not in (None, 0) else None)
    return out


def project_operating_margin(historical, projected_revenue, n_quarters,
                             projected_gross_margin=None, opex_floor=0.75,
                             decay=0.85):
    """Project operating margin as gross margin less the opex/revenue ratio.

    Seasonality is handled by working year-over-year: each projected quarter's
    opex is the same quarter a year earlier grown at a YoY rate. That rate starts
    at trailing-four-quarter opex growth and decays toward projected revenue
    growth (so the long-run opex/revenue ratio stabilizes). A sequential step in
    revenue (e.g. a holiday quarter) is never treated as growth.

    Bounds: projected opex/revenue is floored at `opex_floor` x the trailing
    four-quarter opex/revenue ratio, so operating margin stays below gross
    margin by at least that floor.
    """
    revenue = historical.get("revenue")
    opex = historical.get("operating_expenses")
    cost_of_revenue = historical.get("cost_of_revenue")

    if not revenue or not opex or not projected_revenue:
        return None, "insufficient data"

    n_hist = min(len(revenue), len(opex))
    revenue = revenue[:n_hist] if len(revenue) != n_hist else revenue
    pairs = [(r, o) for r, o in zip(revenue[-4:], opex[-4:])
             if r is not None and o is not None]
    if len(pairs) < 4 or len(revenue) < 4:
        return None, "insufficient data (needs 4 quarters of revenue and operating expenses)"

    trailing_rev = sum(r for r, _ in pairs)
    trailing_opex = sum(o for _, o in pairs)
    if trailing_rev == 0:
        return None, "insufficient data"
    trailing_opex_ratio = trailing_opex / trailing_rev
    floor_ratio = opex_floor * trailing_opex_ratio

    # Starting YoY opex growth: trailing four quarters vs the four before them
    opex_growth = None
    if len(opex) >= 8 and all(v is not None for v in opex[-8:]):
        prior = sum(opex[-8:-4])
        if prior:
            opex_growth = trailing_opex / prior - 1.0

    # Gross margin path (projected if available, else trailing; None if no COGS)
    has_cogs = bool(cost_of_revenue)
    if projected_gross_margin is not None:
        gm_path = list(projected_gross_margin)
    elif has_cogs:
        cogs_pairs = [(r, c) for r, c in zip(revenue[-4:], cost_of_revenue[-4:])
                      if r is not None and c is not None]
        tr = sum(r for r, _ in cogs_pairs)
        gm = 1 - sum(c for _, c in cogs_pairs) / tr if tr else None
        gm_path = [gm] * n_quarters if gm is not None else None
    else:
        gm_path = None

    # Work on series that extend history with projections so "same quarter a
    # year earlier" always resolves.
    rev_ext = list(revenue)
    opex_ext = list(opex[:n_hist])
    projected = []
    floored = False
    for t in range(n_quarters):
        idx = len(rev_ext)           # position of the quarter being projected
        rev_t = projected_revenue[t]
        base_rev = rev_ext[idx - 4]
        base_opex = opex_ext[idx - 4]
        rev_yoy = (rev_t / base_rev - 1.0) if base_rev else 0.0

        if base_opex is None or base_rev in (None, 0):
            opex_t = rev_t * trailing_opex_ratio
        else:
            if opex_growth is None:
                g = rev_yoy                      # hold opex/revenue at last year's level
            else:
                w = decay ** (t + 1)
                g = opex_growth * w + rev_yoy * (1 - w)
            opex_t = base_opex * (1 + g)

        ratio_t = opex_t / rev_t if rev_t else trailing_opex_ratio
        if ratio_t < floor_ratio:
            ratio_t = floor_ratio
            opex_t = ratio_t * rev_t
            floored = True

        if gm_path is not None and gm_path[t] is not None:
            margin = gm_path[t] - ratio_t
        else:
            margin = 1 - ratio_t                 # no COGS: opex-only margin
        projected.append(round(margin, 4))
        rev_ext.append(rev_t)
        opex_ext.append(opex_t)

    base = "gross margin less opex/revenue" if gm_path is not None else "1 - opex/revenue (no COGS)"
    if opex_growth is None:
        growth_txt = "opex/revenue held at the same quarter a year earlier"
    else:
        growth_txt = (f"opex grown YoY from the same quarter a year earlier, starting at trailing "
                      f"opex growth ({opex_growth:+.1%}) and decaying toward revenue growth")
    method = (f"{base}; {growth_txt}; opex/revenue floored at {floor_ratio:.1%} "
              f"({opex_floor:.0%} of trailing {trailing_opex_ratio:.1%})")
    if floored:
        method += " — floor was binding in at least one quarter"
    return projected, method


def project_capex(historical, guidance, projected_revenue, n_quarters, periods):
    """Project CapEx using guidance range or trailing % of revenue."""
    capex = historical.get("capex")

    guidance_range = guidance.get("capex_range") if guidance else None

    if guidance_range and len(guidance_range) == 2:
        # Spread guidance evenly across next 4Q, then revert to % of revenue
        annual_capex = (guidance_range[0] + guidance_range[1]) / 2

        # Check for seasonal pattern in historical capex
        if capex and len(capex) >= 4:
            seasonal = compute_seasonal_pattern(capex, 4)
        else:
            seasonal = [0.25] * 4

        projected = []
        for t in range(n_quarters):
            if t < 4:
                # Apply guidance with seasonal distribution
                q_capex = annual_capex * seasonal[t % 4]
                projected.append(round(q_capex))
            else:
                # Revert to % of revenue
                if projected_revenue and capex and len(capex) >= 4:
                    rev = historical.get("revenue", [])
                    if rev and len(rev) >= 4:
                        trailing_rev = sum(trailing_vals(rev, 4))
                        trailing_capex = sum(trailing_vals(capex, 4))
                        if trailing_rev != 0:
                            ratio = trailing_capex / trailing_rev
                            projected.append(round(projected_revenue[t] * ratio))
                        else:
                            projected.append(round(annual_capex / 4))
                    else:
                        projected.append(round(annual_capex / 4))
                else:
                    projected.append(round(annual_capex / 4))

        method = f"guidance range ({guidance_range[0]:,.0f}-{guidance_range[1]:,.0f}) for 4Q, then trailing % of revenue"
        return projected, method

    # No guidance: use trailing capex-as-%-of-revenue
    if not capex or not projected_revenue:
        return None, "insufficient data"

    revenue = historical.get("revenue", [])
    if not revenue or len(revenue) < 4 or len(capex) < 4:
        return None, "insufficient data"

    trailing_rev = sum(trailing_vals(revenue, 4))
    trailing_capex_total = sum(trailing_vals(capex, 4))
    if trailing_rev == 0:
        return None, "insufficient data"

    ratio = trailing_capex_total / trailing_rev

    projected = []
    for t in range(n_quarters):
        q_capex = projected_revenue[t] * ratio
        projected.append(round(q_capex))

    method = f"trailing CapEx/Revenue ratio ({ratio:.1%}) applied to projected revenue"
    return projected, method


def project_depreciation(historical, projected_revenue, n_quarters, projected_capex=None):
    """Project D&A so that it scales with the asset base or with revenue.

    - With pp_and_e history: D&A = trailing D&A/PP&E ratio x PP&E, where PP&E is
      rolled forward each quarter (PP&E + projected capex - D&A). Without a capex
      projection PP&E grows in line with trailing-four-quarter revenue.
    - Otherwise: trailing-four-quarter D&A/revenue ratio applied to a quarter of
      trailing-four-quarter projected revenue (smooth, not seasonal).
    """
    depreciation = historical.get("depreciation")
    if not depreciation:
        return None, "insufficient data"

    revenue = historical.get("revenue")
    ppe = historical.get("pp_and_e")

    ppe_ratios = []
    if ppe:
        for d_val, p_val in zip(depreciation, ppe):
            if d_val is not None and p_val is not None and p_val != 0:
                ppe_ratios.append(d_val / p_val)

    def _ttm_revenue_path():
        """Trailing-four-quarter revenue at each projected quarter."""
        ext = [v for v in (revenue or []) if v is not None] + list(projected_revenue or [])
        n_hist = len(ext) - len(projected_revenue or [])
        return [sum(ext[max(0, n_hist + t - 3): n_hist + t + 1]) for t in range(n_quarters)]

    if ppe_ratios:
        ratio = statistics.mean(ppe_ratios[-4:])
        current_ppe = [v for v in ppe if v is not None][-1]
        ttm_path = _ttm_revenue_path() if (revenue and projected_revenue) else None
        # Bound D&A/revenue to 75%-125% of its trailing-four-quarter level so a
        # capex ratio below (or above) the depreciation rate cannot shrink (or
        # balloon) D&A relative to a growing revenue base.
        band = None
        if ttm_path and revenue:
            pairs = [(d, r) for d, r in zip(depreciation[-4:], revenue[-4:])
                     if d is not None and r is not None]
            tr = sum(r for _, r in pairs)
            if len(pairs) == 4 and tr:
                rev_ratio = sum(d for d, _ in pairs) / tr
                band = (0.75 * rev_ratio, 1.25 * rev_ratio)
        bounded = False
        projected = []
        for t in range(n_quarters):
            dep = current_ppe * ratio
            if band and ttm_path[t]:
                lo, hi = band[0] * ttm_path[t] / 4, band[1] * ttm_path[t] / 4
                if dep < lo or dep > hi:
                    dep = min(max(dep, lo), hi)
                    bounded = True
            projected.append(round(dep))
            if projected_capex is not None:
                current_ppe = max(current_ppe + projected_capex[t] - dep, 0)
            elif ttm_path and t + 1 < n_quarters and ttm_path[t]:
                current_ppe = current_ppe * (ttm_path[t + 1] / ttm_path[t])
        roll = ("PP&E rolled forward with projected capex less D&A" if projected_capex is not None
                else "PP&E grown with trailing-four-quarter revenue")
        method = f"D&A as % of PP&E ({ratio:.1%}/Q, trailing avg); {roll}"
        if band:
            method += (f"; D&A/revenue bounded to {band[0]:.1%}-{band[1]:.1%} "
                       f"(75%-125% of trailing)")
            if bounded:
                method += " — bound was binding in at least one quarter"
        return projected, method

    if revenue and projected_revenue:
        pairs = [(d, r) for d, r in zip(depreciation[-4:], revenue[-4:])
                 if d is not None and r is not None]
        tr = sum(r for _, r in pairs)
        if pairs and tr:
            ratio = sum(d for d, _ in pairs) / tr
            ttm_path = _ttm_revenue_path()
            projected = [round(ratio * ttm_path[t] / 4) for t in range(n_quarters)]
            method = (f"trailing-four-quarter D&A/revenue ({ratio:.1%}) applied to "
                      f"trailing-four-quarter projected revenue")
            return projected, method

    return None, "insufficient data"


def project_tax_rate(historical, guidance, n_quarters):
    """Use guidance tax rate if available, else trailing effective rate."""
    guidance_rate = guidance.get("tax_rate") if guidance else None

    if guidance_rate is not None:
        projected = [guidance_rate] * n_quarters
        method = f"guidance tax rate ({guidance_rate:.1%})"
        return projected, method

    # Compute effective tax rate from net_income and operating data
    revenue = historical.get("revenue")
    cost_of_revenue = historical.get("cost_of_revenue")
    opex = historical.get("operating_expenses")
    net_income = historical.get("net_income")

    if not net_income or not revenue:
        return None, "insufficient data"

    # Approximate pre-tax income and compute effective rate
    rates = []
    for i in range(len(net_income)):
        r = revenue[i] if i < len(revenue) else None
        c = cost_of_revenue[i] if cost_of_revenue and i < len(cost_of_revenue) else None
        o = opex[i] if opex and i < len(opex) else None
        ni = net_income[i]

        if r is None or ni is None or r == 0:
            continue

        # Approximate pre-tax income
        if c is not None and o is not None:
            pretax = r - c - o
        else:
            continue

        if pretax <= 0 or ni <= 0:
            continue

        eff_rate = 1 - (ni / pretax)
        if 0 < eff_rate < 0.5:  # Sanity check
            rates.append(eff_rate)

    if not rates:
        return None, "insufficient data"

    trailing = statistics.mean(rates[-4:]) if len(rates) >= 4 else statistics.mean(rates)
    projected = [round(trailing, 4)] * n_quarters
    method = f"trailing effective tax rate ({trailing:.1%})"
    return projected, method


def project_shares(historical, n_quarters):
    """Project share count using trailing buyback rate."""
    shares = historical.get("shares_outstanding")
    if not shares:
        return None, "insufficient data"

    valid = [s for s in shares if s is not None]
    if len(valid) < 2:
        return None, "insufficient data"

    # Compute average QoQ change rate
    qoq_rates = []
    for i in range(1, len(valid)):
        if valid[i - 1] != 0:
            qoq_rates.append(valid[i] / valid[i - 1] - 1)

    if not qoq_rates:
        return None, "insufficient data"

    # Use trailing 4Q average rate
    trailing_rate = statistics.mean(qoq_rates[-4:]) if len(qoq_rates) >= 4 else statistics.mean(qoq_rates)

    current = valid[-1]
    projected = []
    for t in range(n_quarters):
        current = current * (1 + trailing_rate)
        projected.append(round(current))

    direction = "buyback" if trailing_rate < 0 else "dilution"
    method = f"trailing QoQ {direction} rate ({trailing_rate:+.3%}/Q)"
    return projected, method


# ---------------------------------------------------------------------------
# Main engine
# ---------------------------------------------------------------------------

def run_projection(context):
    """Run the full projection pipeline given a context dict.

    Returns the output dict with projections and assumptions.
    """
    ticker = context.get("ticker", "UNKNOWN")
    n_quarters = context.get("projection_quarters", 8)
    historical = context.get("historical", {})
    guidance = context.get("guidance", {})
    periods_hist = historical.get("periods", [])

    long_term_growth = context.get("long_term_growth", 0.03)
    decay_factor = context.get("decay_factor", 0.85)

    if not periods_hist:
        raise ValueError("historical.periods is required")

    # Generate projection period labels
    last_period = periods_hist[-1]
    proj_periods = advance_periods(last_period, n_quarters)

    methods = {}
    projections = {"periods": proj_periods}

    # 1. Revenue
    proj_revenue, rev_method = project_revenue(
        historical, guidance, n_quarters, long_term_growth, decay_factor
    )
    if proj_revenue is not None:
        projections["revenue"] = proj_revenue
        methods["revenue"] = rev_method

    # 2. Gross Margin & Gross Profit
    proj_gm, gm_method = project_gross_margin(historical, guidance, n_quarters)
    if proj_gm is not None:
        projections["gross_margin"] = proj_gm
        methods["gross_margin"] = gm_method

        if proj_revenue is not None:
            projections["gross_profit"] = [
                round(proj_revenue[i] * proj_gm[i]) for i in range(n_quarters)
            ]

    # 3. Operating Margin & Operating Income
    proj_om, om_method = project_operating_margin(
        historical, proj_revenue, n_quarters,
        projected_gross_margin=proj_gm,
        opex_floor=context.get("opex_floor", 0.75),
        decay=decay_factor,
    )
    if proj_om is not None:
        projections["operating_margin"] = proj_om
        methods["operating_margin"] = om_method

        if proj_revenue is not None:
            projections["operating_income"] = [
                round(proj_revenue[i] * proj_om[i]) for i in range(n_quarters)
            ]

    # 4. CapEx
    proj_capex, capex_method = project_capex(
        historical, guidance, proj_revenue, n_quarters, proj_periods
    )
    if proj_capex is not None:
        projections["capex"] = proj_capex
        methods["capex"] = capex_method

    # 5. D&A
    proj_dep, dep_method = project_depreciation(
        historical, proj_revenue, n_quarters, projected_capex=proj_capex
    )
    if proj_dep is not None:
        projections["depreciation"] = proj_dep
        methods["depreciation"] = dep_method

    # 6. Tax Rate
    proj_tax, tax_method = project_tax_rate(historical, guidance, n_quarters)
    if proj_tax is not None:
        projections["tax_rate"] = proj_tax if any(t != proj_tax[0] for t in proj_tax) else proj_tax
        methods["tax_rate"] = tax_method

    # 7. Share Count
    proj_shares, shares_method = project_shares(historical, n_quarters)
    if proj_shares is not None:
        projections["shares_outstanding"] = proj_shares
        methods["shares_outstanding"] = shares_method

    # Derived metrics
    # Net Income = operating_income * (1 - tax_rate)
    if "operating_income" in projections and proj_tax is not None:
        projections["net_income"] = [
            round(projections["operating_income"][i] * (1 - proj_tax[i]))
            for i in range(n_quarters)
        ]
        methods["net_income"] = "operating income * (1 - tax rate)"

        # Net Margin
        if proj_revenue is not None:
            projections["net_margin"] = [
                round(safe_div(projections["net_income"][i], proj_revenue[i]), 4)
                if proj_revenue[i] else None
                for i in range(n_quarters)
            ]

    # EPS = net_income / shares_outstanding
    if "net_income" in projections and "shares_outstanding" in projections:
        projections["eps"] = [
            round(safe_div(projections["net_income"][i], projections["shares_outstanding"][i]), 2)
            if projections["shares_outstanding"][i] else None
            for i in range(n_quarters)
        ]
        methods["eps"] = "net income / shares outstanding"

    # FCF = net_income + depreciation - capex (simplified)
    if "net_income" in projections:
        dep_vals = projections.get("depreciation")
        capex_vals = projections.get("capex")
        if dep_vals is not None or capex_vals is not None:
            fcf = []
            for i in range(n_quarters):
                ni = projections["net_income"][i]
                dep = dep_vals[i] if dep_vals else 0
                cap = capex_vals[i] if capex_vals else 0
                fcf.append(round(ni + dep - cap))
            projections["fcf"] = fcf
            methods["fcf"] = "net income + depreciation - capex"

    validate_projections(projections, historical)

    # Build output
    output = {
        "ticker": ticker,
        "generated_at": date.today().isoformat(),
        "projection_quarters": n_quarters,
        "assumptions": {
            "long_term_growth": long_term_growth,
            "decay_factor": decay_factor,
            "opex_floor": context.get("opex_floor", 0.75),
            "methods": methods,
        },
        "projections": projections,
    }

    return output


# ---------------------------------------------------------------------------
# Sanity checks
# ---------------------------------------------------------------------------

def _ttm_margin_band(revenue, costs_list):
    """Min/max trailing-four-quarter margin over history (None if < 4 quarters)."""
    vals = []
    for end in range(4, len(revenue) + 1):
        rev = revenue[end - 4:end]
        if any(v is None for v in rev) or not sum(rev):
            continue
        total_cost = 0
        ok = True
        for costs in costs_list:
            window = costs[end - 4:end]
            if len(window) < 4 or any(v is None for v in window):
                ok = False
                break
            total_cost += sum(window)
        if ok:
            vals.append(1 - total_cost / sum(rev))
    return (min(vals), max(vals)) if vals else None


def validate_projections(projections, historical):
    """Raise ValueError if the projections are internally impossible.

    Checks:
    1. Revenue is positive in every projected quarter.
    2. Gross and operating margins are within (-100%, 100%).
    3. Operating margin never exceeds gross margin.
    4. Projected trailing-four-quarter operating margin stays within 15 points of
       the historical trailing-four-quarter range (catches runaway compounding).
    5. D&A and capex are non-negative.
    """
    problems = []
    rev = projections.get("revenue")
    gm = projections.get("gross_margin")
    om = projections.get("operating_margin")
    periods = projections.get("periods", [])

    def label(i):
        return periods[i] if i < len(periods) else f"t+{i + 1}"

    if rev:
        for i, v in enumerate(rev):
            if v is None or v <= 0:
                problems.append(f"revenue is not positive in {label(i)} ({v})")
    for name, series in (("gross_margin", gm), ("operating_margin", om)):
        if series:
            for i, v in enumerate(series):
                if v is None or not -1 < v < 1:
                    problems.append(f"{name} out of range in {label(i)} ({v})")
    if gm and om:
        for i, (g, o) in enumerate(zip(gm, om)):
            if g is not None and o is not None and o > g + 1e-9:
                problems.append(
                    f"operating margin ({o:.1%}) exceeds gross margin ({g:.1%}) in {label(i)}")
    for name in ("depreciation", "capex"):
        series = projections.get(name)
        if series:
            for i, v in enumerate(series):
                if v is not None and v < 0:
                    problems.append(f"{name} is negative in {label(i)} ({v})")

    h_rev = historical.get("revenue") or []
    h_cogs = historical.get("cost_of_revenue") or []
    h_opex = historical.get("operating_expenses") or []
    if rev and om and h_rev and h_cogs and h_opex and len(rev) >= 4:
        band = _ttm_margin_band(h_rev, [h_cogs, h_opex])
        if band:
            lo, hi = band[0] - 0.15, band[1] + 0.15
            for end in range(4, len(rev) + 1):
                w_rev = rev[end - 4:end]
                ttm = sum(r * m for r, m in zip(w_rev, om[end - 4:end])) / sum(w_rev)
                if not lo <= ttm <= hi:
                    problems.append(
                        f"trailing-four-quarter operating margin {ttm:.1%} at {label(end - 1)} is "
                        f"outside the historical range {band[0]:.1%}-{band[1]:.1%} by more than 15 points")
                    break

    if problems:
        raise ValueError("projection sanity check failed: " + "; ".join(problems))


def self_test():
    """Built-in sanity test on a strongly seasonal company. Exits non-zero on failure."""
    # Holiday-quarter seasonality: Q4 revenue ~35% above Q3, flat ~6% YoY growth,
    # 45% gross margin, opex growing ~6% YoY.
    periods, revenue, cogs, opex, dep, capex, shares, ni = [], [], [], [], [], [], [], []
    seasonal = [1.30, 0.95, 0.90, 0.97]
    y, q = 2023, 3
    for i in range(12):
        y, q = next_period(y, q)
        periods.append(format_period(y, q))
        growth = 1.06 ** (i // 4)
        r = round(100000 * seasonal[i % 4] * growth)
        o = round(15000 * growth)
        revenue.append(r)
        cogs.append(round(r * 0.55))
        opex.append(o)
        dep.append(round(3000 * growth))
        capex.append(round(2500 * growth))
        shares.append(round(15000 * (0.995 ** i), 3))
        ni.append(round((r - r * 0.55 - o) * 0.83))
    ctx = {
        "ticker": "TEST", "projection_quarters": 20,
        "historical": {"periods": periods, "revenue": revenue, "cost_of_revenue": cogs,
                       "operating_expenses": opex, "net_income": ni, "capex": capex,
                       "depreciation": dep, "shares_outstanding": shares},
    }
    out = run_projection(ctx)["projections"]
    failures = []
    om, gm, rv = out["operating_margin"], out["gross_margin"], out["revenue"]
    hist_ttm = 1 - (sum(cogs[-4:]) + sum(opex[-4:])) / sum(revenue[-4:])
    for end in range(4, 21, 4):
        w = rv[end - 4:end]
        ttm = sum(r * m for r, m in zip(w, om[end - 4:end])) / sum(w)
        if abs(ttm - hist_ttm) > 0.05:
            failures.append(f"year {end // 4} operating margin {ttm:.1%} drifted more than 5 points "
                            f"from the trailing {hist_ttm:.1%} on a steady-state input")
    if any(o > g for o, g in zip(om, gm)):
        failures.append("operating margin exceeds gross margin")
    if out["depreciation"][-1] <= out["depreciation"][0]:
        failures.append("D&A did not grow with revenue")
    # The validator must reject an impossible projection.
    try:
        validate_projections({"periods": ["2030Q1"], "revenue": [100],
                              "gross_margin": [0.40], "operating_margin": [0.50]}, {})
        failures.append("validator accepted operating margin above gross margin")
    except ValueError:
        pass
    if failures:
        print("SELF-TEST FAILED: " + "; ".join(failures), file=sys.stderr)
        sys.exit(1)
    print("self-test passed")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Financial projection engine: takes historical data and produces forward projections.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--context",
        default=None,
        help="Path to input JSON: historical.* quarterly arrays (oldest first), optional "
             "guidance.*, and projection_quarters (default 8; use 20 for a 5-year DCF). "
             "Full schema below.",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run the built-in sanity tests and exit.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Path to write output JSON. If omitted, prints to stdout.",
    )

    args = parser.parse_args()

    if args.self_test:
        self_test()
        return
    if not args.context:
        parser.error("--context is required (or use --self-test)")

    # Read input
    try:
        with open(args.context, "r") as f:
            context = json.load(f)
    except FileNotFoundError:
        print(f"Error: input file not found: {args.context}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: invalid JSON in {args.context}: {e}", file=sys.stderr)
        sys.exit(1)

    # Run projection
    try:
        result = run_projection(context)
    except Exception as e:
        print(f"Error during projection: {e}", file=sys.stderr)
        sys.exit(1)

    # Output
    output_json = json.dumps(result, indent=2)

    if args.output:
        try:
            with open(args.output, "w") as f:
                f.write(output_json)
                f.write("\n")
            print(f"Projections written to {args.output}", file=sys.stderr)
        except IOError as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output_json)


if __name__ == "__main__":
    main()
