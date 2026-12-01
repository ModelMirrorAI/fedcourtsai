# Retrieval Log (`ded/17131648` — `evt-order-trial-judgment`)

Cell mode (`record/context.json`): `forward` (unrestricted retrieval; zero forecasts sought or encountered).

## 1. CourtListener MCP Calls (14 calls)

1. **`get_endpoint_schema(endpoint_id="dockets")`**
   - Returned REST schema, field names, and ordering parameters for the `dockets` endpoint.
2. **`get_endpoint_schema(endpoint_id="docket-entries")`**
   - Returned REST schema, field names, and ordering parameters for the `docket-entries` endpoint.
3. **`get_endpoint_item(endpoint_id="dockets", item_id=70622297, fields=["id", "court_id", "docket_number", "case_name", "date_filed", "date_terminated", "date_last_filing", "assigned_to_str"])`**
   - Returned metadata for the related Third Circuit § 1292(b) appeal (`ca3/70622297`, *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc*, No. 25-2153): `date_filed="2025-06-24"`, `date_terminated="2026-09-29"`, `date_last_filing="2026-11-20"`.
4. **`call_endpoint(endpoint_id="docket-entries", num_results=50, query={"docket": 70622297, "order_by": "-date_filed", "fields": ["id", "entry_number", "date_filed", "description"]})`**
   - Returned the 50 newest entries (of 240 total) in `ca3/70622297`, showing: oral argument held June 11, 2026; Precedential Opinion and Judgment affirming the District Court entered Sept. 29–30, 2026 (`#211`–`#217`); Gibson Dunn attorneys' appearances Nov. 2, 2026 (`#219`–`#224`); ROSS's Petition for Panel Rehearing or Rehearing En Banc filed Nov. 3, 2026 (`#225`); seven amicus briefs in support of rehearing filed Nov. 9–10, 2026; and Judge Montgomery-Reeves's Nov. 20, 2026 order (`#241`) granting leave to file those amicus briefs.
5. **`search(type="o", court="ca3", docket_number="25-2153", fields=["caseName", "dateFiled", "docketNumber", "cluster_id", "opinions", "judge", "status"])`**
   - Returned 1 published opinion cluster (`cluster_id=10988837`, `opinion_id=11456501`, `dateFiled="2026-09-30"`, `status="Published"`).
6. **`search(type="oa", court="ca3", docket_number="25-2153", fields=["caseName", "dateArgued", "docketNumber", "judge", "id"])`**
   - Returned 1 oral argument record (`id=105475`, `dateArgued="2026-06-11"`).
7. **`call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 17131648, "date_filed": {"gt": "2025-06-26"}, "order_by": "-date_filed", "fields": ["id", "entry_number", "date_filed", "description"]})`**
   - Returned `count=0`, confirming no District of Delaware filings in `ded/17131648` postdate `D.I. 808` (`2025-06-26`) and that the action remains stayed pending the Third Circuit mandate.
8. **`read_document(opinion_id=11456501)`**
   - Returned the full text (`56,999` chars, 32 pages) of the Third Circuit's unanimous precedential opinion by Judge Montgomery-Reeves (joined by Judges Restrepo and Bove) affirming Judge Bibas's partial summary judgment order (`D.I. 772`) on originality of the 2,243 headnotes and against ROSS's fair-use defense.
9. **`get_endpoint_item(endpoint_id="docket-entries", item_id=484307481, fields=["id", "entry_number", "date_filed", "description", "recap_documents"])`**
   - Returned docket entry `#225` (`id=484307481`, `2026-11-03`) in `ca3/70622297`, identifying ROSS's rehearing petition (`recap_document_id=500143870`, 62 pages).
10. **`read_document(recap_document_id=500143870, chunk_index=[0, 1, 2], chunk_size=8000)`**
    - Returned chunks 0–2 (`24,000` of `89,224` chars) of ROSS's Nov. 3, 2026 Petition for Panel Rehearing or Rehearing En Banc in `ca3/70622297`.
11. **`search(type="d", party_name="ROSS Intelligence", fields=["caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "docket_id"])`**
    - Returned 20 of 53 RECAP docket matches, confirming zero federal bankruptcy filings by ROSS Intelligence and surfacing `Themis Solutions Inc. v. ROSS Intelligence, Inc.` (`vaed/75009480`, `1:26-cv-03537`, filed `2026-10-22`) and the Third Circuit § 1292(b) permission docket (`ca3/69900060`, `25-8018`, terminated `2025-06-17`).
12. **`call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 75009480, "order_by": "entry_number", "fields": ["id", "entry_number", "date_filed", "description"]})`**
    - Returned all 14 entries in `vaed/75009480` (*Themis Solutions Inc. (d/b/a Clio) v. ROSS Intelligence, Inc.*), showing a newly filed declaratory judgment complaint (Oct. 22, 2026) and confirming ROSS's active corporate existence.
13. **`search(type="d", court="mnd", party_name="LegalEase Solutions", fields=["caseName", "docketNumber", "dateFiled", "dateTerminated", "docket_id"])`**
    - Returned 1 docket: West Publishing's companion suit against ROSS's contractor, *West Publishing Corporation v. LegalEase Solutions, LLC* (`mnd/6949808`, `0:18-cv-01445`, filed `2018-05-25`, terminated `2020-05-06`).
14. **`call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 6949808, "order_by": "-entry_number", "fields": ["id", "entry_number", "date_filed", "description"]})`**
    - Returned the closing docket entries in `mnd/6949808`, showing Entry `#119` (`2020-05-05`): `ORDER on 118 Consent Judgment and Stipulated Permanent Injunction. Signed by Senior Judge David S. Doty on 5/5/2020.`

## 2. Corpus CLI Lookups (2 calls)

1. **`uv run fedcourts query --court ded --limit 10`**
   - Returned 1 resolved District of Delaware row (`ded/66788385`, *Getty Images (US), Inc. v. Stability AI, Inc.*, `date_decided="2025-08-18"`, `disposition=null`).
2. **`uv run fedcourts query --judge "Stephanos Bibas" --limit 10`**
   - Returned 0 resolved corpus rows.

## 3. Web Searches

None (0 web searches).
