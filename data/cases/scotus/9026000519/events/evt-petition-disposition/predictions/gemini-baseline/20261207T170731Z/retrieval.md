# Retrieval Log

All lookups beyond the provisioned case inputs (`data/cases/scotus/9026000519/`) and committed repository artifacts (`metrics/statpack.md`, `metrics/statpack.json`, `schemas/*.json`):

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --citation "582 U.S. 98" --limit 5`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned, with CLI note that only 195 SCOTUS rows populate the `citations` column (parallel own-cites only).
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Result: 10 recent 2020s SCOTUS cert grants (including `scotus/73272488`, *James P. Abrams v. United States*, No. 25-1236, granted 2026-12-04 after `distribution_count: 3`), used as structural priors on distribution counts and repeat-counsel cert grants.
3. `uv run fedcourts query --court scotus --attorney "Stuart Banner" --limit 15` (chained in shell with `--party` flags before execution halted on first error)
   - Stderr: CLI usage error (`No such option: --attorney`; `fedcourts query` supports `--court`, `--docket-number`, `--topic`, `--judge`, `--citation`, `--disposition`, `--era`, `--decided-after`, `--decided-before`). No corpus reads performed.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca6", case_name="Doe v. Burlew", num_results=5, fields=["caseName","citation","dateFiled","docketNumber","cluster_id","opinions"])`
   - Result: 1 match — *John Doe v. John Burlew*, 165 F.4th 525 (6th Cir. Jan. 26, 2026), No. 24-5743 (`cluster_id: 10779559`, `opinion_id: 11571510`), authored by Judge Murphy; snippet highlighted the post-*Moody v. NetChoice* burden on litigants pursuing solely facial First Amendment claims against sex-offender social-media laws.
2. `mcp_courtlistener_search(type="o", court="ca6", case_name="Does v. Whitmer", num_results=5, fields=["caseName","citation","dateFiled","docketNumber","cluster_id","opinions"])`
   - Result: 1 match — *John Does 1-5 v. Gretchen Whitmer*, 69 F.4th 300 (6th Cir. May 30, 2023), No. 22-1925 (an earlier § 1983 damages appeal, distinct from No. 25-1414).
3. `mcp_courtlistener_search(type="o", court="ca2", case_name="Cornelio v. Connecticut", num_results=5, fields=["caseName","citation","dateFiled","docketNumber","cluster_id","opinions"])`
   - Result: Failed with transient MCP error (`fetch failed`).
4. `mcp_courtlistener_read_document(opinion_id=11571510, chunk_index=[0, 1], chunk_size=8000)`
   - Result: Error `"No text is available for this document."` for *John Doe v. John Burlew*.
5. `mcp_courtlistener_search(type="o", case_name="Cornelio v. Connecticut", num_results=5, fields=["caseName","citation","dateFiled","docketNumber","court_id","cluster_id","opinions"])`
   - Result: 3 matches — *Cornelio v. Connecticut*, 691 F. Supp. 3d 529 (D. Conn. Sept. 14, 2023) (`cluster_id: 9632553`, summary-judgment invalidation on remand); *Cornelio v. Connecticut*, 32 F.4th 160 (2d Cir. Apr. 26, 2022) (`cluster_id: 6462793`, Judge Menashi opinion reversing Rule 12(b)(6) dismissal); and the 2020 D. Conn. dismissal. Confirmed no subsequent Second Circuit reversal after the 2023 remand decision.
6. `mcp_courtlistener_search(type="o", court="ca6", docket_number="25-1414", num_results=5, fields=["caseName","citation","dateFiled","docketNumber","cluster_id","opinions"])`
   - Result: 1 match — *John Doe A v. Gretchen Whitmer*, No. 25-1414 (6th Cir. Nov. 13, 2026) (`cluster_id: 11061127`, `opinion_id: 11528927`), resolving the Sixth Circuit appeal listed as pending in the October 14, 2026 cert petition.
7. `mcp_courtlistener_search_document(opinion_id=11528927, query="identifier", snippet_size=400)`
   - Result: 5 snippets (`total_chars: 104498`) discussing SORNA/SORA statutory background in *John Doe A v. Whitmer*.
8. `mcp_courtlistener_search_document(opinion_id=11528927, query="First Amendment", snippet_size=400)`
   - Result: 0 matches in *John Doe A v. Whitmer*.
9. `mcp_courtlistener_read_document(opinion_id=11528927, chunk_index=3, chunk_size=8000)`
   - Result: Procedural history of *John Doe A v. Whitmer* (slip op. pp. 8–10), confirming which counts were litigated on appeal and verifying that Michigan did not appeal the district court's First Amendment invalidation of Michigan's internet-identifier reporting requirement.

## 3. Web Searches (`websearch` MCP Server)

1. `mcp_websearch_web_search(query=""Doe v. Burlew" "165 F.4th 525"", max_results=5)`
   - Result: Returned snippets of the October 8, 2026 W.D. Ky. remand opinion (*Doe v. Burlew*, Civil Action No. 4:24-CV-00045-GNS) summarizing the Sixth Circuit's holding in *Burlew*, 165 F.4th at 529, 532–33, vacating the preliminary injunction because the plaintiff brought only a facial First Amendment challenge under *Moody v. NetChoice*.
2. `mcp_websearch_web_search(query=""Does v. Whitmer" "25-1414" OR "online identifier" "Sixth Circuit"", max_results=5)`
   - Result: Identified the Sixth Circuit's November 13, 2026 published decision in *John Doe A v. Gretchen Whitmer*, Nos. 25-1413/1414 (`26a0303p.06`).
3. `mcp_websearch_web_search(query=""26a0303p.06" OR ("25-1414" "Whitmer" "First Amendment" OR "internet" OR "identifiers")", max_results=5)`
   - Result: Returned caption and preliminary stay procedural snippets from the Sixth Circuit's November 13, 2026 slip opinion `26a0303p-06.pdf`, prompting the CourtListener full-text lookup of `opinion_id=11528927` above.
