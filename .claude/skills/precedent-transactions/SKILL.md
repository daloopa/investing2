---
name: precedent-transactions
description: "Precedent M&A transactions analysis: comparable deals, deal multiples, premiums and the acquisition value they imply. Use when asked for precedent deals or transaction comps for a company or sector. Don't use for public trading multiples (comps), accretion/dilution of a specific deal (merger-model), or a list of potential acquirers (buyer-universe)."
argument-hint: TICKER
---

Build a precedent transactions analysis for the company specified by the user: $ARGUMENTS

**Before starting, read `../data-access.md` (tools, citations, source rules, reuse), `../design-system.md` (formatting, charts, final checks), `../valuation-conventions.md` (every valuation definition used below) and `../metrics-definitions.md` (pull windows, EBITDA, reading filings).**

This method answers one question: what have acquirers actually paid for businesses like this one? Its values are **control values**: they include a takeover premium and are not comparable with trading-based methods without saying so. `../valuation-conventions.md` ("Conventions") defines the share count, EV bridge, multiples, unaffected price and deal defaults; this skill applies them.

## 1. Setup and Sector Gate
Run the standard company setup (`../data-access.md` Section 1.2). Note the reporting currency, the industry and sub-sector, and LTM revenue and EBITDA scale (to size comparable deals).

Apply the sector gate (Conventions §1) and state the outcome:
- **Banks, insurers and balance-sheet financials:** deal multiples are price ÷ tangible book and price ÷ LTM earnings on the equity purchase price. No EV multiples. Every later step that says EV/Sales or EV/EBITDA uses these two instead.
- **Loss-making with revenue:** EV/Sales only; EV/EBITDA is NM.
- **Pre-revenue:** stop. Deal multiples on revenue or earnings do not apply.

## 2. Subject Company Financials
**Pull window: the latest 4 quarters** (LTM), after checking cash flow items for year-to-date reporting (`../metrics-definitions.md` Section 2).

- LTM revenue, operating income, D&A, and **calculated EBITDA** (`../metrics-definitions.md`)
- Company-reported **Adjusted EBITDA**, if the company reports one, as a separate row. It is needed only to match deals whose multiples are quoted on an adjusted basis (Step 5).
- The EV bridge items (Conventions §3) and share-count inputs (Conventions §2) at the latest quarter-end
- Latest close (`../data-access.md` Section 1.7), diluted market cap, EV, and current trading EV/Sales and EV/EBITDA (Conventions §4)

The current trading multiples are the reference point: the gap between them and the deal multiples is the control premium the market is not paying today.

## 3. Identify Comparable Transactions
Find 8-15 **completed** transactions from the last 7-10 years whose targets are comparable: same industry and sub-sector, similar business model, and revenue within roughly 0.5x-4x of the subject's. Rumored and pending deals are excluded.

Where to look, in order:
1. **Daloopa documents** for the subject and for the peer set (read the peer set from a fresh `/comps` sidecar, otherwise build it per Conventions §9): the business combinations note and 8-Ks of companies that were acquirers, and the merger proxy or tender documents of targets Daloopa still carries. Read sections per `../metrics-definitions.md` Section 7.
2. **Primary filings outside Daloopa**: merger proxies, tender offer documents and 8-Ks, or the equivalent regulator's filings for non-US targets.
3. **Acquirer and target press releases.**
4. **Tier-1 press**, to identify deals and to fill terms.

All web research follows `../data-access.md` Sections 2.5 and 8.6. Search for named deals and named acquirers, not generic "comparable transactions" queries.

For each transaction capture: announcement date, closing date, acquirer, target, offer price per share, consideration mix (cash, stock, or both), and the source of each figure.

## 4. Deal Value, Target Financials and Premium
**Equity value and EV are recorded separately and reconciled.** For each deal:
- `Equity purchase price = offer price per share × target diluted shares at the offer price` (Conventions §2).
- `Transaction EV` = equity purchase price run through the Conventions §3 bridge, using the target's last balance sheet before announcement.
- When a source gives only a headline "transaction value", determine whether it is an equity value or an enterprise value by reconciling it to the target's net debt. Record which it is. A deal whose headline figure cannot be classified is listed but excluded from the EV statistics, with the reason.

**Target financials are LTM only**: the four quarters ending at the last quarter-end before announcement.
1. If the target is in Daloopa (`discover_companies`, then series for those four calendar quarters), compute LTM revenue and calculated EBITDA from it, cited.
2. If not, take LTM figures from the merger proxy, the target's last filings before the deal, or the press release.
3. A deal with only fiscal-year figures available is listed, marked "FY, not LTM", and excluded from the statistics.

**Tag each deal's EBITDA definition**: "calculated (operating income + D&A)" or "adjusted (per {source})". Never fill one from the other.

**Premium paid** (public targets): offer price against the unaffected price as defined in Conventions §5, with the unaffected date stated. Use prices disclosed in the deal documents where given. If using `get_stock_prices` for a target in Daloopa, pull a range from about 35 days before announcement and observe the as-traded caveats in Conventions §5. If no price is available, use the premium stated in the proxy or press release, cited. Otherwise leave the premium blank for that deal.

## 5. Deal Multiples and Statistics
For each deal with a classified EV and LTM figures: EV/Sales and EV/EBITDA, with the NM rules of Conventions §4.

**Statistics use one EBITDA definition, matched to the metric they will be applied to** (Conventions §4):
- *Primary set:* deals with calculated EBITDA. Its statistics are applied to the subject's calculated EBITDA.
- *Adjusted set:* deals available only on adjusted EBITDA. Its statistics are shown separately and applied only to the subject's own Adjusted EBITDA, if it reports one. If it does not, the adjusted set is shown for context and not used to imply value.
- EV/Sales needs no such split.

Report the median, the 25th and 75th percentiles and `n` for each multiple and for the premium. With fewer than 5 observations show min-max; with fewer than 3, say the statistic is not meaningful and do not imply value from it.

Note which deals had unusual dynamics (contested auction, distressed seller, strategic scarcity) and whether multiples have trended over the period.

## 6. The Subject's Own Acquisition History
List deals where the subject was the acquirer, from its business combinations notes and 8-Ks: date, target, deal value if disclosed, consideration, and the stated rationale in one sentence. Note any later impairment of acquired goodwill.

## 7. Implied Valuation
**From deal multiples.** Apply the 25th percentile, median and 75th percentile of each usable multiple to the subject's matching LTM metric; convert implied EV to a share price through the Conventions §3 bridge in reverse and the Conventions §2 share count at the implied price. Compare each with the latest close and express the gap as the implied takeout premium.

**From premiums paid.** `Latest close × (1 + premium)` at the 25th percentile, median and 75th percentile of premiums paid. This assumes today's price is an unaffected price: say so, and say if deal speculation is already in the stock. If fewer than 3 premiums were sourced, show the Conventions §10 default control premium instead, labelled "default assumption".

If the two reads differ widely, explain why (the stock already trades above deal multiples, or far below).

Keep the context in view:
- These are control values. A public investor realizes them only if a transaction happens.
- A market value well below the implied range signals takeout optionality, not necessarily undervaluation.

## 8. Deal Environment
Three to five bullets, each sourced: whether sector deal activity is rising or falling (from the dates of the deals found), whether strategic or financial buyers are paying the higher multiples, regulatory obstacles evident in recent deals, and a short judgment on whether the subject is a plausible target.

Who could buy the company and what they could afford belongs to `/buyer-universe`, sponsor affordability to `/lbo`, and a specific pairing to `/merger-model`. If a fresh sidecar from one of them exists, cite its conclusion in one line and link the report.

**Expert calls (optional):** per `../data-access.md` Sections 1.8 and 8.4, for views on consolidation, the company's strategic value to competitors, and how past deals in the sector were integrated.

## 9. Save Report and Sidecar
Write `reports/{TICKER}_precedent_transactions.html` from `../report-template.html` as described in `../design-system.md`. The page is static: no scripts, no pop-ups, palette colors only. Each deal row carries numbered footnote links to a Sources section at the end of the report.

Report outline:
1. Title "{Company} ({TICKER}) — Precedent Transactions Analysis", meta line, bottom-line block. The call states what acquirers have paid implies against today's price; the bullets are the median deal multiple against the current trading multiple, the implied price range against the latest close, and how many deals are truly comparable and how recent.
2. **Subject overview:** LTM revenue, calculated EBITDA and Adjusted EBITDA if reported; price, market cap, each bridge item, EV, and current trading multiples.
3. **Selected transactions** (`class="wide"`): announcement date, acquirer, target, equity value, EV and its classification, LTM revenue, LTM EBITDA with its definition tag, EV/Sales, EV/EBITDA, premium, consideration (as text). Then statistic rows for the primary set, the adjusted set if any, and a row for the subject's current trading multiples. Excluded deals are listed below the table with the reason. **Chart 1:** horizontal bars of EV/EBITDA per deal (EV/Sales if EBITDA is mostly unavailable), in date order, with lines at the deal median and at the subject's current multiple.
4. **Implied valuation:** per multiple and for the premium read, the low, base and high input, the subject metric, implied EV, implied equity value, implied price and the gap to the current price. **Chart 2:** range bars (720 × 200) of implied price per method with a current-price line.
5. **The subject's acquisition history**, **deal environment**, expert views if available.
6. **Sources:** numbered list, one entry per deal with its documents.
7. **Next steps**, chosen from the findings: `/buyer-universe`, `/lbo`, `/merger-model`, `/football-field`.

Write the sidecar `reports/{TICKER}_precedent_transactions.json` per Conventions §12. `methods` has one entry per value read ("Precedent transactions — EV/EBITDA", "— EV/Sales", "— premiums paid") with low, base and high per share, `n`, the `ebitda_definition`, and `"basis": "control"`.

Run the Final Checks in `../design-system.md` before saving. For this skill also confirm: each deal's equity value and EV reconcile through its bridge; every multiple recomputes from the figures shown; each statistic uses a single EBITDA definition and is applied to the matching subject metric; statistics exclude NM, non-LTM and unclassified deals and report `n`; every deal has a traceable source; each implied price foots through the reverse bridge.

Tell the user where the report and sidecar were saved. Highlight what precedent deals imply about takeout value, how that compares with the current price, how many deals the conclusion rests on, and whether the deal environment supports a transaction.
