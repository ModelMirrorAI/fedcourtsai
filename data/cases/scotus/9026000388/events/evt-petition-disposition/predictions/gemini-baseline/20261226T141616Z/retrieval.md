# Retrieval Log

All lookups beyond the provisioned case record (`data/cases/scotus/9026000388/record/`, `event.yaml`, schemas, and `metrics/statpack.md`) are recorded below, including failed CLI flag attempts. No queries were made for this case's own Supreme Court disposition or forecasts of it, and no web searches were run.

## Corpus queries (`uv run fedcourts query`)

1. `uv run fedcourts query --stage cert --moment distribution --before 2026-12-27 --topic "Indian" --limit 25`
   - Result: Failed (exit code 2, `No such option: --stage`); printed `fedcourts query` flag usage summary, no corpus read performed.
2. `uv run fedcourts query --stage cert --moment distribution --before 2026-12-27 --counsel "Gershengorn" --limit 25`
   - Result: Failed (exit code 2, `No such option: --stage`); printed `fedcourts query` flag usage summary, no corpus read performed.
3. `uv run fedcourts query --stage cert --moment distribution --before 2026-12-27 --band baseline --amicus-min 1 --amicus-max 1 --rates --limit 15`
   - Result: Failed (exit code 2, `No such option: --stage`); printed `fedcourts query` flag usage summary, no corpus read performed.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 36 GET(s), 9437184 byte(s)`
   - Result: Returned 10 recent 2020s granted SCOTUS cert dockets (`26-96`, `26-452`, `26-148`, `25-1037`, `25-944`, `25-1153`, `25-1228`, `25-1340`, `25-777`, `25-1135`), showing current Solicitor General counsel patterns and an OT2026 Indian-law grant (*Department of the Interior v. Shoshone-Bannock Tribes*, No. `26-96`).
5. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Nation" --limit 10`
   - Stderr: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
   - Result: Returned 10 resolved SCOTUS merits cases with "Nation" in the caption (including *Cherokee Nation v. Brackeen*, No. `21-378`, with Ian Heath Gershengorn as petitioner's counsel; *Becerra v. San Carlos Apache Tribe*, No. `23-253`; *Arizona v. Navajo Nation*, No. `21-1484`; and *Lac du Flambeau Band of Lake Superior Chippewa Indians v. Coughlin*, No. `22-227`).

## CourtListener MCP calls

1. `mcp_courtlistener_search` (`type="o"`, `court="ca10"`, `case_name="Nahno-Lopez v. Houser"`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"]`, `num_results=5`)
   - Result: `query_id="d7d8f39b"`, `count=2`; located *Nahno-Lopez v. Houser*, 625 F.3d 1279 (10th Cir. 2010) (`opinion_id=179008`).
2. `mcp_courtlistener_search` (`type="o"`, `court="ca10"`, `case_name="Davilla v. Enable Midstream Partners"`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"]`, `num_results=5`)
   - Result: `query_id="f9f138ca"`, `count=1`; located *Davilla v. Enable Midstream Partners L.P.*, 913 F.3d 959 (10th Cir. 2019) (`opinion_id=4357831`).
3. `mcp_courtlistener_search` (`type="o"`, `court="ca9"`, `case_name="Pinkham v. Lewiston Orchards Irrigation"`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"]`, `num_results=5`)
   - Result: `query_id="38e2fcc4"`, `count=1`; located *Pinkham v. Lewiston Orchards Irrigation District*, 862 F.2d 184 (9th Cir. 1988) (`opinion_id=514835`).
4. `mcp_courtlistener_search` (`type="r"`, `court=["ca8", "ndd"]`, `case_name="Tesoro High Plains Pipeline"`, `fields=["caseName", "docketNumber", "dateFiled", "court_id", "docket_id"]`, `num_results=10`)
   - Result: `query_id="81f5db30"`, `count=5`; located RECAP docket for parallel litigation *Tesoro High Plains Pipeline Company, LLC v. United States of America*, No. `1:21-cv-00090` (D.N.D.) (`docket_id=59852290`), and *Hall v. Tesoro High Plains Pipeline Company, LLC*, No. `1:26-cv-00169` (D.N.D.) (`docket_id=73378789`).
5. `mcp_courtlistener_read_document` (`opinion_id=179008`, `chunk_index=0`, `chunk_size=12000`)
   - Result: Read chunk 0 of 3 (`29,061` chars) of *Nahno-Lopez v. Houser*, 625 F.3d 1279 (10th Cir. 2010).
6. `mcp_courtlistener_read_document` (`opinion_id=4357831`, `chunk_index=0`, `chunk_size=12000`)
   - Result: Read chunk 0 of 12 (`132,135` chars) of *Davilla v. Enable Midstream Partners L.P.*, 913 F.3d 959 (10th Cir. 2019).
7. `mcp_courtlistener_read_document` (`opinion_id=514835`, `chunk_index=0`, `chunk_size=15000`)
   - Result: Read chunk 0 of 3 (`41,880` chars) of *Pinkham v. Lewiston Orchards Irrigation District*, 862 F.2d 184 (9th Cir. 1988).
8. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=15`, `query={"docket": 59852290, "order_by": "-entry_number", "fields": ["entry_number", "date_filed", "description"]}`)
   - Result: `query_id="1c2c55a6"`, `count=139`; returned unnumbered 2021–2022 text docket entries first.
9. `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `case_name="Tesoro High Plains Pipeline"`, `fields=["caseName", "docketNumber", "dateFiled", "cluster_id", "opinions"]`, `num_results=5`)
   - Result: `query_id="4a1a023e"`, `count=0`.
10. `mcp_courtlistener_search_document` (`opinion_id=4357831`, `query="Nahno-Lopez"`, `snippet_size=1000`)
    - Result: Found `23` matches (`20` shown) in *Davilla*, including `913 F.3d at 965 & n.2`.
11. `mcp_courtlistener_read_document` (`opinion_id=179008`, `chunk_index=1`, `chunk_size=12000`)
    - Result: Read chunk 1 of 3 of *Nahno-Lopez*, verifying the Tenth Circuit's construction of the plaintiffs' surviving counts at `625 F.3d at 1282` and affirmance of summary judgment for defendants on consent.
12. `mcp_courtlistener_read_document` (`opinion_id=514835`, `chunk_index=1`, `chunk_size=15000`)
    - Result: Read chunk 1 of 3 of *Pinkham*, verifying `862 F.2d at 188–89 & n.4` (expressly approving the Eighth Circuit's *Kishell* decision).
13. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=15`, `query={"docket": 59852290, "order_by": "-date_filed", "fields": ["entry_number", "date_filed", "description"]}`)
    - Result: `query_id="1cf2a57d"`, `count=139`; returned latest entries through June 17–18, 2026 (entries 94–98), confirming active remand status-conference proceedings in *Tesoro High Plains Pipeline Co., LLC v. United States*.
14. `mcp_courtlistener_read_document` (`opinion_id=4357831`, `chunk_index=2`, `chunk_size=12000`)
    - Result: Read chunk 2 of 12 of *Davilla*, verifying the full context around `913 F.3d at 965 & n.2`.
15. `mcp_courtlistener_search` (`type="o"`, `court="ca9"`, `case_name="Shoshone-Bannock Tribes"`, `fields=["caseName", "docketNumber", "dateFiled", "snippet"]`, `num_results=5`)
    - Result: `query_id="2f7ec7f5"`, `count=19` (with warning that `snippet` is nested under `opinions`, not top-level); identified Ninth Circuit docket `23-35543`.
16. `mcp_courtlistener_search` (`type="o"`, `court="ca9"`, `case_name="Shoshone-Bannock Tribes"`, `docket_number="23-35543"`, `fields=["caseName", "dateFiled", "opinions"]`, `num_results=3`)
    - Result: `query_id="71e52f26"`, `count=2`; confirmed *Shoshone-Bannock Tribes v. USDOI* (granted at SCOTUS No. `26-96`) concerns a BLM FLPMA / 1900 land-cession land exchange and does not overlap with individual allottee trespass claims.
17. `mcp_courtlistener_search` (`type="o"`, `citation="470 U.S. 226"`, `fields=["caseName", "citation", "cluster_id", "opinions"]`, `num_results=3`)
    - Result: `query_id="4ce936bf"`, `count=7`; located *County of Oneida v. Oneida Indian Nation* (*Oneida II*), 470 U.S. 226 (1985) (`opinion_id=111362`).
18. `mcp_courtlistener_search` (`type="o"`, `citation="390 U.S. 365"`, `fields=["caseName", "citation", "cluster_id", "opinions"]`, `num_results=3`)
    - Result: `query_id="205e4215"`, `count=1`; located *Poafpybitty v. Skelly Oil Co.*, 390 U.S. 365 (1968) (`opinion_id=107635`).
19. `mcp_courtlistener_search` (`type="o"`, `citation="816 F.2d 1273"`, `fields=["caseName", "citation", "cluster_id", "opinions"]`, `num_results=3`)
    - Result: `query_id="98e501c8"`, `count=1`; located *United States ex rel. Kishell v. Turtle Mountain Housing Authority*, 816 F.2d 1273 (8th Cir. 1987) (`opinion_id=487195`).
20. `mcp_courtlistener_read_document` (`opinion_id=111362`, `chunk_index=1`, `chunk_size=14000`)
    - Result: Read chunk 1 of 11 (`145,196` chars) of *Oneida II*, 470 U.S. at 234–40.
21. `mcp_courtlistener_read_document` (`opinion_id=107635`, `chunk_index=0`, `chunk_size=22000`)
    - Result: Read chunk 0 of 2 (`29,783` chars) of *Poafpybitty*, 390 U.S. at 366–76.
22. `mcp_courtlistener_read_document` (`opinion_id=487195`, `chunk_index=0`, `chunk_size=15000`)
    - Result: Read chunk 0 of 2 (`20,234` chars) of *Kishell*, 816 F.2d at 1274–76.

## Web searches

None performed.
