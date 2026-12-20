# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; `record/context.json` `"mode": "forward"`, `"snapshot_date": "2026-12-07"`). No web searches were performed and no third-party forecasts were consulted.

## Corpus CLI Calls (`uv run fedcourts ...`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000199" --event "evt-order-relist-disposition" --role predictor` and `uv run fedcourts query --help`
   - Transfer line: none (local path resolution and CLI `--help`).
   - Returned: resolved case/corpus/event paths and structured filter options for `fedcourts query`.

2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 44 GET(s), 11468800 byte(s)`
   - Returned: 10 recent 2020s SCOTUS granted petitions (including OT2026 grants Nos. 25-1236, 26-239, 26-12, 26-204, 25-944, 25-1408, and 25-1103), used to check empirical distribution counts at grant for federal and private petitioners.

3. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: 10 recent 2020s SCOTUS GVR dispositions.

4. `uv run fedcourts open-events --court scotus --limit 30`
   - Transfer line: none (failed CLI option check, exit code 2: `No such option: --limit`).

5. `uv run fedcourts open-events --court scotus`
   - Transfer line: none (CLI usage prompt: `Name the case by exactly one of --docket and --docket-number.`).

6. `uv run fedcourts query --court scotus --docket-number 25-1325`
   - Transfer line: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned: `scotus/73500226` (*Oklahoma v. United States*, No. 25-1325, petition from CA6 No. 22-5487, `distribution_count: 2`, pending).

7. `uv run fedcourts query --court scotus --party "Horseracing" --limit 15`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)` (executed immediately after `25-1325` in the same shell invocation against warmed corpus service cache).
   - Returned: prior HISA SCOTUS rows matching party `"Horseracing"`.

8. `uv run fedcourts query --court scotus --docket-number 24A287`, `uv run fedcourts query --court scotus --docket-number 24-433`, and `uv run fedcourts query --court scotus --docket-number 24-429`
   - Transfer lines: `ranged corpus reads: 1 GET(s), 262144 byte(s)` on `24A287` (with subsequent warm-cache lookups on `24-433` and `24-429`).
   - Returned: `scotus/69315289` (No. 24A287, Oct. 28, 2024 stay application granted), `scotus/72484144` (No. 24-433, June 30, 2025 GVR), and `scotus/72484140` (No. 24-429, June 30, 2025 GVR).

9. `uv run fedcourts query --court scotus --docket-number 24-422` and `uv run fedcourts query --court scotus --docket-number 23-236`
   - Transfer lines:
     - `24-422`: `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `23-236`: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned: `scotus/72484134` (*Schools, Health & Libraries Broadband Coalition v. Consumers' Research*, No. 24-422, private companion petition consolidated and granted with SG petition No. 24-354 at `distribution_count: 2`) and `scotus/72479786` (*Danco Laboratories v. Alliance for Hippocratic Medicine*, No. 23-236, private companion petition consolidated and granted with SG petition No. 23-235).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `citation="606 U.S. 656"`)
   - Returned: `cluster_id=10776820`, *FCC v. Consumers' Research*, 606 U.S. 656 (decided June 27, 2025; Kagan, J.).

2. `mcp_courtlistener_search` (`type="o"`, `citation="163 F.4th 294"`)
   - Returned: `cluster_id=10760271`, *State of Oklahoma v. United States*, 163 F.4th 294 (6th Cir. Dec. 17, 2025; panel: Sutton, Cole, Griffin).

3. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `query={"cluster": 10776820, "fields": ["id", "type", "author_str", "per_curiam"]}`)
   - Returned: `opinion_id=11243407` (`010combined`).

4. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `query={"cluster": 10760271, "fields": ["id", "type", "author_str", "per_curiam"]}`)
   - Returned: `opinion_id=11821430` (`020lead`, Sutton) and `opinion_id=11226856` (`010combined`).

5. `mcp_courtlistener_read_document` (`opinion_id=11243407`, chunks `0`, `[1, 2]`, `3`, `4`, `5`)
   - Returned: syllabus and reporter header of *FCC v. Consumers' Research*, 606 U.S. 656 (2025), confirming the 6-3 vote and separate writings (Kagan, J., for the Court, joined by Roberts, C.J., and Sotomayor, Kavanaugh, Barrett, and Jackson, JJ.; concurrences by Kavanaugh, J., and Jackson, J.; dissent by Gorsuch, J., joined by Thomas and Alito, JJ.) and consolidation of Nos. 24-354 and 24-422.

6. `mcp_courtlistener_search_document` (`opinion_id=11226856`, `query="concur"`)
   - Returned: `"No text is available for this document."` (did not pursue further because `163 F.4th 294` is thoroughly quoted in the provisioned Fifth Circuit opinion and briefs).

7. `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `case_name="Walmsley"`, `filed_after="2025-07-01"`)
   - Returned: 0 results (confirming no published Eighth Circuit post-GVR remand opinion had issued, consistent with fn. 130 of National HBPA's brief in opposition).
