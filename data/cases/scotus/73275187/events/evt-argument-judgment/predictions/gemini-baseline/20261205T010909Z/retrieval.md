# Retrieval Log

All external and corpus lookups attempted beyond the provisioned inputs in `data/cases/scotus/73275187/record/`:

## 1. Local Corpus CLI (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "73275187" --event "evt-argument-judgment" --role predictor` and `uv run fedcourts query --help`
   - Result: Resolved `case_id` (`scotus/73275187`), corpus path, and event path; printed `fedcourts query` flag specification (no ranged corpus reads).
2. `uv run fedcourts query "Excessive Fines Clause forfeiture Bajakajian gross disproportionality Eighth Amendment" --court scotus --stage merits --resolved --exclude-case "scotus/73275187" --predictor-id "gemini-baseline" --run-id "20261205T010909Z" --event-id "evt-argument-judgment" --limit 10`
   - Result: CLI usage error (`No such option: --stage`; `fedcourts query` accepts structured flags only and no positional search text; no corpus read performed).
3. `uv run fedcourts query "Pung Isabella County Takings Excessive Fines forfeiture property" --court scotus --stage merits --resolved --exclude-case "scotus/73275187" --predictor-id "gemini-baseline" --run-id "20261205T010909Z" --event-id "evt-argument-judgment" --limit 10`
   - Result: Parallel call with #2; same CLI usage error (`No such option: --stage`; no corpus read performed).
4. `uv run fedcourts query --court scotus --citation "586 U.S. 146" --citation "598 U.S. 631" --citation "601 U.S. 377" --exclude-case "scotus/73275187" --predictor-id "gemini-baseline" --run-id "20261205T010909Z" --event-id "evt-argument-judgment" --limit 10`
   - Result: CLI usage error (`No such option: --exclude-case`; no corpus read performed).
5. `uv run fedcourts query --court scotus --disposition granted --era 2020s --exclude-case "scotus/73275187" --predictor-id "gemini-baseline" --run-id "20261205T010909Z" --event-id "evt-argument-judgment" --limit 10`
   - Result: Parallel call with #4; same CLI usage error (`No such option: --exclude-case`; no corpus read performed).
6. `COURT_ID=scotus DOCKET_ID=73275187 EVENT_ID=evt-argument-judgment PREDICTOR_ID=gemini-baseline RUN_ID=20261205T010909Z uv run fedcourts query --court scotus --citation "586 U.S. 146" --citation "598 U.S. 631" --citation "601 U.S. 377" --citation "524 U.S. 321" --citation "509 U.S. 602" --full --limit 10`
   - Transfer: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: Returned 0 rows with coverage note explaining that only 195 SCOTUS rows in the corpus slice carry parallel reporter citations.
7. `COURT_ID=scotus DOCKET_ID=73275187 EVENT_ID=evt-argument-judgment PREDICTOR_ID=gemini-baseline RUN_ID=20261205T010909Z uv run fedcourts query --court scotus --docket-number "24-1098" --full --limit 5`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row (`scotus/72483573`, *Monsanto Company v. Larry Johnson, et al.*, docket `24-1098`, GVR).
8. `COURT_ID=scotus DOCKET_ID=73275187 EVENT_ID=evt-argument-judgment PREDICTOR_ID=gemini-baseline RUN_ID=20261205T010909Z uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Transfer: `ranged corpus reads: 39 GET(s), 10092544 byte(s)`
   - Result: Returned 15 granted 2020s SCOTUS priors for structural comparison of SCOTUS granted-docket records.

## 2. CourtListener MCP Server

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Pung v. Isabella County"`)
   - Result: Returned 3 results, led by *Pung v. Isabella County*, `146 S. Ct. 1964`, `cluster_id: 10878534`, `dateFiled: "2026-06-23"`, majority opinion by Justice Alito, concurrence by Justice Sotomayor (joined by Justices Gorsuch and Jackson), and concurrence in part and in the judgment by Justice Thomas (joined by Justice Gorsuch as to all but n.1), with opening opinion snippets.
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Culley v. Marshall"`)
   - Result: Tool error (`fetch failed`); did not retry, relying instead on the extensive discussion of *Culley v. Marshall*, 601 U.S. 377 (2024), in the provisioned briefs and argument transcript.
3. `mcp_courtlistener_search_document` (`opinion_id=[11557477, 11557478, 11557479]`, `query="Excessive Fines"`)
   - Result: Returned `"No text is available for this document."` for all three sub-opinion IDs.
4. `mcp_courtlistener_search_document` (`opinion_id=[11557477, 11557478, 11557479]`, `query="Bajakajian"`)
   - Result: Parallel call with #3; returned `"No text is available for this document."` for all three sub-opinion IDs.
5. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10878534`, `fields=["case_name", "date_filed", "judges", "syllabus", "summary", "headnotes", "sub_opinions"]`)
   - Result: Returned complete cluster metadata and the full official Supreme Court syllabus for *Pung v. Isabella County* (decided June 23, 2026, opinion by Alito, J., holding auction price governs Takings just compensation and rejecting Step-1 Excessive Fines claim on historical tax-sale grounds, while leaving preserved procedural arguments for remand), plus fourth sub-opinion ID `11346051`.
6. `mcp_courtlistener_search_document` (`opinion_id=11346051`, `query="Excessive Fines"`) and `mcp_courtlistener_search_document` (`opinion_id=11346051`, `query="Rule 15"`)
   - Result: Both returned `"No text is available for this document."`

## 3. Web Search

- None attempted (`google_web_search` and `web_fetch` were not called).
