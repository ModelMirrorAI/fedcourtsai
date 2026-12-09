# Retrieval Log (`scotus/9026000536`, `evt-petition-disposition`)

Mode: `forward` (`decided_before: null`, `snapshot_date: "2026-12-09"`). No query sought this case's disposition or any external forecast/odds of this case, and no forecast surfaced in any result.

## 1. Local `fedcourts` CLI Calls

1. **Path & CLI help inspection**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000536" --event "evt-petition-disposition" --role predictor && echo "---DECIDED_BEFORE=${DECIDED_BEFORE:-}---" && uv run fedcourts query --help`
   - Result: Confirmed `case_id = scotus/9026000536`, `$DECIDED_BEFORE` unset, and `fedcourts query` flags.
2. **Corpus prior retrieval (recent SCOTUS cert grants and denials)**
   - Command: `uv run fedcourts query --court scotus --disposition granted --limit 10 && echo "===DENIED===" && uv run fedcourts query --court scotus --disposition denied --limit 10`
   - Stderr transfer stats: `ranged corpus reads: 44 GET(s), 11534336 byte(s)` (first query; second query ran in the same shell invocation past the CLI output display truncation point).
   - Result: Returned recent OT2025/OT2026 SCOTUS granted and denied cert petition rows (e.g., `scotus/73272488`, *James P. Abrams v. United States*, `distribution_count: 3`), illustrating typical distribution-count trajectories on granted petitions.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search`** (`type="r"`, `court="arwd"`, `docket_number="5:24-cv-05121"`, `fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated"]`)
   - Result: `count: 1` — *Get Loud Arkansas v. Thurston*, W.D. Ark. No. `5:24-cv-05121`, `docket_id: 68831574`, `dateFiled: "2024-06-05"`, `dateTerminated: null` (confirming underlying district-court action remains open).
2. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `q=""Callanen" OR "Migliori" OR "10101(a)(2)(B)""`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "snippet"]`)
   - Result: `count: 1` — *David Ritter v. Linda Migliori*, No. `22-30`, `143 S. Ct. 297` (`2022-10-11`, `cluster_id: 11387162`), with a field warning that `snippet` is not in the returned fields list.
3. **`mcp_courtlistener_search`** (`type="o"`, `court="ca11"`, `case_name="Disability Rights Florida"`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"]`)
   - Result: `count: 0` (confirming no published Eleventh Circuit opinion yet under that caption).
4. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=30`, `query={"docket": 68831574, "fields": ["entry_number", "date_filed", "description"], "order_by": "-entry_number"}`)
   - Result: `count: 112` entries on W.D. Ark. docket `68831574`; showed Judge Brooks terminated the May 16, 2025 dispositive-motion hearing on April 2, 2025 (Order 82) and entries up to `entry_number: 99` (`2026-10-23`).
5. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `case_name="Migliori"`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "judge"]`)
   - Result: `count: 1` — *David Ritter v. Linda Migliori*, `143 S. Ct. 297` (`2022-10-11`, `cluster_id: 11387162`).
6. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `q=""Vote.org" OR "Pennsylvania State Conference" OR "Mi Familia Vota" OR "Eakin""`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"]`)
   - Result: `count: 16`, including *Pennsylvania State Conference of the NAACP v. Al Schmidt*, No. `24-363`, `145 S. Ct. 1125` (`2025-01-21`, `cluster_id: 11305090`, cert denial on Pennsylvania's mail-ballot date requirement) and *Republican National Committee v. Mi Familia Vota*, No. `24A164`, `145 S. Ct. 108` (`2024-08-22`), with zero cert dispositions for *Vote.org v. Callanen*.
7. **`mcp_courtlistener_search`** (`type="o"`, `court="ca11"`, `docket_number="23-13727"`, `fields=["caseName", "dateFiled", "docketNumber", "docket_id"]`)
   - Result: `count: 0` (confirming Eleventh Circuit appeal No. `23-13727` has no decided opinion in CourtListener).
8. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=20`, `query={"docket": 68831574, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
   - Result: Returned latest entries by date on W.D. Ark. docket `68831574` through `2026-10-23` (entry 99), with several recent RECAP entries carrying blank entry-level descriptions.
9. **`mcp_courtlistener_search`** (`type="o"`, `citation="142 S. Ct. 1824"`, `fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"]`)
   - Result: `count: 0` (stay-denial dissent not indexed under that citation filter in opinion search).
10. **`mcp_courtlistener_get_endpoint_item`** (`endpoint_id="clusters"`, `item_id=11305090`, `fields=["id", "case_name", "date_filed", "sub_opinions", "judges", "syllabus"]`)
    - Result: Cluster metadata for *Pennsylvania State Conference of the NAACP v. Al Schmidt* (`2025-01-21`, `sub_opinions: [.../opinions/11951408/]`, no separate judges listed on cert denial).
11. **`mcp_courtlistener_read_document`** (`opinion_id=11951408`)
    - Result: Error `"No text is available for this document."` (summary order list entry without extracted opinion text).
12. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=20`, `query={"docket_entry__docket": 68831574, "fields": ["id", "docket_entry", "document_number", "attachment_number", "description", "is_available"], "order_by": "-id"}`)
    - Result: Validation error (`'docket_entry'` not a valid field name in `fields` for `recap-documents`).
13. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `q=""Migliori" "10101""`, `fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "judge"]`)
    - Result: `count: 0`.
14. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="recap-documents"`, `num_results=20`, `query={"docket_entry__docket": 68831574, "fields": ["id", "document_number", "attachment_number", "description", "is_available"], "order_by": "-id"}`)
    - Result: Returned document-level descriptions for recent W.D. Ark. (`5:24-cv-05121`) filings: Doc. 94 (`USCA Mandate`), Docs. 95–96 (`Extend` / `Order on Motion to Extend`), Doc. 97 (`Withdraw as Attorney`), and Doc. 99 (`Petition for Writ of Certiorari - Filed`), confirming no dispositive ruling or final judgment has been entered in the district court.
15. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="docket-entries"`, `num_results=10`, `query={"docket": 68005296, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-date_filed"}`)
    - Result: `count: 125` entries on Eleventh Circuit docket `68005296` (*Disability Rights Florida v. Secretary, State of Florida*, No. `23-13727`); latest entries are entries 122–125 (`2026-04-02` to `2026-04-11`), Rule 28(j) supplemental authority letters and responses following *Get Loud Arkansas v. Jester*, confirming the Eleventh Circuit appeal remains pending decision after May 2025 oral argument.

## 3. Open-Web Searches (`mcp_websearch_web_search`)

1. **Query**: `"Vote.org v. Callanen" certiorari "Supreme Court"` (`max_results=5`)
   - Result: Returned Petitioners' August 5, 2026 extension application in `26A172`, the reply brief in *PA NAACP v. Schmidt* (No. `24-363`), and case summaries of *Vote.org v. Callanen*; indicated no cert petition was filed from *Callanen*.
2. **Query**: `"Materiality Provision" "10101" certiorari 2025 OR 2026` (`max_results=5`)
   - Result: Returned a July 28, 2026 D. Or. order (`3:26-cv-01192`) surveying Materiality Provision decisions (including *Get Loud Arkansas v. Jester*, 171 F.4th at 1065 noting the unchallenged § 1983 assumption) and a *Ritter v. Migliori* (`22-30`) amicus brief.
3. **Query**: `"Vote.org" "Callanen" "petition for a writ of certiorari"` (`max_results=5`)
   - Result: Returned `26A172` extension application and ACLU/case-page summaries of *Callanen*, confirming Vote.org did not file a cert petition after the Fifth Circuit's December 2023 decision.
4. **Query**: `"23-13727" "Vote.org" OR "Disability Rights Florida" "Byrd"` (`max_results=5`)
   - Result: Returned DOJ's amicus brief, Appellants' reply brief, and the CourtListener RECAP docket link (`docket/68005296`) for *Disability Rights Florida v. Secretary, State of Florida*, No. `23-13727` (11th Cir., argued May 8, 2025).
5. **Query**: `"Ritter v. Migliori" "142 S. Ct. 1824" Alito` (`max_results=5`)
   - Result: Returned Cornell LII text of *Ritter v. Migliori*, No. `21A772`, `142 S. Ct. 1824` (June 9, 2022), confirming Justice Alito authored the dissent from denial of stay, joined by Justices Thomas and Gorsuch, including the footnote questioning private enforceability under 42 U.S.C. § 1983.
