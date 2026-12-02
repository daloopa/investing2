# Supply Chain Dashboard: Data Assembly

Reference for the `/supply-chain` skill. Read it at SKILL.md Step 6, after research and before writing HTML. Assemble everything into one JSON object, save it to `reports/{TICKER}_supply_chain.json`, and build the page from it with a script. The page sections in `document-structure.md` map one-to-one onto these fields.

Every reported figure is stored as `{"value": ..., "id": ...}` so its citation survives to the page. Every estimate is stored as `{"value": ..., "basis": "est.", "method": "...", "source": "..."}`. A fact that could not be established is the string `"not disclosed"`, never a guess.

```
target
  name, ticker, company_id, description
  reporting_currency, fiscal_year_end, latest_calendar_quarter, latest_fiscal_label
  price {value, date}
  ltm {revenue, cost_of_revenue, gross_profit}          each {value, id-list of the four quarters}
  inventory {latest, days, days_year_ago}               if reported

suppliers[]                                             tier 1, at most 5 covered plus any named-only
  name, ticker, company_id | null, covered (true/false)
  supplies                                              specific products or services
  relationship_source                                   citation for the relationship itself
  importance                                            "high" | "med" | "low", with the reason
  share_of_target_cogs                                  disclosed | estimate | "not disclosed"
  share_of_own_revenue_from_target                      disclosed | estimate | "not disclosed"
  sourcing                                              "single" | "dual" | "multi" | "not disclosed", with source
  geography                                             where the supply is produced, if sourced
  -- covered companies only --
  reporting_currency, unit
  ltm {revenue, gross_margin}
  quarters[8] {period_label, revenue, gross_profit, net_income, gross_margin_calc}
  inventory {quarters[8] {total, days_calc, rm, wip, fg}}   rm/wip/fg only if disclosed
  tier2_names[]                                         its own suppliers, names and source only

customers[]                                             at most 5 covered plus any named-only
  name, ticker, company_id | null, covered
  buys                                                  what the target supplies to it
  relationship_source
  importance
  share_of_target_revenue                               disclosed | estimate | "not disclosed"
  input_criticality, switching_cost                     each "high" | "med" | "low" with a basis
  alternatives[]                                        named alternative suppliers, with source
  -- covered companies only: the same financial and inventory block as suppliers --
  end_market_names[]                                    who it sells to, names only

upstream_matrix[], downstream_matrix[]                  one row per covered company (document-structure Sections 9, 10)
concentration_findings[]                                {finding, evidence, citation, why_it_matters}
expert_calls {returned, read_in_full, views[]}          if available
sources[], gaps[]                                       what was not opened, not covered, not found
```

Checks to assert in the script before building the page:
- Each LTM figure equals the sum of its four quarters; each gross margin recomputes from revenue and gross profit.
- No covered company is missing `reporting_currency`. An estimate that crosses currencies carries the exchange rate and its date in `method`.
- No supplier's disclosed share of target COGS, and no customer's disclosed share of target revenue, exceeds 100%. Estimated COGS shares are not summed.
- Every company marked `covered` has a detail section, and every `detail` id referenced by a card or a map node exists.
