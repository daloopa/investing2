# Financial Components

Reusable components for deck slides. All use the palette variables and the six-step type scale defined in `slide-templates.md` (32 / 24 / 18 / 14 / 12 / 11px). The examples below carry sizes inline only so each snippet is readable on its own: every size is one of those six, and nothing in a deck is smaller than 11px.

**Self-contained.** A deck loads nothing from the network: no external images, fonts or scripts. Charts are the CSS or inline SVG components below. A PNG from `infra/chart_generator.py` may be used only if it is embedded as a base64 `data:` URI.

**Fit.** A slide is 1280 × 720px and clips what does not fit. Budgets: at most 18 table rows and 10 data columns per slide at 11-12px; at most two components side by side. Move the rest to an appendix slide. Phase 5 of `../SKILL.md` checks for overflow.

**Example values** in the snippets (company names, figures) are placeholders showing the format. Never copy them into a deck.

## KPI Callout Row

4-6 highlighted metrics displayed in boxes across the top of a slide.

```html
<div style="display: flex; gap: 12px; margin-bottom: 20px;">
    <div style="flex: 1; background: var(--light-gray); padding: 14px 12px; border-radius: 4px; text-align: center; border-top: 3px solid var(--navy);">
        <div style="font-size: 11px; color: var(--dark-gray); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px;">Market Cap</div>
        <div style="font-size: 18px; font-weight: 700; color: var(--navy);">$3.4T</div>
    </div>
    <!-- Repeat for each KPI -->
</div>
```

## Dense Financial Table

For income statements, balance sheets, cash flow. Supports row grouping and subtotals.

```html
<table style="width: 100%; border-collapse: collapse; font-size: 11px; font-variant-numeric: tabular-nums;">
    <thead>
        <tr style="background: var(--navy); color: white;">
            <th style="padding: 6px 8px; text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px;">Metric</th>
            <th style="padding: 6px 8px; text-align: right;">Q1 2024</th>
            <th style="padding: 6px 8px; text-align: right;">Q2 2024</th>
            <!-- More columns -->
        </tr>
    </thead>
    <tbody>
        <!-- Regular row -->
        <tr>
            <td style="padding: 4px 8px; border-bottom: 1px solid var(--mid-gray);">Revenue</td>
            <td style="padding: 4px 8px; text-align: right; border-bottom: 1px solid var(--mid-gray);">$94,836</td>
            <!-- More cells -->
        </tr>
        <!-- Sub-row (growth rate, italic) -->
        <tr style="background: var(--light-gray);">
            <td style="padding: 3px 8px 3px 16px; font-style: italic; color: var(--dark-gray); border-bottom: 1px solid var(--mid-gray); font-size: 11px;">YoY Growth</td>
            <td style="padding: 3px 8px; text-align: right; font-style: italic; color: var(--green); border-bottom: 1px solid var(--mid-gray); font-size: 11px;">+5.5%</td>
            <!-- More cells -->
        </tr>
        <!-- Subtotal/bold row -->
        <tr style="border-top: 2px solid var(--navy);">
            <td style="padding: 4px 8px; font-weight: 700; border-bottom: 1px solid var(--mid-gray);">Operating Income</td>
            <td style="padding: 4px 8px; text-align: right; font-weight: 700; border-bottom: 1px solid var(--mid-gray);">$29,412</td>
            <!-- More cells -->
        </tr>
        <!-- Margin row -->
        <tr style="background: var(--light-gray);">
            <td style="padding: 3px 8px 3px 16px; font-style: italic; color: var(--dark-gray); font-size: 11px;">Margin</td>
            <td style="padding: 3px 8px; text-align: right; color: var(--dark-gray); font-size: 11px;">31.0%</td>
            <!-- More cells -->
        </tr>
    </tbody>
</table>
```

## Sensitivity Matrix

Color-coded WACC vs terminal growth. Green = above current price, red = below.

```html
<table style="width: 100%; border-collapse: collapse; font-size: 11px; text-align: center; font-variant-numeric: tabular-nums;">
    <thead>
        <tr style="background: var(--navy); color: white;">
            <th style="padding: 6px;">WACC \ TGR</th>
            <th style="padding: 6px;">1.5%</th>
            <th style="padding: 6px;">2.0%</th>
            <!-- More columns -->
        </tr>
    </thead>
    <tbody>
        <tr>
            <td style="padding: 6px; font-weight: 700; background: var(--light-gray);">8.0%</td>
            <td style="padding: 6px; background: #D4EDDA; color: var(--near-black);">$245</td>
            <!-- Green bg for above current, red bg for below -->
            <td style="padding: 6px; background: #F8D7DA; color: var(--near-black);">$185</td>
        </tr>
    </tbody>
</table>
```

Use `#D4EDDA` (light green) for upside, `#F8D7DA` (light red) for downside. Bold the base case cell.

## Horizontal Bar Chart (CSS-only)

For peer comparisons, valuation ranges. No JavaScript needed.

```html
<div style="display: flex; flex-direction: column; gap: 8px;">
    <div style="display: flex; align-items: center; gap: 10px;">
        <div style="width: 100px; font-size: 11px; text-align: right; color: var(--near-black);">Peer A</div>
        <div style="flex: 1; background: var(--mid-gray); height: 24px; border-radius: 3px; position: relative;">
            <div style="width: 75%; height: 100%; background: var(--navy); border-radius: 3px;"></div>
            <span style="position: absolute; right: 8px; top: 4px; font-size: 11px; font-weight: 600;">18.5x</span>
        </div>
    </div>
    <!-- Repeat for each bar -->
</div>
```

## Vertical Bar Chart (CSS-only)

For time-series financial data.

```html
<div style="display: flex; align-items: flex-end; gap: 8px; height: 200px; border-bottom: 1px solid var(--mid-gray); padding-bottom: 4px;">
    <div style="flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end;">
        <div style="font-size: 11px; font-weight: 600; margin-bottom: 4px;">$94.8B</div>
        <div style="width: 80%; height: 85%; background: var(--navy); border-radius: 3px 3px 0 0;"></div>
        <div style="font-size: 11px; color: var(--dark-gray); margin-top: 4px;">Q1'24</div>
    </div>
    <!-- Repeat for each bar, adjust height % proportionally -->
</div>
```

## Waterfall Chart (CSS-only)

Bridge from base to target value.

```html
<div style="display: flex; align-items: flex-end; gap: 6px; height: 250px; position: relative;">
    <!-- Base bar (full height from bottom) -->
    <div style="flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end;">
        <div style="font-size: 11px; font-weight: 600; margin-bottom: 4px;">$100B</div>
        <div style="width: 70%; height: 60%; background: var(--navy); border-radius: 3px 3px 0 0;"></div>
        <div style="font-size: 11px; color: var(--dark-gray); margin-top: 4px;">Base</div>
    </div>
    <!-- Positive increment (floating bar) -->
    <div style="flex: 1; display: flex; flex-direction: column; align-items: center; position: relative; height: 100%;">
        <div style="position: absolute; bottom: 60%; width: 70%; height: 10%; background: var(--green); border-radius: 3px;">
            <span style="position: absolute; top: -16px; left: 50%; transform: translateX(-50%); font-size: 11px; font-weight: 600; color: var(--green);">+$15B</span>
        </div>
        <div style="position: absolute; bottom: 0; font-size: 11px; color: var(--dark-gray);">Organic</div>
    </div>
    <!-- Negative decrement -->
    <div style="flex: 1; display: flex; flex-direction: column; align-items: center; position: relative; height: 100%;">
        <div style="position: absolute; bottom: 67%; width: 70%; height: 5%; background: var(--red); border-radius: 3px;">
            <span style="position: absolute; top: -16px; left: 50%; transform: translateX(-50%); font-size: 11px; font-weight: 600; color: var(--red);">-$3B</span>
        </div>
        <div style="position: absolute; bottom: 0; font-size: 11px; color: var(--dark-gray);">FX</div>
    </div>
</div>
```

Compute each bar's height and offset from the data with a script, and check that the steps foot from the first bar to the last.

## Mix Bar (100% stacked, CSS-only)

Segment or geographic composition. Use this instead of a pie or donut chart. Widths are the shares, computed from the table values; show two bars (latest and a year earlier) when the mix has shifted.

```html
<div>
    <div style="display: flex; height: 28px; border-radius: 3px; overflow: hidden;">
        <div style="width: 45%; background: var(--navy);"></div>
        <div style="width: 25%; background: var(--steel-blue);"></div>
        <div style="width: 18%; background: var(--gold);"></div>
        <div style="width: 12%; background: var(--dark-gray);"></div>
    </div>
    <div style="display: flex; gap: 16px; margin-top: 8px; font-size: 11px;">
        <span><span style="display: inline-block; width: 10px; height: 10px; background: var(--navy);"></span> Segment A 45%</span>
        <!-- Repeat for each segment -->
    </div>
</div>
```

## Commentary Block

Gray background box with steel-blue left border. Use where a table or chart supports the slide's takeaway: one to three sentences, at most one per slide.

```html
<div style="background: var(--light-gray); border-left: 4px solid var(--steel-blue); padding: 12px 16px; margin: 12px 0; font-size: 11px; line-height: 1.6;">
    <strong>Key Takeaway:</strong> Revenue accelerated to +6.1% YoY, driven by the iPhone 16 cycle. Operating margins expanded +150bps to 31.0%, suggesting improved cost discipline. Watch for sustainability in Q2 as seasonal tailwinds fade.
</div>
```

## Football Field (inline SVG)

Horizontal range bars, one per valuation method, on a shared per-share axis with a vertical line at the current price. Data format and method order are in `ib-advisory-patterns.md`. Draw it as inline SVG, with geometry computed by a script from the low / base / high values in the methodology table on the same slide:

- `viewBox="0 0 760 300"`, rendered at that size; 28px bar height, 14px gap.
- Method label at the left in 12px; low and high values at the bar ends in 11px; a tick on each bar at the base value.
- Minority-basis methods in navy; control-basis methods (precedent transactions, LBO) in steel blue with "(control)" in the label.
- Current price as a gold vertical line with its value and date above the plot.
- The axis spans from about 10% below the lowest low to 10% above the highest high. No label may overlap another or leave the viewBox.

## Scenario Range (inline SVG)

For the scenario slide. One horizontal axis in price per share; three markers for bear, base and bull values (crimson, navy, green), each labelled with its value, its upside or downside to the current price and its probability; a gold vertical line at the current price; and a diamond at the probability-weighted value. Same construction rules as the football field, at `viewBox="0 0 760 160"`. Every plotted value appears in the scenario table beside it.
