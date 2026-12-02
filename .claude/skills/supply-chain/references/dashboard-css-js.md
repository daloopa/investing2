# Supply Chain Dashboard: CSS and JavaScript

Reference for the `/supply-chain` skill. Read it before writing any HTML (SKILL.md Step 8), together with `document-structure.md`, which defines the page sections these styles and functions serve. The code below was rendered and checked in a browser: use it as written and change only the data.

## How the page is put together

- **Everything a reader can cite is static HTML**, written by the build script: the bottom line, KPI bar, cards, tables, shock matrices and every company's detail section. Citation links are ordinary `<a>` elements in that markup.
- **JavaScript does three things only**: draws the chain map on a canvas, moves a company's static detail section into the overlay when its card or node is clicked, and moves it back on close. It builds no tables and writes no HTML strings, so the DOM safety rule in SKILL.md is met by construction.
- **Detail sections live in `#appendix`.** On screen they are hidden until opened in the overlay. In print the overlay is hidden and every detail section prints as an appendix, one company per page.
- **The per-company chart is inline SVG**, not canvas, so it sits inside the static detail section and prints. It follows `../../design-system.md` (Charts in HTML Reports).

## Typography and width

- The dashboard uses the template's type scale and adds no font sizes of its own. Its components use five of the template's variables: `--fs-h1` (page title), `--fs-h3` (KPI values, detail headings), `--fs-body` (card titles, prose), `--fs-table` (tables, relationship panel), `--fs-small` (labels, badges, card facts). Section headings are ordinary `<h2>`.
- No inline `font-size` anywhere. The only inline styles permitted are the `width` percentages on inventory-mix bar segments.
- **This dashboard overrides the template's reading width**: `body` is 1280px, not 1040px, because the chain map and 8-quarter tables need it. This is the one sanctioned override (`../../design-system.md`, fixed-canvas formats).
- Canvas text is 12px, bold for column headings. Nothing smaller.

## CSS

Copy the `<style>` block of `../../report-template.html` verbatim, then append:

```css
/* === SUPPLY CHAIN DASHBOARD EXTENSIONS (append after the report-template.html <style> contents) === */
/* Text sizes: only the template's variables. Five are used here: --fs-h1, --fs-h3, --fs-body, --fs-table, --fs-small. */

body { max-width: 1280px; }                 /* deliberate override of the template's 1040px reading width */

.toolbar { text-align: right; margin-bottom: 8px; }
.toolbar button { font: inherit; font-size: var(--fs-small); padding: 6px 12px; border: 1px solid var(--mid-gray);
  background: #fff; color: var(--navy); border-radius: 4px; cursor: pointer; }

.kpi-bar { display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px; margin: 16px 0; }
.kpi-item { background: var(--light-gray); border-left: 3px solid var(--gold); padding: 8px 12px; }
.kpi-label { font-size: var(--fs-small); color: var(--dark-gray); text-transform: uppercase; letter-spacing: 0.4px; }
.kpi-value { font-size: var(--fs-h3); font-weight: 600; color: var(--navy); }

#network-wrap { border: 1px solid var(--mid-gray); margin: 12px 0; }
#network { display: block; width: 100%; cursor: pointer; }

.card-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 12px; margin: 12px 0 20px; }
.card { border: 1px solid var(--mid-gray); border-left: 4px solid var(--steel-blue); padding: 10px 12px; background: #fff; }
.card.customer { border-left-color: var(--gold); }
.card.uncovered { border-left-color: var(--dark-gray); border-style: dashed; }
.card[data-detail] { cursor: pointer; }
.card[data-detail]:hover, .card[data-detail]:focus { background: var(--light-gray); outline: none; }
.card-title { font-size: var(--fs-body); font-weight: 600; color: var(--navy); }
.card-sub { font-size: var(--fs-small); color: var(--dark-gray); margin: 2px 0 6px; }
.card dl { display: grid; grid-template-columns: auto auto; gap: 2px 8px; margin: 0; font-size: var(--fs-small); }
.card dt { color: var(--dark-gray); }
.card dd { margin: 0; text-align: right; font-variant-numeric: tabular-nums; }

.badge { display: inline-block; font-size: var(--fs-small); font-weight: 600; padding: 1px 8px; border-radius: 10px; }
.badge.high { background: #FBEAE8; color: var(--red); }
.badge.med  { background: #FBF4E3; color: #8A6D1F; }
.badge.low  { background: #E8F6EE; color: #1E8449; }
.badge.na   { background: var(--mid-gray); color: var(--dark-gray); }
td.high { background: #FBEAE8; } td.med { background: #FBF4E3; } td.low { background: #E8F6EE; }

.inv-bar { display: flex; height: 12px; min-width: 140px; background: var(--mid-gray); }
.inv-bar .rm { background: var(--navy); } .inv-bar .wip { background: var(--steel-blue); } .inv-bar .fg { background: var(--gold); }

/* Detail sections: static HTML in the appendix; shown on screen only inside the overlay; all printed */
#appendix > h2 { display: none; }
#appendix .detail { display: none; }
#overlay { position: fixed; inset: 0; background: rgba(27, 42, 74, 0.55); display: none; z-index: 10; overflow-y: auto; padding: 32px 16px; }
#overlay.open { display: block; }
#overlay-panel { background: #fff; max-width: 1100px; margin: 0 auto; padding: 20px 28px 28px; position: relative; }
#overlay-panel .detail { display: block; }
#overlay-close { position: absolute; top: 10px; right: 14px; font: inherit; font-size: var(--fs-h3); border: 0; background: none; color: var(--dark-gray); cursor: pointer; }
.rel-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 24px; margin: 8px 0 12px; font-size: var(--fs-table); }

@media print {
  .toolbar, #overlay { display: none !important; }
  #appendix > h2, #appendix .detail { display: block; }
  #appendix .detail { page-break-before: always; }
  .card, .kpi-item { break-inside: avoid; }
}
```

Color use: navy, steel blue and gold from the palette for structure; the three tinted backgrounds on badges and matrix cells are the only additions, and they always carry the word HIGH, MED or LOW as well, so nothing depends on color alone.

## JavaScript

One `<script>` at the end of `<body>`. Fill `NET.nodes` and `NET.edges` from the assembled data; leave the rest as is.

```javascript
// Embedded data: only what the network needs. Every figure a reader sees is static HTML written by the build script.
// col: 0 = tier-2 suppliers (names only), 1 = tier-1 suppliers, 2 = target, 3 = customers, 4 = end markets / customers' customers (names only)
var NET = {
  nodes: [/* {id:"TSM", label:"TSM", col:1, importance:"high", detail:"detail-TSM"}, ... detail is null for name-only nodes */],
  edges: [/* {from:"TSM", to:"AAPL"}, ... always pointing downstream */]
};
var COLS = ["TIER 2 (NAMES)", "TIER 1 SUPPLIERS", "TARGET", "CUSTOMERS", "END MARKETS (NAMES)"];
var FILL = {target: "#1B2A4A", high: "#4A6FA5", med: "#8FA8C8", low: "#C9D6E6", none: "#E9ECEF"};
var NODE_W = 132, NODE_H = 30, ROW_GAP = 12, TOP = 44, hit = [];

function drawNetwork() {
  var cv = document.getElementById("network"), wrap = cv.parentElement;
  var perCol = [0, 0, 0, 0, 0];
  NET.nodes.forEach(function (n) { perCol[n.col]++; });
  var rows = Math.max.apply(null, perCol);
  var w = wrap.clientWidth, h = TOP + rows * (NODE_H + ROW_GAP) + 16;   // height follows the tallest column
  var dpr = window.devicePixelRatio || 1;
  cv.style.height = h + "px";
  cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);       // backing store at device resolution
  var ctx = cv.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);                                // draw in CSS pixels
  ctx.clearRect(0, 0, w, h);
  var colX = function (c) { return w * (0.1 + 0.2 * c); };
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  ctx.font = "bold 12px 'Segoe UI', -apple-system, Arial, sans-serif"; ctx.fillStyle = "#6C757D";
  COLS.forEach(function (t, c) { if (perCol[c]) ctx.fillText(t, colX(c), 18); });
  var seen = [0, 0, 0, 0, 0], pos = {};
  hit = [];
  NET.nodes.forEach(function (n) {
    var colH = perCol[n.col] * (NODE_H + ROW_GAP) - ROW_GAP, usable = h - TOP - 16;
    var y = TOP + (usable - colH) / 2 + seen[n.col]++ * (NODE_H + ROW_GAP) + NODE_H / 2;
    pos[n.id] = {x: colX(n.col), y: y};
  });
  ctx.strokeStyle = "#ADB5BD"; ctx.lineWidth = 1;
  NET.edges.forEach(function (e) {
    var a = pos[e.from], b = pos[e.to];
    if (!a || !b) return;
    var x1 = a.x + NODE_W / 2, x2 = b.x - NODE_W / 2, mx = (x1 + x2) / 2;
    ctx.beginPath(); ctx.moveTo(x1, a.y); ctx.bezierCurveTo(mx, a.y, mx, b.y, x2, b.y); ctx.stroke();
  });
  NET.nodes.forEach(function (n) {
    var p = pos[n.id], x = p.x - NODE_W / 2, y = p.y - NODE_H / 2;
    var key = n.col === 2 ? "target" : (n.detail ? (n.importance || "low") : "none");
    ctx.fillStyle = FILL[key];
    ctx.fillRect(x, y, NODE_W, NODE_H);
    if (!n.detail && n.col !== 2) { ctx.setLineDash([4, 3]); ctx.strokeStyle = "#6C757D"; ctx.strokeRect(x + 0.5, y + 0.5, NODE_W - 1, NODE_H - 1); ctx.setLineDash([]); ctx.strokeStyle = "#ADB5BD"; }
    ctx.fillStyle = (key === "target" || key === "high") ? "#FFFFFF" : "#1B2A4A";
    ctx.font = "12px 'Segoe UI', -apple-system, Arial, sans-serif";
    var label = n.label.length > 18 ? n.label.slice(0, 17) + "…" : n.label;
    ctx.fillText(label, p.x, p.y);
    if (n.detail) hit.push({x: x, y: y, w: NODE_W, h: NODE_H, detail: n.detail});
  });
}

function openDetail(id) {
  var sec = document.getElementById(id);
  if (!sec) return;
  closeDetail();
  document.getElementById("overlay-panel").appendChild(sec);   // move the static section in; no HTML strings
  document.getElementById("overlay").classList.add("open");
}
function closeDetail() {
  var panel = document.getElementById("overlay-panel"), sec = panel.querySelector(".detail");
  if (sec) document.getElementById("appendix").appendChild(sec); // move it back so it prints
  document.getElementById("overlay").classList.remove("open");
}

document.addEventListener("DOMContentLoaded", function () {
  drawNetwork();
  window.addEventListener("resize", drawNetwork);
  document.getElementById("network").addEventListener("click", function (ev) {
    var r = this.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
    for (var i = 0; i < hit.length; i++) {
      var b = hit[i];
      if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h) { openDetail(b.detail); return; }
    }
  });
  Array.prototype.forEach.call(document.querySelectorAll(".card[data-detail]"), function (card) {
    card.setAttribute("tabindex", "0"); card.setAttribute("role", "button");
    card.addEventListener("click", function () { openDetail(card.getAttribute("data-detail")); });
    card.addEventListener("keydown", function (ev) { if (ev.key === "Enter") openDetail(card.getAttribute("data-detail")); });
  });
  document.getElementById("overlay-close").addEventListener("click", closeDetail);
  document.getElementById("overlay").addEventListener("click", function (ev) { if (ev.target === this) closeDetail(); });
  document.addEventListener("keydown", function (ev) { if (ev.key === "Escape") closeDetail(); });
  window.addEventListener("beforeprint", closeDetail);
});
document.getElementById("print-btn").addEventListener("click", function () { window.print(); });
```

Notes on the pattern:
- **Sharp on high-density screens.** The canvas backing store is sized by `devicePixelRatio` and the context is scaled to match, so drawing code works in CSS pixels.
- **Height follows content.** Canvas height is computed from the tallest column (rows × 42px + header), not fixed.
- **Hit-testing** uses the node boxes recorded during the last draw, in the same CSS-pixel coordinates as the click.
- **Name-only nodes** (`detail: null`: tier-2 names, end markets, companies without Daloopa coverage) are drawn gray with a dashed outline and are not clickable.
- **Node labels** are the ticker for covered companies and a short name otherwise; labels over 18 characters are truncated on the map only.
- **Required element ids**: `network` (canvas, inside `#network-wrap`), `appendix`, `overlay`, `overlay-panel`, `overlay-close`, `print-btn`. Each clickable card carries `data-detail="detail-{TICKER}"`, and the matching static section is `<section class="detail" id="detail-{TICKER}">`.
- The map is a navigation aid drawn from the same relationships as the cards. It plots no financial values.
