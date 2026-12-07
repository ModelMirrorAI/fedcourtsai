# Retrieval Log

Mode: `forward` (`cutoff: null`, `snapshot_date: 2026-12-07`). No searches were run for third-party forecasts of this case, and no outcome or post-snapshot docket disposition exists (response requested due December 24, 2026).

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --citation "596 U.S. 61" --limit 5`
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (CLI noted that only 195 SCOTUS rows carry reporter citations in the `citations` column, which stores a row's own parallel cites).
2. `uv run fedcourts query --court scotus --citation "590 U.S. 371" --limit 5`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows returned (same `citations` column population note).
3. `uv run fedcourts query --court scotus --era roberts --disposition granted --limit 10`
   - Transfer line: none (CLI usage error: `Unknown era 'roberts'; an era is one decade token`). Re-issued below with `--era 2020s`.
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Result: 10 resolved/granted 2020s SCOTUS cert rows returned (e.g., `25-1236` *James P. Abrams v. United States*, granted `2026-12-04` with `distribution_count: 3`), inspected for docket trajectory and distribution-count structure.
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5` (run twice, second time piped to `head -c 300` to confirm transfer line)
   - Transfer line (confirming run): `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 5 resolved/denied 2020s SCOTUS cert rows returned (e.g., `The GEO Group, Inc.`), inspected for prior structure.
6. `uv run fedcourts query --court scotus --docket-number 25-767`
   - Transfer line: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Result: 1 row returned (`scotus/73279923`, *Daren K. Margolin, Director of the Executive Office for Immigration Review v. National Association of Immigration Judges*, No. 25-767, `disposition: "granted"`, `merits_decided: "2026-05-26"`, `merits_judgment: "reversed"`, `distribution_count: 4`), confirming the OT2025 cert-order summary reversal trajectory on a *Sineneng-Smith* party-presentation petition.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="174 F.4th 1318", fields=[...])`
   - `query_id`: `ecaacb2e` — 0 results (the petition cites `174 F.4th 1318`, whereas CourtListener indexes the opinion at `172 F.4th 1286`).
2. `mcp_courtlistener_search(type="o", q=""174 F.4th 1318" OR ("Anderson v. City of Atlanta" AND "City of Austin")", num_results=10, fields=[...])`
   - `query_id`: `0a27da66` — 1 result: *Geoffrey Anderson v. City of Atlanta, Georgia*, `172 F.4th 1286` (`ca11`, filed `2026-04-15`, `citeCount: 0`).
3. `mcp_courtlistener_search(type="o", q=""City of Austin" "Reagan National" ("on-premises" OR "off-premises") "Reed"", filed_after="2022-04-21", num_results=15, fields=[...])`
   - `query_id`: `641c79aa` — 16 total matches (15 returned), including *City of Austin v. Reagan National Advertising of Austin, LLC*, `596 U.S. 61` (2022); *Reagan National Advertising v. City of Austin*, `64 F.4th 287` (5th Cir. 2023); *Norton Outdoor Advert., Inc. v. Village of St. Bernard, Ohio*, `99 F.4th 840` (6th Cir. 2024); *Adams Outdoor Advertising LP v. City of Madison*, `56 F.4th 1111` (7th Cir. 2023); *GEFT Outdoor, LLC v. City of Westfield*, `39 F.4th 821` (7th Cir. 2022); and *Dennis Scott v. City of Daytona Beach, Florida* (`ca11`, `2026-06-25`).
4. `mcp_courtlistener_search(type="o", citation="99 F.4th 840", fields=[...])`
   - `query_id`: `4c91b591` — 1 result: *Norton Outdoor Advert., Inc. v. Village of St. Bernard, Ohio*, `99 F.4th 840` (`ca6`, `2024-04-19`, `cluster_id: 9495192`, `opinion_id: 11635927`).
5. `mcp_courtlistener_search(type="o", q=""Sineneng-Smith" "sua sponte" ("waived" OR "stipulated" OR "conceded")", filed_after="2020-05-07", num_results=10, fields=[...])`
   - `query_id`: `be14c534` — 116 total matches (10 returned), including *United States v. Campbell*, `26 F.4th 860` (11th Cir. 2022) (en banc), and *Margolin v. NAIJ* (`scotus`, `2026-05-26`).
6. `mcp_courtlistener_search_document(opinion_id=11635927, query="City of Austin", snippet_size=400)`
   - Returned error: `"No text is available for this document."`
7. `mcp_courtlistener_search(type="o", court="scotus", case_name="Margolin v. NAIJ", fields=[...])`
   - `query_id`: `41167ace` — 1 result: *Margolin v. NAIJ*, No. 25-767, `608 U.S. ____` (`2026-05-26`, `cluster_id: 10864190`, `opinion_id: 11331634`).
8. `mcp_courtlistener_search(type="o", case_name="Village of St. Bernard v. Norton Outdoor", fields=[...])`
   - `query_id`: `1d5c1d1a` — 3 results (District Court `772 F. Supp. 3d 885` and Sixth Circuit `99 F.4th 840` and `168 F.4th 897`; no SCOTUS cert opinion/order).
9. `mcp_courtlistener_search(type="o", q=""Norton Outdoor" "St. Bernard"", fields=[...])`
   - `query_id`: `f31d1aad` — 11 results, surfacing *Norton Outdoor Advertising, Inc. v. Village of St. Bernard, Ohio*, `168 F.4th 897` (6th Cir. Mar. 4, 2026), and *Summit Locations, LLC v. Bd. of Trs., Bath Twp., Ohio* (6th Cir. Sept. 4, 2026).
10. `mcp_courtlistener_read_document(opinion_id=11331634)`
    - Read full text (`19,430` chars) of *Margolin v. NAIJ*, `608 U.S. ____` (May 26, 2026) (per curiam summary reversal of the Fourth Circuit under *Sineneng-Smith* and *Clark v. Sweeney*, with concurrence by Justice Thomas joined by Justice Barrett).
11. `mcp_courtlistener_search(type="o", citation="168 F.4th 897", fields=[...])`
    - `query_id`: `a27c8760` — 1 result: *Norton Outdoor Advertising, Inc. v. Village of St. Bernard, Ohio*, `168 F.4th 897` (`ca6`, `2026-03-04`, `opinion_id: 11629875`, snippet only).
12. `mcp_courtlistener_search(type="o", court="ca6", case_name="Summit Locations", fields=[...])`
    - `query_id`: `fd8ab918` — 1 result: *Summit Locations, LLC v. Bd. of Trs., Bath Twp., Ohio* (`ca6`, `2026-09-04`, `opinion_id: 11434974`).
13. `mcp_courtlistener_search_document(opinion_id=11434974, query="Norton", snippet_size=450)`
    - 6 matches (`56,175` total chars), confirming the Sixth Circuit applies *Norton Outdoor*, `99 F.4th at 846`, to hold that billboard plaintiffs lack Article III standing to challenge unrelated permit exemptions that did not cause their injury.
14. `mcp_courtlistener_search_document(opinion_id=11434974, query="City of Austin", snippet_size=450)`
    - 0 matches.
15. `mcp_courtlistener_search(type="o", court="scotus", case_name="Clark v. Sweeney", fields=[...])`
    - `query_id`: `03fae113` — 1 result: *Clark v. Sweeney*, `607 U.S. 7`, `146 S. Ct. 410` (`2025-11-24`, per curiam summary reversal on party presentation).
16. `mcp_courtlistener_search(type="o", court="ca11", case_name="Dennis Scott v. City of Daytona Beach", fields=[...])`
    - `query_id`: `a333be4c` — 1 result: *Dennis Scott v. City of Daytona Beach, Florida* (`ca11`, `2026-06-25`, `opinion_id: 11348069`).
17. `mcp_courtlistener_search_document(opinion_id=11348069, query="Anderson", snippet_size=300)`
    - 0 matches.
18. `mcp_courtlistener_search_document(opinion_id=11348069, query="City of Austin", snippet_size=300)`
    - 17 matches (`122,041` total chars), showing Eleventh Circuit post-*City of Austin* discussion of solicitation/content-neutrality doctrine without citing *Anderson*.

## 3. Open-Web Searches

None attempted.
