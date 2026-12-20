# Retrieval Log (`scotus/9026000547` — `evt-petition-disposition`)

Mode: `forward` (`decided_before: null`, `cutoff: null`). All corpus CLI calls, CourtListener MCP calls, and `websearch` MCP calls attempted beyond the provisioned inputs are listed below.

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000547" --event "evt-petition-disposition" --role predictor`
   - Local path resolution (`case_id: scotus/9026000547`, `event: data/cases/scotus/9026000547/events/evt-petition-disposition/event.yaml`); no corpus transfer line.
2. `uv run fedcourts query --help`
   - Inspected CLI flags and closed vocabularies; no corpus transfer line.
3. `uv run fedcourts query --court scotus --era roberts --disposition gvr --limit 10`
   - Usage error (`Unknown era 'roberts'; an era is one decade token...`); no `ranged corpus reads` line; re-issued with `--era 2020s`.
4. `uv run fedcourts query --court scotus --docket-number 25-6623`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned 1 row: `scotus/73282277` (*Hamed Kian v. Florida*, No. 25-6623, `date_cert_granted: "2026-06-15"`, open OT2026 merits docket).
5. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10`
   - Transfer: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Returned 10 resolved 2020s SCOTUS GVR priors (including recent December 7, 2026 GVRs such as Nos. 26-5378 and 26-5401).
6. `uv run fedcourts query --court scotus --era 2020s --include-open --limit 25`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm service cache)
   - Returned 25 recent 2020s open and resolved SCOTUS petitions (e.g., *The GEO Group, Inc. v. Nwauzor*, No. 25-828, denied `2026-12-07`).
7. `uv run fedcourts query --court scotus --docket-number 25-7483 --include-open`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/73500313` (*Migel Davis v. Florida*, No. 25-7483, filed `2026-05-28`, distributed `2026-09-28`, `distribution_count: 2`, `disposition: null` — open/held pending *Kian*).
8. `uv run fedcourts query --court scotus --docket-number 26-5990 --include-open`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/9026005990` (*Bobby Ray Yon, Jr. v. Florida*, No. 26-5990, filed `2026-10-29`, `distribution_count: 0`, `disposition: null` — pending *Kian*-hold petition).
9. `uv run fedcourts query --court scotus --docket-number 25-7224 --include-open`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 1 row: `scotus/73284671` (*Ian Gray v. Florida*, No. 25-7224, `disposition: "denied"`, `date_cert_denied: "2026-05-18"` — denied prior to the June 15, 2026 *Kian* grant).
10. `uv run fedcourts query --court scotus --docket-number 25-7608 --include-open`
    - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned 1 row: `scotus/73500625` (*Jacob Justice Stephen v. Florida*, No. 25-7608, distributed `2026-09-28`, `distribution_count: 1`, `disposition: null` — open/held pending *Kian*).
11. `uv run fedcourts query --court scotus --docket-number 26-5346 --include-open`
    - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned 1 row: `scotus/9026005346` (*Willie Styles, III v. Florida*, No. 26-5346, distributed `2026-10-09`, `distribution_count: 1`, `disposition: null` — open/held pending *Kian*).
12. `uv run fedcourts query --court scotus --docket-number 24-7489 --include-open`
    - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Returned 1 row: `scotus/72486976` (*Mark Todd Minor v. Florida*, No. 24-7489, `distribution_count: 5`, `disposition: "denied"`, `date_cert_denied: "2026-02-23"`).
13. `uv run fedcourts query --court scotus --docket-number 25-166 --include-open`
    - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Returned 1 row: `scotus/73274854` (*Jose Joya Parada et al. v. United States*, No. 25-166, `distribution_count: 2`, `disposition: "denied"`, `date_cert_denied: "2026-01-12"`).

## 2. CourtListener MCP (`mcp_courtlistener_search`)

1. `search(type="o", court="scotus", case_name="Cunningham v. Florida", num_results=5, fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
   - Returned `count: 0`, `results: []`.
2. `search(type="o", court="scotus", q=""Khorrami v. Arizona" "Williams v. Florida"", num_results=5, fields=["caseName", "dateFiled", "citation", "judge", "cluster_id", "opinions"])`
   - Returned `count: 0`, `results: []`.
3. `search(type="o", court=["ca1","ca2","ca3","ca4","ca5","ca6","ca7","ca8","ca9","ca10","ca11","cadc"], q=""McDonough Power" "honest question" "new trial"", filed_after="2020-01-01", num_results=10, fields=["caseName", "court_id", "dateFiled", "citation"])`
   - Returned `count: 0`, `results: []` (exact phrase `"honest question"` was overly narrow relative to *McDonough*'s `"honest answer"`).

## 3. Web Search MCP (`mcp_websearch_web_search`)

1. `web_search(query=""Kian v. Florida" "25-6623"", max_results=5)`
   - Returned summaries of *Hamed Kian v. Florida*, No. 25-6623 (cert. granted June 15, 2026 on whether the Sixth and Fourteenth Amendments require a 12-person jury in serious felony trials).
2. `web_search(query=""Kian v. Florida" oral argument 2026", max_results=5)`
   - Returned news and case-tracker snippets on *Kian v. Florida* OT2026 briefing and argument timing.
3. `web_search(query=""25-6623" "Response Requested" "Florida" supremecourt.gov", max_results=5)`
   - Returned `25-6623` supremecourt.gov docket entries (showing waiver followed by CFR prior to grant), Florida Sixth DCA opinion in *Rogers v. State* (No. 6D2025-0883), and Florida's BIO in No. 25-7483 asking to hold pending *Kian*.
4. `web_search(query=""Rogers v. Florida" "25-6623" OR "Kian v. Florida"", max_results=5)`
   - Returned *Jordan Omarvius Rogers v. State of Florida* (Fla. 6th DCA 2026), noting initial-brief waiver and open structural- vs. harmless-error questions surrounding *Kian*.
5. `web_search(query=""HOLD THIS PETITION PENDING" "Kian v. Florida" OR "25-6623" supremecourt.gov", max_results=5)`
   - Returned Florida Attorney General BIOs in Nos. 25-7483 (*Davis*), 26-5990 (*Yon*), 25-7608 (*Stephen*), and 26-5346 (*Styles*), each urging the Court to hold the petition in abeyance pending *Kian v. Florida*.
6. `web_search(query=""Kian v. Florida" "supplemental brief" OR "unpreserved" OR "initial brief" supremecourt.gov", max_results=5)`
   - Returned No. 26-547 (*Bean*) petition PDF, SCOTUSblog *Kian* docket listing, and *Rogers v. State* opinion PDF.
7. `web_search(query=""25-6623" "Brief of respondent Florida in opposition" OR "opposed" OR "not preserved" supremecourt.gov", max_results=5)`
   - Returned Florida's BIO in *Kian* (`25-6623`), `25-6623` docket, and related petition PDFs.
8. `web_search(query=""Kian v. Florida" "Guzman" OR "Khorrami" OR "Cunningham" OR "Gorsuch" OR "Kavanaugh"", max_results=5)`
   - Returned *Guzman v. Florida* petition PDF discussing Justices Gorsuch's and Kavanaugh's dissents in *Khorrami v. Arizona* (2022) and Oyez *Kian* summary.
9. `web_search(query=""25-6623" "hold" "Florida" site:supremecourt.gov/DocketPDF", max_results=8)`
   - Returned Solicitor General's October 5, 2026 motion for divided oral argument supporting respondent Florida in *Kian* (`25-6623`), *Kian* BIO, *Hausch* (`25-7202`) rehearing petition, and Florida hold responses (`25-7608`, `26-5346`).
10. `web_search(query=""Trisha Meggs Pate" "Kian" OR "25-6623" site:supremecourt.gov", max_results=5)`
    - Returned *Kian* merits briefing snippets (Respondent Florida's October 5, 2026 brief and Petitioner's October 28, 2026 reply brief).
11. `web_search(query=""Kian v. Florida" "waived" OR "unpreserved" OR "forfeited" site:supremecourt.gov/DocketPDF", max_results=5)`
    - Returned *Bean* (`26-547`) petition PDF, *Kian* (`25-6623`) petition PDF, and *Kian* amicus briefs.
12. `web_search(query=""further consideration in light of Ramos v. Louisiana" unpreserved OR supplemental OR forfeited", max_results=5)`
    - Returned *Edwards v. Vannoy* (`19-5807`) brief and the Supreme Court's `04/27/2020` Order List showing *Ramos v. Louisiana* GVRs accompanied by Justice Alito's concurrence noting the Court expressed no view on whether the question was properly raised below.
13. `web_search(query=""25-6623" "Argued" OR "Set for argument" "Kian" 2026", max_results=5)`
    - Returned Supreme Court Case Tracker showing oral argument in *Kian v. Florida* scheduled for January 13, 2027.
14. `web_search(query=""26-547" "Larry Jay Bean" site:supremecourt.gov", max_results=5)`
    - Returned *Bean* (`26-547`) petition PDF on supremecourt.gov (confirming no subsequent order or disposition beyond the provisioned snapshot).
15. `web_search(query=""Ufferman" "Kian" OR "25-6623" site:supremecourt.gov", max_results=5)`
    - Returned SG service list in *Kian*, *Kian* official QP sheet (`25-06623qp.pdf` referencing *Parada* `25-166` and *Minor* `24-7489`), *Kian* petitioner brief, and *Bean* petition.
16. `web_search(query=""24-7489" "Minor" Florida site:supremecourt.gov/DocketPDF", max_results=5)`
    - Returned *Minor v. Florida* (`24-7489`) BIO, reply, and rehearing petition, *Hausch* (`25-7202`) rehearing petition, and *Casseus* (`25-6571`) petition.
