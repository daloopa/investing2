# Exploded View — Construction Reference

The exploded view is the hero visual of a `/bom` report: the product "blown apart" into its main parts, each tied by a leader line to a label giving the component, its supplier(s), its estimated cost and its share of the BOM. It sits directly under the bottom-line block.

Read this file before building the view. The smartphone scaffold in Section 9 was rendered and checked; start from it and change the silhouettes and data rather than inventing a new construction.

## 1. What It Is and Is Not

- It is a **schematic drawn as inline SVG**: simplified, recognizable silhouettes in an isometric projection, separated along one axis. It is self-contained, prints, and needs no JavaScript to be read.
- It is **not a photograph and not an accurate internal layout.** Say so in the caption: "Schematic exploded view, not to scale and not a depiction of the actual internal layout."
- **Never embed, copy or hotlink a third-party teardown photo.** Those images are copyrighted. You may link to the page in the caption or Sources ("see teardown photos at {source}"), nothing more.
- **Only draw what the BOM supports.** Every part in the view is either a costed component from the component table or a generic part of that product type drawn in the "cost not sourced" style. Do not label a part with a supplier or cost that is not in the table.

## 2. Three Modes

| Mode | When | What to build |
|---|---|---|
| **Schematic (default)** | Always, unless the user supplies an image | The inline SVG described in Sections 3-8 |
| **User-supplied image** | The user gives a path or URL to an image they have the rights to use | The image as backdrop, numbered callout markers placed on it, and the same two label columns (Section 10) |
| **Link only** | In addition to either mode, when a public teardown page exists | A text link in the caption. Never an `<img>` pointing at someone else's server |

## 3. Canvas and Projection

- `viewBox="0 0 960 690"`, `width="100%"`, inside `<figure class="chart wide" id="exploded-view">`. The template's wide variant caps the rendered width at 960px, so the drawing and its text display at native size; in the ordinary `figure.chart` it would be scaled down to 75% and the labels would be too small to read.
- **Text sizes: three only**, stated here because this is a fixed-canvas graphic (`../../design-system.md`): 13 bold for label titles, 12 for cost lines and the legend, 11 for supplier lines and callout numbers. No inline `font-size` styles outside the SVG's own `font-size` attributes.
- Three vertical bands: left label column (x 20-270), drawing (x 300-660, centred on x = 480), right label column (x 690-940). The legend sits at y ≈ 660.
- Draw every part **flat, in its own simple 2D part-space** (plain `<rect>`, `<circle>`, `<path>` with ordinary coordinates), define it once in `<defs>`, and place it with an isometric transform. Do not hand-project polygons.

**The isometric transform** maps part-space (x, y) to the screen:

```
screenX = E + 0.866·x − 0.866·y
screenY = F + 0.5·x  + 0.5·y
```

As an SVG attribute: `transform="matrix(0.866,0.5,-0.866,0.5,E,F)"`.

- `E` centres the drawing. For a footprint of width W and height H in part-space, the projected shape spans screen x from `E − 0.866·H` to `E + 0.866·W`, so `E = 480 + 0.433·(H − W)`.
- `F` is the screen y of the layer's back corner. Each layer has its own `F`.
- The projected footprint is `0.866·(W + H)` wide and `0.5·(W + H)` tall. Size the footprint so the width is 280-340px. For a phone, W = 120 and H = 240 gives 312 × 180 and E = 532.

## 4. Layers and the Explode Axis

Parts are separated **vertically on screen**, as layers. Do not stack every part on its own layer: parts that are coplanar in the real product share one layer and sit side by side on it, which is what makes the drawing read as the product.

- Use **3 to 5 layers**. Top layer = the outer face the user sees (display, lid, hood, cover). Bottom layer = the enclosure, chassis or tray. Middle layers = internals.
- **Layer spacing**: each layer's `F` is the previous `F` plus the projected footprint height plus a 25-35px gap, so layers do not overlap on screen. For the phone: F = 40, 250, 460.
- Draw two dashed vertical guide lines from the extreme left and right corners of the top layer to the same corners of the bottom layer (`stroke="#ADB5BD" stroke-dasharray="3 5"`). They tell the eye the layers belong to one object.
- On an internals layer, draw a dashed ghost outline of the footprint beneath the parts so they read as sitting inside the product.

## 5. Drawing a Part

Each part is one `<g class="xv-part" data-id="{component id}" tabindex="0">` containing, in order:

1. A `<title>` with the name and cost (or "cost not sourced").
2. **Thickness**: the part's shape repeated with `<use>`, shifted down the screen one pixel at a time, in the dark shade. For thickness `t`: `translate(0,t)`, `translate(0,t−1)` … `translate(0,1)`.
3. **Top face**: the same `<use>` at `translate(0,0)` in the fill colour, with a 1px stroke.
4. **Detail** (optional): a second `<use>` of a small detail group (lens circles, speaker grille, screen inset) with the same transform as the top face.

The `translate` goes **before** the matrix in the attribute, which makes it a screen-space shift:

```html
<use href="#s-batt" transform="translate(0,3) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#CED4DA"/>
```

- **Parts mounted on another part** (chips on a board) are lifted by the lower part's visual height: use `translate(0,−lift)` for the top face and count the thickness down from there.
- **Typical thickness**: slabs and glass 6, enclosure 12, battery and modules 8-10, boards 4, chips 3.
- **Draw order** is back to front. Within a layer, draw parts in increasing order of (x + y) of their nearest corner; draw mounted parts immediately after the part they sit on. Across layers, draw the bottom layer first and the top layer last.
- Stylize sizes for legibility. A memory chip drawn to scale would be a dot; draw costed chips at least 20 × 36 in part-space so the colour can be read.

## 6. Colour: Cost Share

Fill encodes the part's share of total BOM. Use only these steps:

| Share of BOM | Top face | Sides and stroke |
|---|---|---|
| 20% or more | `#1B2A4A` | `#0F1830` |
| 10% to under 20% | `#3D5A8A` | `#263B5E` |
| 5% to under 10% | `#7C97C2` | `#56719C` |
| Under 5% | `#B9C7DE` | `#8C9DB8` |
| **Cost not sourced** | `#F1F3F5`, stroke `#6C757D` dashed `4 3` | `#CED4DA` |

- Derived estimates (for example a published share × an implied total) use the same scale as sourced ones; the label says "derived".
- Detail overlays must not hide the fill. Use low-opacity white or a thin stroke, not an opaque dark panel.
- Always include the legend row, and state what the unsourced parts represent: "cost not sourced: these parts share the $XXX est. unallocated remainder (XX.X% of BOM)".

## 7. Labels and Leader Lines

One label per part, in two columns. Each label is a `<g class="xv-label" data-id="{same id}" tabindex="0">` with a leader, an anchor dot and three text lines:

| Line | Content | Style |
|---|---|---|
| 1 | `{n}. {Component}` | 13px bold navy |
| 2 | Supplier(s), or "Not identified" | 11px dark gray |
| 3 | `$145 est. · 22.3% of BOM` (add `· derived` where it applies), or *cost not sourced* | 12px; the dollar figure bold; unsourced in italic gray |

Layout rules, in this order:

1. **Anchor**: pick a point on the part in part-space and project it with the Section 3 formula (subtract any lift from screenY). Choose a point on the visible top face, toward the side the label will be on.
2. **Side**: anchor screenX below 480 goes left, otherwise right. Move a label to the other side only to balance the columns (aim for no more than 6 per side).
3. **Vertical slots**: sort each column's labels by anchor screenY. The first label's y is its anchor y; each later label's y is the larger of its anchor y and the previous label's y + 62. If the last label passes y = 620, pin it there and push the ones above it up to keep the 62px spacing. Sorting by anchor y is what stops leader lines crossing.
4. **Leader**: a three-point polyline, anchor → elbow → label edge: `points="{ax},{ay} {ex},{ly} {hx},{ly}"` with elbow x = 306 and label edge x = 276 on the left, 654 and 684 on the right. `stroke="#4A6FA5" stroke-width="1.2" fill="none"`.
5. **Anchor dot**: `<circle r="3" fill="#FFFFFF" stroke="#4A6FA5" stroke-width="1.5">` at the anchor. Do not put number badges on the parts: they cover small components.
6. **Text position**: left column `x="268" text-anchor="end"`, right column `x="692" text-anchor="start"`; the three lines at `ly − 8`, `ly + 7`, `ly + 22`.
7. Number the labels 1…n down the left column, then down the right. Use the same numbers in the component table's first column so the view and the table cross-reference in print.

If more than 12 parts need labels, label the 10-12 that matter (every costed component first, then the largest unsourced parts) and leave the rest unlabelled in the unsourced style.

## 8. Interaction, Accessibility and Print

The SVG markup is static and complete on its own. JavaScript only adds behaviour:

- **Hover or focus** on a part or its label adds a class to both (they share `data-id`), which the CSS turns into a gold outline (`#C5A55A`).
- **Click or Enter** opens the same component detail the component table opens. Give each part and label `data-detail="detail-c{n}"` and the script in SKILL.md Step 11 does the rest: it moves the component's static detail section into the overlay. Do not build a second overlay or construct content in script.
- The hover and click handlers are in that same script. Never `innerHTML`.
- The `<svg>` has `role="img"`, a `<title>` and a `<desc>`; every part has its own `<title>`.
- Print: nothing to do. The view is vector and static; overlays are hidden with `@media print`.

```css
.xv-part, .xv-label { cursor: pointer; outline: none; }
.xv-part.xv-on > use:not([href^="#d-"]) { stroke: #C5A55A; stroke-width: 2.5; stroke-dasharray: none; }
.xv-label.xv-on polyline, .xv-label.xv-on circle { stroke: #C5A55A; stroke-width: 2.2; }
```

## 9. Worked Example: Smartphone

Footprint 120 × 240, rx 16. E = 532. Layers: display F = 40, internals F = 250, enclosure F = 460.

**Silhouettes (part-space), reusable for any phone:**

```html
<defs>
  <rect id="s-slab" x="0" y="0" width="120" height="240" rx="16"/>                    <!-- display and enclosure -->
  <g id="d-display"><rect x="5" y="5" width="110" height="230" rx="12" fill="#FFFFFF" opacity=".14"/><rect x="45" y="11" width="30" height="8" rx="4" fill="#0F1830"/></g>
  <g id="d-encl"><rect x="6" y="6" width="108" height="228" rx="11" fill="#ADB5BD"/><rect x="10" y="10" width="46" height="46" rx="9" fill="#F1F3F5" stroke="#6C757D" stroke-width="1"/></g>
  <rect id="s-cam" x="8" y="8" width="50" height="50" rx="10"/>                        <!-- rear camera module -->
  <g id="d-cam"><circle cx="22" cy="22" r="9" fill="#343A40"/><circle cx="44" cy="22" r="9" fill="#343A40"/><circle cx="33" cy="43" r="9" fill="#343A40"/><circle cx="22" cy="22" r="4" fill="#6C757D"/><circle cx="44" cy="22" r="4" fill="#6C757D"/><circle cx="33" cy="43" r="4" fill="#6C757D"/></g>
  <path id="s-board" d="M62,6 H114 V152 H88 V62 H62 Z"/>                              <!-- L-shaped logic board -->
  <g id="d-board"><rect x="66" y="48" width="14" height="10" fill="#CED4DA" stroke="#6C757D" stroke-width=".8"/><rect x="92" y="140" width="18" height="8" fill="#CED4DA" stroke="#6C757D" stroke-width=".8"/></g>
  <rect id="s-ap"   x="68" y="10" width="40" height="36" rx="2"/>                      <!-- processor, on the board -->
  <rect id="s-dram" x="91" y="52" width="20" height="38" rx="1.5"/>                    <!-- memory chips, on the board -->
  <rect id="s-nand" x="91" y="96" width="20" height="38" rx="1.5"/>
  <rect id="s-batt" x="8" y="66" width="74" height="124" rx="8"/>
  <g id="d-batt"><rect x="14" y="72" width="62" height="112" rx="5" fill="none" stroke="#ADB5BD" stroke-width="1"/><path d="M36,128 h18 M45,119 v18" stroke="#ADB5BD" stroke-width="2" fill="none"/></g>
  <rect id="s-spk" x="8" y="198" width="50" height="34" rx="4"/>
  <g id="d-spk"><path d="M16,206 h34 M16,212 h34 M16,218 h34 M16,224 h34" stroke="#ADB5BD" stroke-width="1.5"/></g>
  <rect id="s-hap" x="64" y="198" width="48" height="34" rx="4"/>
</defs>
```

**Guides and ghost footprint:**

```html
<line x1="324.2" y1="160" x2="324.2" y2="580" stroke="#ADB5BD" stroke-width="1" stroke-dasharray="3 5"/>
<line x1="635.9" y1="100" x2="635.9" y2="520" stroke="#ADB5BD" stroke-width="1" stroke-dasharray="3 5"/>
<use href="#s-slab" transform="translate(0,8) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="none" stroke="#CED4DA" stroke-width="1" stroke-dasharray="4 4"/>
```

**Draw order:** enclosure → camera → board → processor → DRAM → NAND → battery → speaker → haptic engine → display.

**A costed, mounted part** (DRAM, 22.3% of BOM, thickness 3, lifted 3 onto the board):

```html
<g class="xv-part" data-id="dram" tabindex="0">
  <title>DRAM, 12GB LPDDR5X: $145 est., 22.3% of BOM</title>
  <use href="#s-dram" transform="translate(0,0) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#0F1830"/>
  <use href="#s-dram" transform="translate(0,-1) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#0F1830"/>
  <use href="#s-dram" transform="translate(0,-2) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#0F1830"/>
  <use href="#s-dram" transform="translate(0,-3) matrix(0.866,0.5,-0.866,0.5,532,250)" fill="#1B2A4A" stroke="#0F1830" stroke-width="1"/>
</g>
```

**An unsourced part** (battery, thickness 8): eight `<use>` copies at `translate(0,8)` … `translate(0,1)` with `fill="#CED4DA"`, then the top face with `fill="#F1F3F5" stroke="#6C757D" stroke-width="1" stroke-dasharray="4 3"`, then `<use href="#d-batt" …>`.

**Its label** (anchor at part-space (106, 66), lift 3 → screen (566.6, 333.0); right column, slot y = 370):

```html
<g class="xv-label" data-id="dram" tabindex="0">
  <polyline points="566.6,333.0 654,370 684,370" fill="none" stroke="#4A6FA5" stroke-width="1.2"/>
  <circle cx="566.6" cy="333.0" r="3" fill="#FFFFFF" stroke="#4A6FA5" stroke-width="1.5"/>
  <text x="692" y="362" text-anchor="start" font-size="13" font-weight="700" fill="#1B2A4A">8. DRAM, 12GB LPDDR5X</text>
  <text x="692" y="377" text-anchor="start" font-size="11" fill="#6C757D">Samsung, SK hynix, Micron</text>
  <text x="692" y="392" text-anchor="start" font-size="12" fill="#343A40"><tspan font-weight="700">$145 est.</tspan> · 22.3% of BOM</text>
</g>
```

**Anchors used** (part-space): display (100, 40) R; camera (20, 46) L; board (101, 144) R; processor (100, 22) R; DRAM (106, 66) R; NAND (106, 110) R; battery (40, 140) L; speaker (26, 215) L; haptic engine (84, 215) L; enclosure (22, 196) L.

With many coordinates to compute, generate the SVG with a short script (Python or JavaScript run locally) that applies the Section 3 formula and the Section 7 slot rule, and paste the resulting static markup into the report. If no script runner is available, compute the anchors by hand: there are only about ten.

## 10. User-Supplied Image Mode

When the user provides an image they have the rights to use:

- Place it in the centre band: `<image href="{path or data URI}" x="300" y="40" width="360" height="580" preserveAspectRatio="xMidYMid meet"/>`. Prefer embedding as a data URI so the report stays self-contained; if the file is large, reference the user's path and say the report depends on it.
- Replace the drawn parts with **numbered callout markers** on the image: `<circle r="9" fill="#FFFFFF" stroke="#1B2A4A" stroke-width="1.5">` with the label number in 11px bold navy. Place each by estimating the part's position in the image; if you cannot see the image well enough to place a marker confidently, omit that marker and keep the label.
- Keep the two label columns, leaders, colour legend (as small colour chips beside each label, since the image cannot be tinted), interactions and caption rules unchanged.
- Caption: "Image supplied by the user. Callout positions are approximate."

## 11. Part-Layout Templates by Product Type

Each template lists layers top to bottom, with the parts on each layer, a silhouette hint and relative part-space sizes. Map BOM components onto these parts; anything in the BOM without a matching part goes on the nearest board as a chip. Parts with no costed component are drawn in the unsourced style.

**Smartphone / tablet** — footprint 120 × 240 (tablet 180 × 240), rx 16
1. Display and cover glass: full slab, t 6
2. Internals: rear camera module (rounded square with 2-3 lens circles), L-shaped logic board with processor / memory / storage / modem chips, battery (large rounded rect), speaker, haptic engine; optionally front camera and sensors, wireless charging coil (ring)
3. Enclosure and frame: full slab with an inset tub and camera cut-out, t 12

**Laptop** — footprint 240 × 160, rx 8
1. Display panel and lid: slab, t 5
2. Keyboard and top case: slab with a grid of small key rects and a trackpad rect, t 6
3. Internals: logic board (wide rect) with processor, GPU, memory, SSD chips; battery (2-3 wide cells along the front edge); fans (circles in rounded squares); speakers (thin rects at the sides)
4. Bottom case: slab, t 8

**Electric vehicle** — footprint 110 × 260, rx 30 (plan view of the car)
1. Body and glass: car outline with windscreen and roof panels, t 14
2. Cabin electronics: infotainment and compute module (rect near the front), harness (thin lines), seats optional
3. Drivetrain: front and rear drive units (rounded rects with a motor circle on the axle lines), inverter and onboard charger (small rects), thermal system
4. Battery pack: large rounded rect between the axles with a grid of module rects, t 12; colour cells by share where cell cost is sourced
5. Chassis and wheels: frame outline with four wheel rects, t 8

**AI server / accelerator board** — footprint 260 × 140, rx 4
1. Heatsinks and cold plates: finned blocks (rect with parallel lines), t 16
2. Accelerators: 4-8 square GPU/ASIC packages in a row, each with surrounding HBM memory rects; colour each package and its memory separately
3. Mainboard: PCB slab with CPU sockets, DIMM rows (thin parallel rects), NICs/DPUs, power stages, t 4
4. Power supplies, fans and chassis: PSU blocks at the rear, fan row at the front (circles in squares), tray outline, t 12

For a single GPU card: cooler and shroud with fan circles; backplate; PCB with GPU package, memory chips around it, power stages along one edge, bracket.

**Game console** — footprint 200 × 160, rx 12
1. Top shell: slab, t 8
2. Cooling: fan (large circle in a square) and heatsink (finned block)
3. Mainboard: PCB with SoC, memory chips, SSD/storage; optical drive (square with a disc circle) and power supply (rect block) beside it
4. Bottom shell: slab, t 10
Add the controller as a separate small object to one side only if the BOM costs it.

**Generic fallback (any other product)** — footprint 180 × 180, rx 10
1. Outer cover or housing: slab
2. One layer per cost-ranked subassembly group, largest cost first, at most three layers: draw each subassembly as a rounded rect sized by its rough physical footprint, with one identifying detail (a circle for a motor, lens or fan; parallel lines for a heatsink or grille; a small rect grid for cells or keys; chip rects for electronics)
3. Base, chassis or tray: slab
State in the caption that the layout is generic.

## 12. Checks Before Saving

- Every costed component in the component table appears in the view, with the same cost and share to the decimal, and the same number.
- No part carries a cost or supplier that is absent from the table.
- Layers do not overlap on screen; no label overlaps another; no leader crosses another in the same column.
- Costed parts are large enough for their colour to be read, and no detail overlay hides the fill.
- The legend, the unallocated-remainder note and the "schematic, not to scale" caption are present.
- The view reads correctly with JavaScript disabled.
