# Retrieval Log

## 1. Corpus CLI Lookups (`fedcourts`)

- `uv run fedcourts paths --court "scotus" --docket "9026000430" --event "evt-order-relist-disposition" --role predictor`
  - Returned cell path layout (`case_id: scotus/9026000430`, `corpus: corpus/corpus.db`, `event: data/cases/scotus/9026000430/events/evt-order-relist-disposition/event.yaml`).
- `uv run fedcourts query --help`
  - Returned CLI flag documentation for `fedcourts query`.
- `for d in 25-1325 24-429 24-433 24-465 24-472 24-489; do uv run fedcourts query --court scotus --docket-number "$d"; done`
  - `25-1325`: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` — returned *Oklahoma v. United States* (`scotus/73500226`), `originating_court: ca6`, `distributed_for_conference: 2026-12-04`, `distribution_count: 2`, `disposition: null` (open, relisted alongside the Fifth Circuit HISA cluster).
  - `24-429`, `24-433`, `24-465`, `24-472`, `24-489`: cached/ranged reads — returned the five OT2024 Fifth Circuit HISA dockets (*FTC v. NHBPA*, *HISA v. NHBPA*, *Texas v. Black*, *NHBPA v. HISA*, *Gulf Coast Racing v. HISA*), all resolved `2025-06-30` with `disposition: "gvr"` and `distribution_count: 3`.
- `uv run fedcourts query --court scotus --disposition granted --limit 30`
  - `ranged corpus reads: 57 GET(s), 14876672 byte(s)` — returned 30 recent SCOTUS granted petitions (OT2025–OT2026) to inspect terminal `distribution_count` patterns on granted petitions.
- `for d in 24-354 24-422 24-495 24-500 24-1171; do uv run fedcourts query --court scotus --docket-number "$d"; done`
  - `24-354`: `ranged corpus reads: 20 GET(s), 5242880 byte(s)` — returned *FCC v. Consumers' Research* (`scotus/69797216`), `disposition: "granted"`, `date_cert_granted: "2024-11-22"`, `distribution_count: 2`.
  - `24-422`: returned companion *SHLB Coalition v. Consumers' Research*, `disposition: "granted"`, `date_cert_granted: "2024-11-22"`, `distribution_count: 2`.
  - `24-495`, `24-500`, `24-1171`: returned three unrelated OT2024 dockets probed while checking adjacent docket numbers.
- `uv run fedcourts query --court scotus --docket-number 24-420`
  - `ranged corpus reads: 0 GET(s), 0 byte(s)` — returned *Bill H. Walmsley, et al. v. Federal Trade Commission, et al.* (`scotus/72484133`, `originating_court: ca8`), `disposition: "gvr"`, `date_cert_granted: "2025-06-30"`, `distribution_count: 4`.
- `for d in 23-1346 24-36 24-416; do uv run fedcourts query --court scotus --docket-number "$d"; done`
  - `23-1346`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — returned *The Golub Corporation v. Elaine Bart* (denied `2024-10-07`).
  - `24-36` (`ranged corpus reads: 0 GET(s), 0 byte(s)`), `24-416`: returned *Spencer Freeman Smith v. State Bar of California* and an unrelated OT2024 docket probed before checking the *Consumers' Research* syllabus.
- `for d in 24-429 24-433 24-465 24-472 24-489; do uv run fedcourts query --court scotus --docket-number "$d" 2>/dev/null | jq -c '{docket_number, case_name, date_filed, distributed_for_conference, distribution_count, disposition, date_cert_granted, date_cert_denied}'; done`
  - Projected compact fields from the five OT2024 Fifth Circuit HISA rows (`stderr` suppressed via `2>/dev/null` on already-cached pages), confirming `distribution_count: 3` and `disposition: "gvr"` across all five held petitions.
- `uv run fedcourts query --court scotus --disposition granted --limit 80 2>/dev/null | jq -c '{docket_number, case_name, originating_court, originating_docket_number, date_filed, date_cert_granted, distribution_count}'`
  - Projected compact fields for 80 recent SCOTUS granted rows (`stderr` suppressed via `2>/dev/null`) to inspect multi-petition clusters and pre-grant conference counts.
- `for d in 22-448 22-663 22-277 22-393 24-316; do uv run fedcourts query --court scotus --docket-number "$d" 2>/dev/null | jq -c '{docket_number, case_name, date_filed, distributed_for_conference, distribution_count, cvsg_date, disposition, date_cert_granted, date_cert_denied}'; done`
  - Returned four cross-petition comparison rows plus *Kennedy v. Braidwood Management*: `22-448` (*CFPB v. CFSA*, granted `2023-02-27`, `distribution_count: 2`) and cross-petition `22-663` (*CFSA v. CFPB*, denied `2023-02-27`, `distribution_count: 2`); `22-277` (*Moody v. NetChoice*, granted `2023-09-29`, `distribution_count: 3`) and cross-petition `22-393` (*NetChoice v. Moody*, denied `2023-10-02`, `distribution_count: 3`); `24-316` (*Kennedy v. Braidwood Management*, granted `2025-01-10`, `distribution_count: 1`).
- `uv run fedcourts query --court scotus --docket-number 24-475 2>/dev/null | jq -c '{docket_number, case_name, date_filed, distributed_for_conference, distribution_count, cvsg_date, disposition, date_cert_granted, date_cert_denied}'`
  - Returned cross-petition *Braidwood Management, Inc., et al. v. Xavier Becerra, et al.* (`24-475`), `disposition: "denied"`, `date_cert_denied: "2025-01-13"`, `distribution_count: 1`.
- `for d in 23-235 23-236 23-395; do uv run fedcourts query --court scotus --docket-number "$d" 2>/dev/null | jq -c '{docket_number, case_name, date_filed, distributed_for_conference, distribution_count, cvsg_date, disposition, date_cert_granted, date_cert_denied}'; done`
  - Returned *FDA v. Alliance for Hippocratic Medicine* (`23-235`, granted `2023-12-13`), *Danco Laboratories v. Alliance for Hippocratic Medicine* (`23-236`, granted `2023-12-13`), and cross-petition *Alliance for Hippocratic Medicine v. FDA* (`23-395`, denied `2023-12-13`, `distribution_count: 1`).

## 2. CourtListener MCP Lookups

- `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `case_name="Walmsley v. Federal Trade Commission"`, `num_results=10`)
  - Returned `0` results (caption in CourtListener is `Bill Walmsley v. FTC`).
- `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `q="Walmsley Horseracing"`, `num_results=10`)
  - Returned `1` result: *Bill Walmsley v. FTC*, 117 F.4th 1032, No. 23-2687 (8th Cir. Sept. 20, 2024).
- `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Consumers' Research"`, `num_results=10`)
  - Returned `5` results, including *FCC v. Consumers' Research*, 606 U.S. 656, No. 24-354 (decided June 27, 2025; `cluster_id=10776820`, `opinion_id=11545615` / `11243407`).
- `mcp_courtlistener_search_document` (`opinion_id=[11545615, 11545617, 11545618]`, `query="Sunshine Anthracite"`, `snippet_size=500`)
  - Returned `16` matches in `11545615` (Justice Kagan's majority opinion discussing *Sunshine Anthracite Coal Co. v. Adkins*, 310 U.S. 381 (1940)); returned `"No text is available for this document."` for `11545617` and `11545618`.
- `mcp_courtlistener_search_document` (`opinion_id=[11545615, 11545617, 11545618]`, `query="subordinately"`, `snippet_size=500`)
  - Returned `1` match in `11545615` (quoting *Sunshine Anthracite*, 310 U.S. at 399); returned `"No text is available for this document."` for `11545617` and `11545618`.
- `mcp_courtlistener_search_document` (`opinion_id=11243407`, `query="private nondelegation"`, `snippet_size=500`)
  - Returned `7` matches across the syllabus, Part III of the Opinion of the Court, Justice Jackson's concurrence, and Justice Gorsuch's dissent in *FCC v. Consumers' Research*, 606 U.S. 656 (2025).
- `mcp_courtlistener_search_document` (`opinion_id=11243407`, `query="Appointments Clause"`, `snippet_size=500`)
  - Returned `1` match at footnote 6 of Justice Gorsuch's dissent (606 U.S. at 721 n.6).
- `mcp_courtlistener_read_document` (`opinion_id=11243407`, `chunk_index=24`)
  - Returned chunk 24 of `11243407` (opening pages and footnotes 5–6 of Justice Gorsuch's dissent in *FCC v. Consumers' Research*).
- `mcp_courtlistener_search` (`type="o"`, `court="ca6"`, `case_name="Oklahoma v. United States"`, `num_results=5`)
  - Returned `1` result: *State of Oklahoma v. United States*, 163 F.4th 294, No. 22-5487 (6th Cir. Dec. 17, 2025; `opinion_id=11821430`, Sutton, C.J., snippet).
- `mcp_courtlistener_search_document` (`opinion_id=11821430`, `query="rulemaking"`, `snippet_size=400`)
  - Returned error `"No text is available for this document."`
- `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Walmsley"`, `num_results=10`)
  - Returned `2` results (*City of Philadelphia v. Walmsley*, 493 U.S. 955 (1989)).
- `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `docket_number="23-2687"`, `num_results=10`)
  - Returned `1` result (*Bill Walmsley v. FTC*, 117 F.4th 1032 (8th Cir. Sept. 20, 2024)), confirming no post-GVR Eighth Circuit opinion had been filed as of December 7, 2026.
- `mcp_courtlistener_search_document` (`opinion_id=11243407`, `query="certiorari"`, `snippet_size=400`)
  - Returned `6` matches in *FCC v. Consumers' Research*, confirming consolidation of Nos. 24-354 and 24-422.
- `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Federal Communications Commission v. AT&T"`, `filed_after="2025-10-01"`, `num_results=5`)
  - Returned `1` result (*FCC v. AT&T, Inc.*, 146 S. Ct. 1437, No. 25-406, cert grant order Jan. 9, 2026).
- `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Braidwood Management"`, `filed_after="2024-09-01"`, `num_results=10`)
  - Returned `5` results, identifying cross-petition No. 24-475 (*Braidwood Management, Inc. v. Becerra*, 145 S. Ct. 1053, Jan. 13, 2025) alongside granted main petition No. 24-316 (*Becerra/Kennedy v. Braidwood Management, Inc.*, 145 S. Ct. 1038, Jan. 10, 2025; 606 U.S. 748, June 27, 2025).

## 3. Open-Web Searches

- None attempted (zero calls to `websearch` or engine web search tools).
