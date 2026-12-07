# Retrieval Log and Provenance

## Mode and Baseline Inputs

- **Mode:** `forward` (`record/context.json`; `cutoff: "2026-12-08"`, `cut_kind: "date"`, `snapshot_date: "2026-12-07"`). Unrestricted forward retrieval applies; no third-party forecasts or prediction markets were queried or read, and no claim that No. 26-304 has already been disposed of was encountered.
- **Provisioned Inputs Read:**
  - `data/cases/scotus/9026000304/events/evt-order-relist-disposition/event.yaml`
  - `data/cases/scotus/9026000304/record/context.json`
  - `data/cases/scotus/9026000304/record/same-question.json`
  - `data/cases/scotus/9026000304/record/snapshots/2026-12-07.json`
  - `data/cases/scotus/9026000304/record/documents/documents.json`
  - `data/cases/scotus/9026000304/record/documents/questions-presented.txt`
  - `data/cases/scotus/9026000304/record/documents/petition.txt`
  - `data/cases/scotus/9026000304/record/documents/brief-in-opposition.txt`
  - `data/cases/scotus/9026000304/record/documents/cert-reply.txt`
  - `data/cases/scotus/9026000304/record/documents/decision-below.txt`
  - `data/cases/scotus/9026000304/record/documents/lower-court-docket.txt`
  - `metrics/statpack.md`

---

## Corpus CLI Queries (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 26-348`
   - Transfer line: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Purpose & result: Retrieved corpus record for companion same-question petition `scotus/9026000348` (*United States v. Office of the New York State Attorney General*, from CA2 `26-156`), confirming `distribution_count: 2`, `distributed_for_conference: "2026-12-11"`, `disposition: null`, and counsel (`D. John Sauer` for petitioner, `Donald B. Verrilli Jr.` for respondent).
2. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Transfer line: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Purpose & result: Sampled recent OT2026 granted cert petitions and their `distribution_count` patterns at grant (typically 2–3 distributions).
3. `uv run fedcourts query --court scotus --citation "580 U.S. 288"`
   - Transfer line: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Purpose & result: Checked whether *NLRB v. SW General, Inc.*, 580 U.S. 288 (2017), was indexed by reporter citation in the live/historical SCOTUS corpus slice; returned sparse-citation coverage note (`only 195 row(s) in scope (scotus) carry any reporter citation at all`), did not retry sparse filter.

---

## CourtListener MCP Calls

1. `search(type="o", court="ca2", case_name="Grand Jury Subpoenas", filed_after="2026-01-01")`
   - Result: Located *In Re Grand Jury Subpoenas to the Office of the New York State Attorney General*, No. 26-156, `cluster_id: 10954424`, decided `2026-08-21`.
2. `search(type="o", court="ca4", case_name="Comey", filed_after="2025-12-01")`
   - Result: 0 opinion results (confirming the Fourth Circuit appeal referenced in BIO p. 11 had not yet produced a published opinion on CourtListener).
3. `search(type="o", court="ca4", q='"3345" OR "546" "United States Attorney"', filed_after="2026-01-01")`
   - Result: Checked recent Fourth Circuit opinions for any intervening FVRA / U.S. Attorney ruling; none of the returned results decided the FVRA § 3345/§ 3347 issue.
4. `search(type="o", court="cadc", q='"3345" OR "3347" "Federal Vacancies Reform Act"', filed_after="2026-01-01")`
   - Result: 0 matches.
5. `search(type="o", court="cadc", case_name="Abramowitz", filed_after="2026-01-01")` and `search(type="o", court="cadc", case_name="Abramowitz v. Lake", filed_after="2026-10-01")`
   - Result: Located *Michael Abramowitz v. Kari Lake*, No. 25-5314 (`cluster_id: 11058790`, decided `2026-11-10`), referenced as pending in BIO p. 12.
6. `search(type="d", docket_number="25-4673")` and `call_endpoint(endpoint_id="dockets", query={"court": "ca4", "docket_number": "25-4673", ...})`
   - Result: Verified *United States v. Letitia James* (CA4 No. 25-4673) was argued `2026-09-15` and remains undecided (`date_terminated: null`).
7. `call_endpoint(endpoint_id="clusters", query={"id": 10954424, ...})` and `search_document(opinion_id=11422024, query="Jackson" | "Sarcone" | "collateral" | "jurisdiction" | "dissent")`
   - Result: Read key excerpts of the Second Circuit's August 21, 2026 decision in *In re Grand Jury Subpoenas* (`opinion_id: 11422024`), verifying that (a) it arose from an order quashing grand jury subpoenas rather than an interlocutory criminal collateral-order appeal, (b) the panel treated the government's challenge to Sarcone's prospective disqualification as forfeited on appeal, and (c) Judge Park authored a 24-page dissent agreeing with the government on both § 3345(a)(1) and § 3347(a).
8. `search(type="o", court="cafc", case_name="Arthrex", filed_after="2022-01-01", filed_before="2023-01-01")` and `search(type="o", court="ca3", case_name="Giraud", filed_after="2025-01-01")`
   - Result: Verified citations and filing dates for *Arthrex, Inc. v. Smith & Nephew, Inc.*, 35 F.4th 1328 (Fed. Cir. May 27, 2022), and *United States v. Julien Giraud, Jr.*, 160 F.4th 390 (3d Cir. Dec. 1, 2025).

---

## Web Search MCP Calls (`websearch`)

1. `web_search(query='"26-348" "Office of the New York State Attorney General" supremecourt.gov')`
2. `web_search(query='"George Kelesis" "United States Attorney" Nevada Senate confirmation 2026')`
3. `web_search(query='"26-348" "Brief of respondent Office of the New York State Attorney General in opposition"')`
4. `web_search(query='"Abramowitz v. Lake" "3345" OR "3347" "D.C. Circuit" 2026')`
5. `web_search(query='"26-348" "26-304" "Jackson" "Office of the New York State Attorney General"')`
6. `web_search(query='"United States v. Giraud" "160 F.4th 390" Supreme Court certiorari')`
7. `web_search(query='"United States v. Devonte Devon Jackson" OR "26-304" supremecourt.gov')`
8. `web_search(query='"26-348" "Brief of respondent Office of the New York State Attorney General in opposition" "26-304" OR "Jackson"')`
9. `web_search(query='"26-348" "DISTRIBUTED for Conference of 12/11/2026" supremecourt.gov')`

- **Findings from web search:** Confirmed that (a) George Kelesis (nominated Feb. 2026 as U.S. Attorney for Nevada) had not been confirmed by the Senate as of December 7, 2026; (b) in *Abramowitz v. Lake* (decided Nov. 10, 2026), the D.C. Circuit affirmed on statutory removal grounds (`22 U.S.C. § 6205(e)`) without creating a new FVRA split; (c) no cert petition was filed in *Giraud* (`160 F.4th 390`); and (d) in No. 26-348 (*NYOAG*), the Solicitor General's petition and November 16, 2026 reply brief explicitly asked the Court to hold No. 26-348 pending *United States v. Jackson* (No. 26-304).
