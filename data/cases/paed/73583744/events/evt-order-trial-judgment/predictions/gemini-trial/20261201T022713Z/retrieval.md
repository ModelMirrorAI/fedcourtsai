# Retrieval Log

Beyond the provisioned inputs (`event.yaml`, `record/context.json`, `record/trial.json`, and `record/snapshots/2026-11-08.json`), the following CourtListener MCP calls were attempted (listed in chronological order):

1. **`mcp_courtlistener_get_endpoint_item`** — `endpoint_id="dockets"`, `item_id=73583744`, `fields=["id", "case_name", "docket_number", "date_filed", "date_terminated", "date_last_filing"]`.
   - **Result**: Succeeded. Returned docket header metadata confirming `case_name: "GROSSINGER v. ANTHROPIC, PBC."`, `docket_number: "2:26-cv-04705"`, `date_filed: "2026-07-03"`, `date_last_filing: "2026-09-15"`, and `date_terminated: null` (verifying why provisioning's termination screen missed ECF No. 7's August 7, 2026 dismissal order).

2. **`mcp_courtlistener_search`** — `type="o"`, `court=["ca3", "paed"]`, `filed_before="2026-08-06"`, `q='"place of public accommodation" "physical" website "Title III" "Ford"'`, `num_results=15`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions", "snippet"]`.
   - **Result**: Succeeded (`query_id: "f2bffea2"`), `count: 0`.

3. **`mcp_courtlistener_search`** — `type="o"`, `court="paed"`, `judge="Beetlestone"`, `filed_before="2026-08-06"`, `q='"1915(e)(2)(B)" ("Americans with Disabilities Act" OR "Grossinger")'`, `num_results=15`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", "snippet"]`.
   - **Result**: Succeeded (`query_id: "3ac6fc96"`), `count: 0`.

4. **`mcp_courtlistener_search`** — `type="o"`, `court=["ca3", "paed"]`, `filed_before="2026-08-06"`, `q='"public accommodation" website "Title III"'`, `num_results=15`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions"]`.
   - **Result**: Failed (`HTTP 429` rate limit: `25/min`).

5. **`mcp_courtlistener_search`** — `type="o"`, `court="paed"`, `filed_before="2026-08-06"`, `q='Beetlestone ("Grossinger" OR "public accommodation")'`, `num_results=15`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`.
   - **Result**: Failed (`HTTP 429` rate limit: `25/min`).

6. **`mcp_courtlistener_search`** — `type="o"`, `court="paed"`, `filed_before="2026-08-06"`, `q='Beetlestone "1915(e)(2)(B)(ii)" "Title III"'`, `num_results=15`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`.
   - **Result**: Failed (`HTTP 429` rate limit: `25/min`).

7. **`mcp_courtlistener_search`** — `type="o"`, `court=["ca3", "paed"]`, `filed_before="2026-08-06"`, `q='"public accommodation" website "Title III"'`, `num_results=10`, `fields=["caseName", "court_id", "dateFiled", "citation", "cluster_id", "opinions"]`.
   - **Result**: Succeeded (`query_id: "7a8b88b8"`), `count: 0`.

8. **`mcp_courtlistener_search`** — `type="o"`, `court="paed"`, `filed_before="2026-08-06"`, `q='"Wendy Beetlestone" ("Grossinger" OR ("Title III" AND "public accommodation"))'`, `num_results=10`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`, `wait_for_previous=true`.
   - **Result**: Failed tool schema validation (`Additional properties are not allowed ('wait_for_previous' was unexpected)`).

9. **`mcp_courtlistener_search`** — `type="o"`, `court="paed"`, `case_name="Grossinger"`, `filed_before="2026-08-06"`, `num_results=10`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "docketNumber", "opinions"]`.
   - **Result**: Failed (`HTTP 429` rate limit: `300/hour`).

No `fedcourts query` / `fedcourts open-events` corpus lookups and no web searches (`google_web_search` or `web_fetch`) were attempted.
