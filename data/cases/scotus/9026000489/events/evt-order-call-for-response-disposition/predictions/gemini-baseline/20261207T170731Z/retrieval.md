# Retrieval Log — No. 26-489 (`20261207T170731Z`)

Mode: `forward` (`record/context.json` `mode: "forward"`, `snapshot_date: "2026-11-24"`, `cutoff: "2026-11-25"`). All calls beyond the provisioned workspace inputs are logged below, including failed/empty lookups.

## 1. Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000489" --event "evt-order-call-for-response-disposition" --role predictor`
   - Stderr transfer line: none (`paths` command).
   - Result: Confirmed `case_id: scotus/9026000489`, `corpus: corpus/corpus.db`, and event path.
2. `uv run fedcourts query --help` (invoked twice to inspect full option list)
   - Stderr transfer line: none (`--help`).
   - Result: Displayed query filter flags.
3. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Stderr transfer line: `ranged corpus reads: 46 GET(s), 11993088 byte(s)`
   - Result: Returned 15 recent OT2025/OT2026 SCOTUS cert grants showing typical distribution counts, amicus counts, and salience scores among granted petitions.
4. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 15`
   - Stderr transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 15 recent SCOTUS GVR dispositions (mostly criminal/federal-respondent holds resolved at 1–2 distributions).
5. `uv run fedcourts query --court scotus --citation "596 U.S. 61" --citation "590 U.S. 371"`
   - Stderr transfer line: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: Returned 0 rows along with CLI note explaining that the corpus `citations` column holds only a case's own parallel citations across 195 SCOTUS rows rather than a citing-cases graph.
6. `uv run fedcourts query --court scotus --docket-number 26-489`
   - Stderr transfer line: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned the live-polled corpus row for `scotus/9026000489` (`last_live_polled: "2026-12-07"`), confirming `disposition: null`, `distribution_count: 1`, `distributed_for_conference: "2026-12-04"`, `cvsg_date: null`, and only the two named parties (`Geoffrey Anderson, et al.` and `City of Alanta, Georgia`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="99 F.4th 840", fields=["caseName", "court", "dateFiled", "citation", "cluster_id", "opinions", "snippet"])`
   - Result: Returned 1 match — *Norton Outdoor Advert., Inc. v. Village of St. Bernard, Ohio*, 99 F.4th 840 (6th Cir. Apr. 19, 2024) (`cluster_id: 9495192`, `opinion_id: 11635927`), lead snippet by Judge Karen Nelson Moore.
2. `mcp_courtlistener_search(type="o", citation="101 F.4th 266", fields=["caseName", "court", "dateFiled", "citation", "cluster_id", "opinions", "snippet"])`
   - Result: Returned 1 match — *Camp Hill Borough Republican Association v. Borough of Camp Hill*, 101 F.4th 266 (3d Cir. May 9, 2024) (`cluster_id: 9500798`, `opinion_id: 11558453`), lead snippet by Judge Stephanos Bibas.
3. `mcp_courtlistener_search(type="o", q=""Norton Outdoor Advertising" OR "Camp Hill Borough Republican"", num_results=15, fields=["caseName", "court", "dateFiled", "citation", "cluster_id", "snippet"])`
   - Result: Returned 27 total matches (15 shown), surfacing the remand opinion *Norton Outdoor Advertising, Inc. v. Village of St. Bernard*, 772 F. Supp. 3d 885 (S.D. Ohio Mar. 24, 2025), and the Sixth Circuit's subsequent second-appeal opinion *Norton Outdoor Advertising, Inc. v. Village of St. Bernard, Ohio* (*Norton II*), 168 F.4th 897 (6th Cir. Mar. 4, 2026) (`cluster_id: 10803791`).
4. `mcp_courtlistener_read_document(opinion_id=11635927, chunk_index=[0, 1, 2], chunk_size=8000)`
   - Result: Returned `{"error": "No text is available for this document."}` (`html_with_citations` not populated on `020lead` record).
5. `mcp_courtlistener_read_document(opinion_id=11558453, chunk_index=[0, 1, 2], chunk_size=8000)`
   - Result: Returned `{"error": "No text is available for this document."}`.
6. `mcp_courtlistener_call_endpoint(endpoint_id="opinions", query={"cluster": 10803791, "fields": ["id", "type", "author"]})`
   - Result: Returned two opinion records for *Norton II*: `11629875` (`020lead`) and `11270521` (`010combined`).
7. `mcp_courtlistener_call_endpoint(endpoint_id="opinions", query={"cluster": 9495192, "fields": ["id", "type", "author"]})`
   - Result: Returned two opinion records for *Norton I*: `11635927` (`020lead`) and `9961805` (`010combined`).
8. `mcp_courtlistener_call_endpoint(endpoint_id="opinions", query={"cluster": 9500798, "fields": ["id", "type", "author"]})`
   - Result: Returned two opinion records for *Camp Hill*: `11558453` (`020lead`) and `9967411` (`010combined`).
9. `mcp_courtlistener_read_document(opinion_id=11270521, chunk_index=[0, 1], chunk_size=8000)`
   - Result: Returned `{"error": "No text is available for this document."}`.
10. `mcp_courtlistener_search(type="o", q=""Multimedia Technologies" "City of Atlanta"", num_results=10, fields=["caseName", "court", "dateFiled", "citation", "cluster_id"])`
    - Result: Returned 6 matches, confirming the published reporter citation for the decision below (*Geoffrey Anderson v. City of Atlanta, Georgia*, 172 F.4th 1286 (11th Cir. Apr. 15, 2026), `cluster_id: 10843465`) plus 5 older unrelated Georgia Court of Appeals cases.
11. `mcp_courtlistener_read_document(opinion_id=9961805, chunk_index=[0, 1, 2], chunk_size=8000)`
    - Result: Returned `{"error": "No text is available for this document."}`.
12. `mcp_courtlistener_read_document(opinion_id=9967411, chunk_index=[0, 1], chunk_size=8000)`
    - Result: Returned `{"error": "No text is available for this document."}`.
13. `mcp_courtlistener_read_document(opinion_id=11629875, chunk_index=[0, 1, 2], chunk_size=8000)`
    - Result: Returned `{"error": "No text is available for this document."}`.

## 3. Web Search MCP (`websearch`) and Direct `supremecourt.gov` (`web_fetch`) Lookups

1. `mcp_websearch_web_search(query=""26-489" "City of Atlanta" site:supremecourt.gov", max_results=5)`
   - Result: Returned 5 unrelated older `supremecourt.gov` PDFs matching `489` or `City of Atlanta` (`18-511`, `18-489`, etc.).
2. `mcp_websearch_web_search(query=""Norton Outdoor Advertising" OR "Borough of Camp Hill" certiorari supremecourt.gov", max_results=5)`
   - Result: Returned Petitioners' own `26A72` extension application (July 10, 2026) and `26-489` cert petition on `supremecourt.gov`; confirmed neither *Norton* nor *Camp Hill* generated a Supreme Court cert grant or pending companion petition.
3. `mcp_websearch_web_search(query=""Docket for 26-489" OR "26-489.html" site:supremecourt.gov", max_results=5)`
   - Result: Returned unrelated older `supremecourt.gov` PDFs citing `489 U.S. 288`.
4. `web_fetch(url="https://www.supremecourt.gov/docket/docketfiles/html/public/26-489.html")`
   - Result: Returned static HTML docket header metadata and initial entries through October 8, 2026 (full proceedings table on `supremecourt.gov` is hydrated from the JSON feed).
5. `web_fetch(url="https://www.supremecourt.gov/RSS/Cases/JSON/26-489.json")`
   - Result: Returned the live Supreme Court JSON docket (`sJsonCreationDate: "11/24/2026"`), showing all 6 proceedings entries ending with `Nov 24 2026: Response Requested. (Due December 24, 2026)` and confirming no extension motion, BIO, amicus brief, or disposition had been entered between November 24 and December 7, 2026.
6. `mcp_websearch_web_search(query=""Camp Hill Borough Republican" "101 F.4th 266" "Reagan" OR "Austin"", max_results=5)`
   - Result: Returned snippets of the `26-489` petition and commentary summarizing *Camp Hill*, 101 F.4th 266.
7. `mcp_websearch_web_search(query=""Norton Outdoor" "99 F.4th 840" "public service" OR "Reagan"", max_results=5)`
   - Result: Returned the Sixth Circuit's official opinion PDF (`USCOURTS-ca6-25-03265-0.pdf`) and summary of *Norton II*, 168 F.4th 897 (6th Cir. Mar. 4, 2026), confirming that on remand the Sixth Circuit rejected strict scrutiny for the off-premises billboard ordinance as a whole, severed the public-service exemption, upheld the off-premises billboard restriction under *City of Austin* intermediate scrutiny, and awarded Norton zero relief.
8. `mcp_websearch_web_search(query=""101 F.4th 266" "Camp Hill" "Holiday" OR "Personal Expression" OR "Temporary"", max_results=5)`
   - Result: Returned the Third Circuit's official opinion PDF (`231746p.pdf`) and Justia opinion text for *Camp Hill*, 101 F.4th 266, confirming *Camp Hill* involved residential lawn signs where `"Personal Expression Signs"` disfavored noncommercial speech relative to commercial temporary lawn signs.
9. `mcp_websearch_web_search(query=""Sineneng-Smith" "forfeited" "sua sponte" "abuse of discretion" certiorari", max_results=5)`
   - Result: Returned reporting and academic analysis of *United States v. Sineneng-Smith*, 590 U.S. 371 (2020), and appellate party-presentation doctrine.
10. `mcp_websearch_web_search(query=""Sineneng-Smith" OR "Reagan National Advertising" "granted" site:supremecourt.gov 2025 OR 2026", max_results=5)`
    - Result: Returned only the historical *City of Austin* (`20-1029`) and *Sineneng-Smith* (`19-67`) filings and opinions, confirming no pending OT2025/OT2026 Supreme Court merits case presents either issue.
