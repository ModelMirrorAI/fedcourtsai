# Retrieval Log

All external lookups were limited to general Supreme Court precedents and corpus priors predating the cell cutoff (`2026-12-01`). No lookup targeted this case (`scotus/73274866`, No. `25-183`, *Crowther v. Board of Regents*), any post-cutoff source, or any external forecast.

## 1. Local / Ranged Corpus Queries (`fedcourts query`)

1. **CLI help inspection (no network transfer):**
   - Command: `uv run fedcourts query --help`
   - Result: Inspected supported filter flags (`--court`, `--disposition`, `--era`, `--citation`, `--judge`, `--limit`).

2. **Corpus citation lookup:**
   - Command: `uv run fedcourts query --court scotus --citation "544 U.S. 167" --citation "596 U.S. 212" --citation "532 U.S. 275" --limit 5`
   - Transfer stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned, with CLI note explaining that only 195 SCOTUS corpus rows populate parallel reporter citations and recommending CourtListener MCP for known case citations and `--court` / `--disposition` / `--era` for corpus priors.

3. **Corpus 2020s granted priors lookup:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - Transfer stderr: `ranged corpus reads: 32 GET(s), 8257536 byte(s)`
   - Result: Returned 5 recent 2020s granted SCOTUS docket rows from the corpus (`scotus/73272488`, plus four additional recent granted petitions) for structural/corpus-prior context.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search` — *Medina v. Planned Parenthood South Atlantic*:**
   - Arguments: `type="o"`, `court="scotus"`, `q=""Medina" "Planned Parenthood""`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"]`
   - Result: 14 total matches (5 returned), including *Medina v. Planned Parenthood South Atlantic*, 606 U.S. 357, 145 S. Ct. 2219 (filed `2025-06-26`, `cluster_id: 10617643`, combined opinion `id: 11084231`, split opinions under `cluster_id: 11226528` confirming 6–3 vote: Gorsuch majority, Thomas concurrence, Jackson joined by Sotomayor and Kagan dissenting).

2. **`mcp_courtlistener_search` — *FS Credit Opportunities Corp. v. Saba Capital Master Fund, Ltd.*:**
   - Arguments: `type="o"`, `court="scotus"`, `q=""FS Credit Opportunities" "Saba Capital""`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"]`
   - Result: 6 total matches (5 returned), including *FS Credit Opportunities Corp. v. Saba Capital Master Fund, Ltd.*, 146 S. Ct. 1546 (filed `2026-06-11`, `cluster_id: 10873664`, confirming 6–3 vote: Barrett opinion of the Court `id: 11811631`, Kagan dissent, and Jackson dissent joined by Sotomayor and by Kagan as to Parts I and II).

3. **`mcp_courtlistener_search` — *Cisco Systems, Inc. v. Doe I*:**
   - Arguments: `type="o"`, `court="scotus"`, `q=""Cisco Systems" "Doe" "Alien Tort""`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"]`
   - Result: 2 matches, *Cisco Systems, Inc. v. Doe I*, 146 S. Ct. 1882 (filed `2026-06-23`, `cluster_id: 11076267` and `11011891`, confirming Barrett opinion of the Court on Alien Tort Statute implied causes of action, Jackson joined by Kagan concurring in judgment in part and dissenting in part, and Sotomayor dissenting on ATS).

4. **`mcp_courtlistener_search` — *Landor v. Louisiana Department of Corrections and Public Safety*:**
   - Arguments: `type="o"`, `court="scotus"`, `q=""Landor" "Louisiana Department of Corrections""`, `filed_before="2026-12-01"`, `num_results=5`, `fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"]`
   - Result: 4 matches, including *Damon Landor v. Louisiana Department of Corrections and Public Safety*, 146 S. Ct. 1931 (filed `2026-06-23`, `cluster_id: 11077461`, confirming 6–3 vote: Gorsuch opinion of the Court on Spending Clause notice, Jackson joined by Sotomayor and Kagan dissenting).

5. **`mcp_courtlistener_read_document` — `opinion_id: 11811631` (*FS Credit* split lead-opinion stub):**
   - Arguments: `opinion_id=11811631`, `chunk_index=0`
   - Result: Error returned (`"No text is available for this document."`; search snippet already supplied lead-opinion opening and authorship).

6. **`mcp_courtlistener_search_document` — `opinion_id: 11811087` (*Medina* split opinion stub):**
   - Arguments: `opinion_id=11811087`, `query="Cannon"`
   - Result: Error returned (`"No text is available for this document."`).

7. **`mcp_courtlistener_search_document` — `opinion_id: 11084231` (*Medina* combined slip opinion):**
   - Arguments: `opinion_id=11084231`, `query="Cannon"`
   - Result: Returned 8 matches across 188,389 characters, confirming Justice Gorsuch's footnote 1 discussion of *Cannon v. University of Chicago*, 441 U.S. 677 (1979), and the Court's shift away from *Cannon*'s implied-right-of-action methodology.

## 3. Open-Web Searches

None attempted (`google_web_search` and `web_fetch` were not invoked).
