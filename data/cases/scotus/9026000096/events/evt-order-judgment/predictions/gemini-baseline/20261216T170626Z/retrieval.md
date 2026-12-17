# Retrieval Log — `scotus/9026000096` (`evt-order-judgment`)

Mode: `forward` (`DECIDED_BEFORE` unset; `cutoff: 2026-12-17`). All queries complied with forward-mode and pre-decision rules. Every external call attempted during the run (including rate-limited, validation-error, and zero-match calls) is logged below.

## 1. Corpus CLI Queries (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --citation "587 U.S. 329" --citation "526 U.S. 172" --citation "551 U.S. 644" --citation "426 U.S. 148" --disposition granted --limit 15`
   - **Stderr / ranged reads**: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - **Result**: Returned 0 rows, with CLI note explaining that `--citation` matches a case's *own* parallel reporter citations (195 SCOTUS rows populated) rather than an outbound cited-authorities graph.
   - **Effect**: Directed precedent inspection to CourtListener MCP and structured corpus retrieval to `--court` / `--disposition` / `--era`.

2. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - **Stderr / ranged reads**: `ranged corpus reads: 40 GET(s), 10485760 byte(s)`
   - **Result**: Returned 15 recent 2020s/OT2026 granted SCOTUS rows (including target docket `26-96` showing `date_cert_granted: 2026-12-16`, `distribution_count: 2`, `salience_band: federal`, and 5 counsel-of-record amicus entries, alongside recent OT2026 grants).
   - **Effect**: Confirmed corpus metadata alignment with the provisioned December 16, 2026 snapshot alongside `metrics/statpack.md` and `metrics/statpack.json`.

*(Note: `uv run fedcourts query --help` and `uv run fedcourts paths --court "scotus" --docket "9026000096" --event "evt-order-judgment" --role predictor` were also run locally with zero ranged corpus reads.)*

## 2. CourtListener MCP Calls (`mcp__courtlistener__*`)

1. `mcp__courtlistener__search(type="o", court="scotus", case_name="Exxon Mobil Cimex", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", "judge"])`
   - **Result**: `count: 4`; located *Exxon Mobil Corp. v. Corporación Cimex, S.A. (Cuba)*, 146 S. Ct. 1909 (decided June 23, 2026; `cluster_id: 10878536`, lead opinion `11554350` by Justice Kavanaugh, dissent `11554351` by Justice Kagan joined by Justices Sotomayor and Jackson).
2. `mcp__courtlistener__search(type="o", court="scotus", case_name="Cowpasture River", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", "judge"])`
   - **Result**: `count: 5`; located *United States Forest Service v. Cowpasture River Preservation Ass'n*, 140 S. Ct. 1837 (June 15, 2020; `cluster_id: 4760996`, opinion `4541343` by Justice Thomas).
3. `mcp__courtlistener__search_document(opinion_id=[11554350, 11554351], query="repeal")`
   - **Result**: Throttled (`HTTP 429: Rate limit exceeded: 25/min. Expected available in 2 seconds.`) on both IDs.
4. `mcp__courtlistener__search_document(opinion_id=11554350, query="repeal")`
   - **Result**: Throttled (`HTTP 429: Rate limit exceeded: 25/min. Expected available in 3 seconds.`).
5. `mcp__courtlistener__read_document(opinion_id=11554350, chunk_index=0, chunk_size=8000, wait_for_previous=true)`
   - **Result**: Refused by MCP argument validator (`Additional properties are not allowed ('wait_for_previous' was unexpected)`).
6. `mcp__courtlistener__search_document(opinion_id=11554350, query="harmoniz")`
   - **Result**: `total_chars: 61226`, `match_count: 0`.
7. `mcp__courtlistener__search(type="o", court="scotus", q='"Indian" "treaty" "clear" abrogate', filed_after="2022-01-01", fields=["caseName", "dateFiled", "citation", "cluster_id", "judge"])`
   - **Result**: `count: 11`; returned *Haaland v. Brackeen* (599 U.S. 255, Barrett, J.), *Oklahoma v. Castro-Huerta* (597 U.S. 629, Kavanaugh, J.), and *Lac du Flambeau Band of Lake Superior Chippewa Indians v. Coughlin* (599 U.S. 382, Jackson, J.).
8. `mcp__courtlistener__search_document(opinion_id=11554350, query="reconcil")`
   - **Result**: `match_count: 2`; returned Part III of Justice Kavanaugh's majority opinion in *Exxon Mobil* rejecting respondents' `Carcieri v. Salazar` implied-repeal argument because the later statute contained express indications of standalone coverage.
9. `mcp__courtlistener__search(type="o", court="scotus", case_name="Arizona v. Navajo Nation", fields=["caseName", "dateFiled", "citation", "cluster_id", "judge", "opinions"])`
   - **Result**: `count: 4`; located *Arizona v. Navajo Nation*, 599 U.S. 555 (June 22, 2023; `cluster_id: 10049670`, Justice Kavanaugh for 5–4 majority).
10. `mcp__courtlistener__search(type="o", court="scotus", case_name="Becerra v. San Carlos Apache Tribe", fields=["caseName", "dateFiled", "citation", "cluster_id", "judge", "opinions"])`
    - **Result**: `count: 2`; located *Becerra v. San Carlos Apache Tribe*, 602 U.S. 222 (June 6, 2024; `cluster_id: 9511766`, opinion `9978379` by Chief Justice Roberts).
11. `mcp__courtlistener__search(type="o", court="scotus", case_name="Herrera v. Wyoming", fields=["caseName", "dateFiled", "citation", "cluster_id", "judge", "opinions"])`
    - **Result**: `count: 3`; located *Herrera v. Wyoming*, 587 U.S. 329 (May 20, 2019; `cluster_id: 4621280`, opinion `4398533` by Justice Sotomayor).
12. `mcp__courtlistener__search_document(opinion_id=11554351, query="repeal")`
    - **Result**: `total_chars: 29156`, `match_count: 0`.
13. `mcp__courtlistener__read_document(opinion_id=9978379, chunk_index=0, chunk_size=4000)`
    - **Result**: Read syllabus opening of *Becerra v. San Carlos Apache Tribe*.
14. `mcp__courtlistener__search(type="o", court="scotus", case_name="Lac du Flambeau Band v. Coughlin", fields=["caseName", "dateFiled", "citation", "cluster_id", "judge", "opinions"])`
    - **Result**: `count: 5`; confirmed *Lac du Flambeau Band of Lake Superior Chippewa Indians v. Coughlin*, 599 U.S. 382 (June 15, 2023; Justice Jackson for 8–1 Court, Justice Gorsuch dissenting).
15. `mcp__courtlistener__read_document(opinion_id=9978379, chunk_index=2, chunk_size=4000)`
    - **Result**: Read syllabus holdings (a)–(c) of *Becerra v. San Carlos Apache Tribe*.
16. `mcp__courtlistener__read_document(opinion_id=9978379, chunk_index=3, chunk_size=2000)`
    - **Result**: Read syllabus p. 3 of *Becerra v. San Carlos Apache Tribe*.
17. `mcp__courtlistener__read_document(opinion_id=9978379, chunk_index=4, chunk_size=2500)`
    - **Result**: Read syllabus p. 4 of *Becerra v. San Carlos Apache Tribe* confirming 5–4 vote lineup (Roberts, Sotomayor, Kagan, Gorsuch, Jackson vs. Kavanaugh, Thomas, Alito, Barrett).
18. `mcp__courtlistener__search(type="o", court="scotus", q='"alternative grounds" "remand" "judgment of the Court of Appeals is"', filed_after="2021-01-01", fields=["caseName", "dateFiled", "citation", "cluster_id", "snippet"])`
    - **Result**: `count: 0`.
19. `mcp__courtlistener__search(type="o", court="scotus", q='"did not reach" "judgment of the Court of Appeals"', filed_after="2021-01-01", num_results=15, fields=["caseName", "dateFiled", "citation", "cluster_id", "snippet"])`
    - **Result**: `count: 9`; returned *Chicago v. Fulton* (`4847590`), *Havana Docks Corp. v. Royal Caribbean Cruises* (`10862763`), *Johnson v. Arteaga-Martinez* (`6477115`), *Jones v. Hendrix* (`10049669`), *FCC v. Consumers' Research* (`10618553`), *UST v. John Q. Hammons* (`9567046`), and *United States v. Rahimi* (`10600058`).
20. `mcp__courtlistener__get_endpoint_item(endpoint_id="clusters", item_id=4847590, fields=["case_name", "disposition", "syllabus"])`
    - **Result**: *Chicago v. Fulton* — syllabus/disposition (`vacated and remanded` where alternative Bankruptcy Code subsections remained unaddressed).
21. `mcp__courtlistener__get_endpoint_item(endpoint_id="clusters", item_id=6477115, fields=["case_name", "disposition", "syllabus"])`
    - **Result**: *Johnson v. Arteaga-Martinez* — syllabus/disposition (`reversed and remanded` where unaddressed constitutional claims remained for remand).
22. `mcp__courtlistener__get_endpoint_item(endpoint_id="clusters", item_id=10618553, fields=["case_name", "disposition", "syllabus"])`
    - **Result**: *FCC v. Consumers' Research* — syllabus/disposition (`reversed and remanded`).
23. `mcp__courtlistener__get_endpoint_item(endpoint_id="clusters", item_id=10878536, fields=["case_name", "disposition", "syllabus"])`
    - **Result**: *Exxon Mobil Corp. v. Corporación Cimex, S.A. (Cuba)* — full syllabus and disposition (`"111 F.4th 12, reversed and remanded"`).

## 3. Open-Web Searches (`mcp__websearch__web_search`)

All 8 searches targeted the public legislative status of the FY2027 NDAA Blackrock Land Exchange / Simplot land-patent ratification provision cited in BIO p. 33 and Cert. Reply pp. 11–12:

1. `mcp__websearch__web_search(query='"Blackrock Land Exchange" OR "Simplot" "National Defense Authorization Act" 2027', max_results=6)`
   - **Result**: Returned coalition opposition letter to S. 4784 § 1091(b) and Dec 3–8, 2026 news reports (`Wisevoter`, `Yahoo News`, `Idaho Capital Sun`) confirming the FY2027 NDAA draft included language reaffirming BLM approval of the 713/719-acre Simplot land exchange.
2. `mcp__websearch__web_search(query='"Simplot" OR "Shoshone-Bannock" OR "land patent No. 11-2021-0002" NDAA December 2026', max_results=6)`
   - **Result**: Confirmed draft NDAA text (p. 914 of Senate text) would reaffirm and ratify Interior's issuance of `"land patent No. 11-2021-0002"`, and that Shoshone-Bannock leaders traveled to Washington, D.C. in early December 2026 to oppose it.
3. `mcp__websearch__web_search(query='"National Defense Authorization Act for Fiscal Year 2027" passed OR removed OR final December 2026', max_results=6)`
   - **Result**: Returned Dec 9, 2026 legislative status (`ndaa.ai`): FY2027 NDAA was not law; bicameral talks collapsed Dec 8, 2026, with House introducing `H.R. 11244` and SASC releasing separate negotiated text.
4. `mcp__websearch__web_search(query='"H.R. 11244" OR "FY27 NDAA" OR "FY2027 NDAA" "December 14" OR "December 15" OR "December 16" 2026', max_results=6)`
   - **Result**: Returned Dec 14, 2026 timeline: on Dec 10, 2026, the House defeated closed rule `H. Res. 1691` for `H.R. 11244` by **197–224** and Senate megabill cloture failed **45–50**; on Dec 14, 2026, House Rules reported a new closed rule for `H.R. 11244` by an 8–3 vote, with no floor vote yet.
5. `mcp__websearch__web_search(query='"11-2021-0002" OR "Blackrock" "H.R. 11244" OR "Wicker" NDAA 2026', max_results=6)`
   - **Result**: Confirmed Dec 13–14, 2026 status of `H.R. 11244` and SASC text (neither passed by either chamber).
6. `mcp__websearch__web_search(query='"H.R. 11244" House vote December 15 OR December 16 2026', max_results=6)`
   - **Result**: Returned Dec 11, 2026 roll-call breakdown of the 197–224 defeat of `H. Res. 1691` and Dec 14 Rules markup notice; no subsequent floor passage reported.
7. `mcp__websearch__web_search(query='"Simplot" OR "Shoshone-Bannock" NDAA removed OR dropped OR included "December" 2026', max_results=6)`
   - **Result**: Returned Dec 11, 2026 Shoshone-Bannock Tribes update confirming the Simplot land-swap rider had been inserted into page 3704 of `H.R. 11244` before the Dec 10 House rule defeat.
8. `mcp__websearch__web_search(query='"H.R. 11244" "December 15, 2026" OR "December 16, 2026" vote OR rule OR passed', max_results=6)`
   - **Result**: Confirmed no House or Senate passage of `H.R. 11244` or any FY2027 NDAA through December 16, 2026.
