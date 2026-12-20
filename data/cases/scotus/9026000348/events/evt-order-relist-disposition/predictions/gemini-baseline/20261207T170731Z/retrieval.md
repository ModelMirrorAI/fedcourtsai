# Retrieval Log

All lookups performed beyond the provisioned files in `data/cases/scotus/9026000348/record/` and `event.yaml` are listed below in chronological order. No queries were issued for the outcome or external forecasts of `scotus/9026000348`.

## 1. Corpus CLI (`fedcourts`)

1. **`uv run fedcourts paths --court "scotus" --docket "9026000348" --event "evt-order-relist-disposition" --role predictor`** (run alongside `uv run fedcourts query --help` and a second `--help` check for full option text)
   - Stderr: none (`ranged corpus reads`: none).
   - Result: resolved `case_id = scotus/9026000348`, `corpus = corpus/corpus.db`, and `event = data/cases/scotus/9026000348/events/evt-order-relist-disposition/event.yaml`.

2. **`uv run fedcourts query --court scotus --docket-number 26-304`**
   - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: returned 1 row — `scotus/9026000304`, *United States v. Devonte Devon Jackson, et al.* (docketed `2026-09-08`, originating court `ca9`, Nos. `25-6214` et al., `disposition: null`, `distribution_count: 2`, `distributed_for_conference: "2026-12-11"`, `last_live_polled: "2026-12-07"`), confirming that the Solicitor General's lead FVRA petition was relisted on the exact same schedule as No. 26-348.

3. **`uv run fedcourts query --court scotus --citation "580 U.S. 288"`**
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)` and coverage `note:` explaining that `citations` holds parallel reporter citations on 195 SCOTUS rows rather than a citing-cases graph.
   - Result: 0 rows returned.

4. **`uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10`**
   - Stderr: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Result: returned 10 recent 2020s SCOTUS GVR priors (including OT 2026 GVRs from the December 4, 2026 Conference issued on December 7, 2026, such as `scotus/9026005378` *Anthony v. United States* and `scotus/9026005401` *Hackney v. United States*).

5. **`uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`**
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: returned 10 recent 2020s SCOTUS plenary grant priors (including `scotus/73272488`, *Abrams v. United States*, No. `25-1236`, granted `2026-12-04` at `distribution_count: 3`).

6. **`uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 10`**
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: returned 10 recent 2020s SCOTUS cert denial priors (including `scotus/73279966`, *The GEO Group, Inc. v. Nwauzor*, No. `25-828`, denied `2026-12-07` after CVSG and `distribution_count: 4`).

7. **`uv run fedcourts open-events --limit 25`**
   - Stderr / Error: exit code 2 (`No such option: --limit`).

8. **`uv run fedcourts open-events --help && uv run fedcourts open-events --court scotus`**
   - Stderr / Error: printed CLI usage showing `open-events` requires `--docket` or `--docket-number` alongside `--court`.

9. **`uv run fedcourts open-events --court scotus --docket-number 26-304`**
   - Stderr: `note: docket number 26-304 -> scotus/9026000304`
   - Result: listed unresolved events on companion petition `26-304` (`evt-order-relist-disposition`, `evt-petition-arrival-disposition`, `evt-petition-disposition`).

## 2. CourtListener MCP Server

1. **`mcp_courtlistener_search`** (`type="o"`, `q='"Federal Vacancies Reform Act" "3345(a)(1)"'`, `filed_after="2025-01-01"`, `num_results=15`, `fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "absolute_url"]`)
   - Result (`query_id: cb514867`, `count: 10`): returned recent appellate and OLC decisions on § 3345(a)(1), including *United States v. Julien Giraud, Jr.*, 160 F.4th 390 (3d Cir. Dec. 1, 2025, `cluster_id: 10745263`), *United States v. Salazar Del Real* (9th Cir. Aug. 17, 2026, `cluster_id: 10951924`), *In Re Grand Jury Subpoenas to the Office of the New York State Attorney General* (2d Cir. Aug. 21, 2026, `cluster_id: 10954424`), an OLC opinion (Sept. 4, 2026, `cluster_id: 10967481`), and *United States v. Tran* (9th Cir. Nov. 25, 2026, `cluster_id: 11072583`).

2. **`mcp_courtlistener_search`** (`type="o"`, `citation="580 U.S. 288"`, `fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "judge"]`)
   - Result (`query_id: d9d37e78`, `count: 3`): located *Nat'l Labor Relations Bd. v. SW Gen., Inc.*, 580 U.S. 288 (2017-03-21, `cluster_id: 4376985`, Roberts, C.J.).

3. **`mcp_courtlistener_search`** (`type="o"`, `court="ca9"`, `q='"Chattah" "3345"'`, `filed_after="2026-08-01"`, `fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "judge"]`)
   - Result (`query_id: 7c843311`, `count: 2`): confirmed `cluster_id: 10951924` (*United States v. Salazar Del Real*, No. 25-6475, decided Aug. 17, 2026) is the Ninth Circuit consolidated opinion underlying *United States v. Jackson*, No. 26-304.

4. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="opinions"`, `query={"cluster": 10951924, "fields": ["id", "type", "author_str"]}`)
   - Result (`query_id: 1cabed07`): returned `opinion_id: 11419516` (`010combined`).

5. **`mcp_courtlistener_read_document`** (`opinion_id=11419516`, `chunk_index=0`, `chunk_size=8000`)
   - Result: read the caption and opening of the Ninth Circuit's consolidated opinion in *United States v. Jackson* / *Salazar Del Real* / *Enriquez* (Nos. 25-6214, 25-6470, 25-6223, 25-6475, 25-6224, 24-6465, filed Aug. 17, 2026; panel of Judges Sidney R. Thomas, Eric D. Miller, and District Judge Stanley Blumenfeld, Jr., opinion by Judge Miller).

6. **`mcp_courtlistener_get_endpoint_item`** (`endpoint_id="clusters"`, `item_id=10745263`, `fields=["case_name", "date_filed", "judges", "syllabus"]`)
   - Result: confirmed Third Circuit panel in *United States v. Julien Giraud, Jr.* (2025-12-01) was Judges Fisher, Restrepo, and Smith.

7. **`mcp_courtlistener_get_endpoint_item`** (`endpoint_id="clusters"`, `item_id=4376985`, `fields=["case_name", "date_filed", "judges", "syllabus"]`)
   - Result: confirmed authorship metadata for *Nat'l Labor Relations Bd. v. SW Gen., Inc.* (Chief Justice John G. Roberts).

## 3. Web Lookups

1. **`web_fetch`** (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-304.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-348.html`)
   - Result: retrieved static docket HTML for companion lead petition No. 26-304 (*United States v. Devonte Devon Jackson, et al.*, docketed Sept. 8, 2026; BIO filed Nov. 2, 2026 by Federal Public Defender Jeremy Baron) and No. 26-348, confirming caption, counsel, and pre-conference filing dates. No open-web search (`web_search`) calls were issued.
