# Slide Templates

HTML and CSS for each slide type in the default deck. Slide numbers here match the slide list in `../SKILL.md` Phase 4. Components (tables, charts, callouts) are in `financial-components.md`.

## Base Slide CSS

Copy this block into the deck's `<style>` once. All text sizes come from the six-step scale below. Do not write a `font-size` in an inline `style` attribute and do not add sizes.

| Class | Size | Use |
|---|---|---|
| `.t-cover` | 32px | Cover title, section divider title |
| `.slide-header` | 24px | Slide title (a takeaway, not a topic) |
| `.t-kpi` | 18px | KPI callout values, the executive-summary headline |
| `.t-sub` | 14px | Sub-headings, cover date line |
| (default) | 12px | Body text, bullets, table cells |
| `.t-small` | 11px | Table headers and sub-rows, chart labels, footnotes, slide footer |

```css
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

@page { size: 1280px 720px; margin: 0; }

body {
    margin: 0;
    padding: 0;
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Arial, sans-serif;
    font-size: 12px;
    line-height: 1.5;
    color: var(--near-black);
}

.slide {
    width: 1280px;
    height: 720px;
    padding: 40px 50px 44px 50px;
    page-break-after: always;
    position: relative;
    overflow: hidden;          /* PDF pages are fixed size; the overflow check in SKILL.md Phase 5 catches clipped content */
    box-sizing: border-box;
}

.t-cover  { font-size: 32px; font-weight: 700; }
.t-kpi    { font-size: 18px; font-weight: 700; color: var(--navy); }
.t-sub    { font-size: 14px; font-weight: 600; color: var(--navy); }
.t-small  { font-size: 11px; }
.muted    { color: var(--dark-gray); }

.slide-header {
    font-size: 24px;
    font-weight: 700;
    color: var(--navy);
    border-bottom: 2px solid var(--gold);
    padding-bottom: 8px;
    margin-bottom: 18px;
}

.slide-footer {
    position: absolute;
    bottom: 14px;
    left: 50px;
    right: 50px;
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: var(--dark-gray);
}

.slide-source { font-size: 11px; font-style: italic; color: var(--dark-gray); margin-top: 6px; }

.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 30px; }

.headline {
    font-size: 18px;
    font-weight: 700;
    color: var(--navy);
    border-left: 5px solid var(--gold);
    background: var(--light-gray);
    padding: 12px 16px;
    margin-bottom: 16px;
}

.marking { color: var(--red); font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }

a { color: var(--steel-blue); text-decoration: none; }
ul { padding-left: 16px; margin: 6px 0; }
li { margin-bottom: 4px; }
```

## Slide Footer

Every slide except the cover and the dividers carries a footer:

```html
<div class="slide-footer">
    <span>{LEFT}</span>
    <span>{CENTER}</span>
    <span>{PAGE_NUMBER}</span>
</div>
```

- `{LEFT}`: "Prepared by {FIRM_NAME} | Data sourced from Daloopa" if the user gave a firm name; otherwise "Data sourced from Daloopa". Never an invented firm or bank name.
- `{CENTER}`: empty by default. `<span class="marking">{MARKING}</span>` only if the user asked for a marking such as "Confidential" or "Draft", using their wording.

## 1. Cover

```html
<div class="slide" style="background: linear-gradient(135deg, var(--navy) 0%, #2C4066 100%); display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center;">
    <div class="t-cover" style="color: white; margin-bottom: 8px;">{COMPANY_NAME}</div>
    <div class="t-kpi" style="color: var(--gold); margin-bottom: 40px;">{DECK_TITLE}</div>
    <div class="t-sub" style="color: rgba(255,255,255,0.75); font-weight: 400;">{DATE}</div>
    <!-- Only if the user gave a firm name: -->
    <div style="color: rgba(255,255,255,0.6); margin-top: 8px;">Prepared by {FIRM_NAME}</div>
    <!-- Only if the user asked for a marking: -->
    <div class="t-small marking" style="position: absolute; bottom: 30px;">{MARKING}</div>
</div>
```

## 2. Table of Contents

```html
<div class="slide">
    <div class="slide-header">Contents</div>
    <div style="display: flex; flex-direction: column; gap: 16px; margin-top: 30px;">
        <div style="display: flex; align-items: center; gap: 16px;">
            <div style="width: 36px; height: 36px; background: var(--navy); color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700;">1</div>
            <div class="t-sub" style="font-weight: 400; color: var(--near-black);">{SECTION_TITLE}</div>
        </div>
        <!-- Repeat for each section -->
    </div>
    <!-- footer -->
</div>
```

## 3. Executive Summary

The headline is the deck's conclusion: one sentence a board member or PM would act on.

```html
<div class="slide">
    <div class="slide-header">Executive Summary</div>
    <div class="headline">{CONCLUSION: one sentence that takes a position}</div>
    <div class="two-col">
        <div>
            <div class="t-sub">What the conclusion rests on</div>
            <ul>
                <li>{supporting number 1, cited}</li>
                <li>{supporting number 2, cited}</li>
                <li>{supporting number 3, cited}</li>
            </ul>
            <div class="t-sub" style="margin-top: 12px;">What would change this view</div>
            <ul><li>{observable datapoint}</li></ul>
        </div>
        <div>
            <div class="t-sub">Key findings</div>
            <ul>
                <li>{finding_1}</li>
                <li>{finding_2}</li>
                <li>{finding_3}</li>
            </ul>
        </div>
    </div>
    <!-- footer -->
</div>
```

## 4, 7, 12. Section Divider

```html
<div class="slide" style="background: var(--navy); display: flex; flex-direction: column; justify-content: center; align-items: center;">
    <div class="t-sub" style="color: var(--gold); letter-spacing: 3px; text-transform: uppercase; margin-bottom: 12px;">Section {N}</div>
    <div class="t-cover" style="color: white;">{SECTION_TITLE}</div>
</div>
```

## 5. Company Overview

```html
<div class="slide">
    <div class="slide-header">{TAKEAWAY ABOUT THE BUSINESS}</div>
    <!-- KPI callout row: financial-components.md -->
    <div style="margin-bottom: 14px;">{2-3 sentence business description, cited to the filing}</div>
    <div class="two-col">
        <div><!-- Segment table: dense financial table component --></div>
        <div><!-- Segment or geographic mix: stacked bar component --></div>
    </div>
    <div class="slide-source">Source: Daloopa (company filings). Prices: Daloopa, close on {date}.</div>
    <!-- footer -->
</div>
```

## 6. Financial Summary

One dense financial table (component in `financial-components.md`): five fiscal years as annual columns plus the last four quarters, at most 10 data columns. Rows: revenue through diluted EPS, EBITDA and levered FCF, margin sub-rows, YoY sub-rows. At most 18 rows on the slide; the rest goes to the appendix. One commentary block beside or below the table.

## 8. Peer Benchmarking

Comps table (layout in `ib-advisory-patterns.md`): the target and 6-10 peers, calendar-period labels, multiples per `../../valuation-conventions.md`, with median and 25th-75th percentile rows, "NM" where a multiple is not meaningful, and `n` beside each statistic. Footnote out-of-industry peers and any third-party multiple.

## 9. Valuation Summary

Football-field component as inline SVG (see `financial-components.md`) with a current-price line, beside a table of low / base / high per method and the one assumption that drives each. Control-basis methods (precedent transactions, LBO) are labelled as such and not averaged with minority-basis methods.

## 10. DCF Detail

Projection table (five years: revenue, EBIT, unlevered FCF), the EV-to-equity bridge as a small table, the sensitivity matrix component, and a short assumptions list with every default labelled.

## 11. Scenario Analysis

Scenario range component (see `financial-components.md`) showing bear, base and bull value per share against the current price, beside a table of each scenario's key assumptions, 12-month value, upside or downside, and probability. State the probability-weighted value and which scenario the current price is closest to.

## 13. Conclusion and Recommendation

```html
<div class="slide">
    <div class="slide-header">{THE RECOMMENDATION, AS A SENTENCE}</div>
    <div class="headline">{Conclusion restated with the valuation range}</div>
    <div class="two-col">
        <div>
            <div class="t-sub">Why</div>
            <ul><li>{reason, cited}</li><li>{reason, cited}</li><li>{reason, cited}</li></ul>
        </div>
        <div>
            <div class="t-sub">Risks to this view</div>
            <ul><li>{risk and its early-warning indicator}</li></ul>
            <div class="t-sub" style="margin-top: 12px;">What to watch next</div>
            <ul><li>{dated catalyst or datapoint}</li></ul>
        </div>
    </div>
    <!-- footer -->
</div>
```

## 14+. Appendix

Supporting tables that did not fit: full quarterly statements, KPI history, peer detail, the assumptions behind each valuation method, and the source list. Same components and the same type scale as the body. Use as many appendix slides as the content needs instead of shrinking text or letting a table run off the slide.

## Optional: Disclaimer

Include a disclaimer slide only if the user asks for one **and supplies the wording**. Do not draft legal language. Place it after the cover, in default 12px text, and renumber the following slides.
