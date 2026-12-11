# Retrieval Log

Mode: `forward` (`record/context.json`). Below is every lookup attempted beyond the provisioned inputs (`record/`, `event.yaml`, `metrics/statpack.md`, and `schemas/`).

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000681" --event "evt-petition-disposition" --role predictor`
   - Result: Resolved `case_id` (`scotus/9026000681`), `corpus` (`corpus/corpus.db`), and `event` path (`data/cases/scotus/9026000681/events/evt-petition-disposition/event.yaml`). No ranged corpus reads.
2. `uv run fedcourts query --help`
   - Result: Printed structured filter options for `fedcourts query`. No ranged corpus reads.
3. `uv run fedcourts query --court scotus --disposition gvr --limit 15`
   - Stderr / read stats: `ranged corpus reads: 33 GET(s), 8650752 byte(s)`
   - Result: Returned 15 recent OT2026 SCOTUS GVR dispositions (e.g., *Shante Maurice Anthony v. United States*, No. 26-5378; *Jamie Hackney v. United States*, No. 26-5401) for GVR timing and distribution-count context.
4. `uv run fedcourts query --court scotus --era 2020s --limit 15`
   - Stderr / read stats: `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
   - Result: Returned 15 recent 2020s SCOTUS dispositions as general docket priors.
5. `uv run fedcourts query --court scotus --docket-number 26A292`
   - Stderr / read stats: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Result: Returned 1 row (`scotus/9526000292`, *John Doe v. Securities and Exchange Commission*, No. 26A292), confirming the linked extension application was granted on 2026-09-03 (`application_kind: "extension"`).
6. `uv run fedcourts query --court scotus --attorney "Stephen M. Kohn" --limit 10`
   - Result: CLI usage error (`No such option: --attorney`; `fedcourts query` accepts `--court`, `--docket-number`, `--topic`, `--judge`, `--citation`, `--disposition`, `--era`, `--decided-before`). No ranged corpus reads.
7. `uv run fedcourts query --court scotus --disposition granted --limit 10`
   - Stderr / read stats: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from local/cached range)
   - Result: Returned 10 recent OT2026 SCOTUS cert grants (e.g., *James P. Abrams v. United States*, No. 25-1236, granted after 3 distributions with multiple amici) for comparison against single-distribution zero-amicus petitions.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search` (`type="o"`, `citation="113 F.4th 943"`)
   - Result: 1 match — *Pacific Gas and Electric Company v. FERC*, 113 F.4th 943 (D.C. Cir. Aug. 23, 2024) (`cluster_id: 10054985`, `opinion_id: 11637969`, `11637970`), confirming Judge Rao's opinion and Judge Pan's concurrence cited at Pet. 12.
2. `mcp_courtlistener_search` (`type="o"`, `citation="989 F.3d 4"`)
   - Result: 24 matches; top match — *Kimberly Springsteen-Abbott v. SEC*, 989 F.3d 4 (D.C. Cir. Feb. 26, 2021) (`cluster_id: 4859498`, `opinion_id: 11547230`), cited by the D.C. Circuit on statutory exhaustion under 15 U.S.C. § 78y(c)(1).
3. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Carr v. Saul"`)
   - Result: 5 matches, including *Willie Earl Carr v. Andrew M. Saul*, 141 S. Ct. 1352 / 593 U.S. 83 (2021) (`cluster_id: 11390955`, `opinion_id: 12066173`), distinguishing statutory administrative issue-exhaustion mandates from judicial exhaustion doctrines.
4. `mcp_courtlistener_search_document` (`opinion_id=[11637969, 11637970, 11547230]`, `query="Loper"`)
   - Result: `"No text is available for this document."` on all three opinion IDs in CourtListener's opinion-text store.
5. `mcp_courtlistener_search_document` (`opinion_id=[11637969, 11547230]`, `query="exhaust"`)
   - Result: `"No text is available for this document."` on both opinion IDs.
6. `mcp_courtlistener_search` (`type="o"`, `court="cadc"`, `case_name="Pacific Gas"`, `filed_after="2024-08-01"`)
   - Result: 1 match (`cluster_id: 10054985`, confirming no duplicate cluster with full text).
7. `mcp_courtlistener_search` (`type="o"`, `court="cadc"`, `case_name="Springsteen-Abbott"`)
   - Result: 1 match (`cluster_id: 4859498`, confirming no duplicate cluster with full text).
8. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_after="2024-07-01"`, `q=""Loper Bright" "remanded""`)
   - Result: 33 matches — July 2024–early 2025 GVR orders vacating pre-*Loper Bright* appellate judgments in light of *Loper Bright* (e.g., *Solis-Flores v. Garland*, 144 S. Ct. 2709; *United Natural Foods, Inc. v. NLRB*, 144 S. Ct. 2708).
9. `mcp_courtlistener_search` (`type="o"`, `court="cadc"`, `q=""78y(c)(1)" "reasonable ground""`)
   - Result: 11 matches, including *Springsteen-Abbott v. SEC*, 989 F.3d 4 (2021), *John Doe v. SEC (PUBLIC REISSUED OPINION)*, 176 F.4th 32 (D.C. Cir. May 1, 2026) (`cluster_id: 10863247`), and earlier D.C. Circuit § 78y(c)(1) exhaustion precedents (including `opinion_id: 777540`).
10. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_after="2024-10-01"`, `q=""in light of Loper Bright""`)
    - Result: `0` matches — confirming no ongoing wave of *Loper Bright* GVR orders after the initial backlog of pre-*Loper Bright* decisions cleared.
11. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `filed_after="2024-10-01"`, `q=""Loper Bright" (denied OR dissenting OR statement)"`)
    - Result: 34 matches — merits opinions and separate writings referencing *Loper Bright* (e.g., *Seven County Infrastructure Coalition v. Eagle County*, 605 U.S. 168 (2025)).
12. `mcp_courtlistener_search_document` (`opinion_id=[777540, 421804]`, `query="reasonable ground"`)
    - Result: 3 matches in `opinion_id: 777540` discussing Section 25(c)(1), 15 U.S.C. § 78y(c)(1), *Blount v. SEC*, 61 F.3d 938 (D.C. Cir. 1995), *Sims v. Apfel*, and *Marine Mammal Conservancy v. Dep't of Agriculture*, 134 F.3d 409 (D.C. Cir. 1998).

## 3. Open-Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search` (`query=""113 F.4th 943" "Loper Bright""`, `max_results=5`)
   - Result: Returned law-review excerpts discussing *PG&E v. FERC*, 113 F.4th 943, 947–51 (D.C. Cir. 2024), and its post-*Loper Bright* statutory-review analysis.
2. `mcp_websearch_web_search` (`query=""113 F.4th 943" ("exhaust" OR "rehearing" OR "forfeit" OR "preserved")"`, `max_results=5`)
   - Result: Returned subsequent D.C. Circuit opinions citing *PG&E v. FERC*, 113 F.4th 943, 947, 951 (D.C. Cir. 2024), on APA review and preservation of challenges before FERC.
3. `mcp_websearch_web_search` (`query=""113 F.4th" "ultimate consumer" "Loper Bright""`, `max_results=5`)
   - Result: Returned law-review analysis comparing *PG&E v. FERC*, 113 F.4th 943 (D.C. Cir. 2024), and *U.S. Sugar Corp. v. EPA*, 113 F.4th 984, 991 (D.C. Cir. 2024), confirming that in those post-*Loper Bright* D.C. Circuit cases petitioners had challenged the agency's statutory interpretation below (framed pre-*Loper Bright* under *Chevron* Step One) rather than omitting the statutory objection before the agency.
