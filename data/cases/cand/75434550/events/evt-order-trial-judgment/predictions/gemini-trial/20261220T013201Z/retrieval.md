# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-20`). No web searches (`google_web_search` or `web_fetch`) were attempted. All external lookups used the CourtListener MCP server, alongside two local `fedcourts` CLI checks.

## Local CLI Checks

1. `uv run fedcourts paths --court "cand" --docket "75434550" --event "evt-order-trial-judgment" --role predictor`
   - Result: Confirmed `case_id` (`cand/75434550`), event path, and default corpus path.
2. `uv run fedcourts corpus-info`
   - Result: Failed (`ValueError`: service backend has no client-side SQLite connection). No `fedcourts query` or `fedcourts open-events` calls were attempted because the corpus holds Supreme Court priors rather than district-court records.

## CourtListener MCP Calls (24 total attempted: 18 succeeded, 6 failed/throttled)

1. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 75434550, "date_filed__gte": "2026-12-17", "fields": ["id", "entry_number", "date_filed", "description"]})`
   - Result: Returned entries 16 and 17 (`2026-12-17`), confirming no post-snapshot filings or orders on `cand/75434550`.
2. `search(type="d", party_name="SpaceX Super Intelligence", num_results=20, fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "assignedTo", "suitNature"])`
   - Result: Returned 9 dockets, including `cand/75434550` and four companion N.D. Cal. book-publisher copyright actions against SpaceX Super Intelligence (*Cambronne, Inc. v. SpaceX Super Intelligence Corp.*, `cand/75073720`, assigned to Judge William H. Orrick; *Chicken Soup for the Soul, LLC*, `cand/75073718`; *Cognella, Inc.*, `cand/75073775`; *Skyhorse Publishing, Inc.*, `cand/75500153`).
3. `search(type="d", party_name="X.AI", nature_of_suit="820", num_results=20, fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "assignedTo", "suitNature"])`
   - Result: Returned 5 copyright dockets (none involving xAI LLM copyright litigation).
4. `search(type="d", party_name="New York Times", nature_of_suit="820", num_results=20, fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "assignedTo", "suitNature"])`
   - Result: Returned 33 dockets (20 shown), including *The New York Times Co. v. Brave Software, Inc.* (`nysd/75055933`, filed `2026-11-02`, pending), *The New York Times Co. v. Perplexity AI, Inc.* (`nysd/71997720`, filed `2025-12-05`, pending), *In re OpenAI, Inc. Copyright Infringement Litigation* (`nysd/69879510`, pending), and *The New York Times Co. v. Microsoft Corp.* (`nysd/68117049`, filed `2023-12-27`, pending).
5. `search(type="o", court="cand", judge="Orrick", q=""1202" OR "Stability AI" OR "generative AI" OR "fair use" AND copyright", num_results=20, fields=["cluster_id", "caseName", "dateFiled", "docketNumber", "judge", "snippet", "opinions"])`
   - Result: Returned 5 opinion clusters by Judge Orrick, including *Andersen v. Stability AI Ltd.* (Oct. 30, 2023, cluster `9610335`, opinion `11847214`; Aug. 12, 2024, cluster `11243345`).
6. `call_endpoint(endpoint_id="docket-entries", num_results=25, query={"docket": 75073720, "fields": ["id", "entry_number", "date_filed", "description"]})`
   - Result: Returned 15 entries on *Cambronne, Inc. v. SpaceX Super Intelligence Corp.*, showing random reassignment to Judge Orrick on `2026-11-24`, executed service waivers (answers due `2027-01-11`), and an initial CMC set for `2027-02-09`.
7. `search(type="d", court="cand", nature_of_suit="820", q=""Stability AI" OR "Anthropic" OR "Kadrey" OR "OpenAI" OR "Perplexity"", num_results=20, fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"])`
   - Result: Returned 93 N.D. Cal. AI copyright dockets (20 shown), including *Bartz v. Anthropic PBC* (`cand/69058235`, terminated `2026-07-20`), *Kadrey v. Meta Platforms, Inc.* (`cand/67569326`, pending), *Concord Music Group, Inc. v. Anthropic PBC* (`cand/72199828`, pending), and *Reddit, Inc. v. Anthropic PBC* (`cand/70704683`, terminated `2026-03-30`).
8. `search(type="o", court=["ca9", "cand", "nysd"], filed_after="2025-01-01", q="("large language model" OR "generative AI" OR "training data") AND ("fair use" OR "1202")", num_results=20, fields=["cluster_id", "caseName", "court_id", "dateFiled", "docketNumber", "judge", "opinions"])`
   - Result: Returned 2 opinions: *Intercept Media, Inc. v. OpenAI, Inc.* (S.D.N.Y. Feb. 20, 2025, opinion `11548744`) and *New York Times Co. v. Microsoft Corp.* (S.D.N.Y. Apr. 4, 2025, Judge Stein, opinion `11821901`).
9. `search(type="d", nature_of_suit="820", q=""xAI" OR "SpaceXAI" OR "Grok"", num_results=20, fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"])`
   - Result: Returned 97 copyright dockets mentioning those terms across AI litigation (20 shown).
10. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 71997720, "ordering": "-date_filed", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Failed with Pydantic schema validation error (`ordering` parameter not permitted on `DocketEntriesEndpoint`).
11. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 69058235, "date_filed__gte": "2026-06-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Failed with `HTTP 429` rate limit (`25/min`, retry available in 14s).
12. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 70704683, "date_filed__gte": "2026-02-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Failed with `HTTP 429` rate limit (`25/min`, retry available in 14s).
13. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 67569326, "date_filed__gte": "2026-06-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Failed with `HTTP 429` rate limit (`25/min`, retry available in 14s).
14. `search(type="d", court="cand", docket_number="3:23-cv-00201", num_results=5, fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"])`
    - Result: Failed with `HTTP 429` rate limit (`25/min`, retry available in 14s).
15. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 71997720, "date_filed__gte": "2026-05-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Failed with `HTTP 429` rate limit (`25/min`, retry available in 14s).
16. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 69058235, "date_filed__gte": "2026-06-01", "fields": ["id", "entry_number", "date_filed", "description"]})` (retry after rate-limit window)
    - Result: Returned 15 entries on *Bartz v. Anthropic PBC* confirming class-settlement administration and post-settlement claims filings following the July 20, 2026 settlement termination.
17. `search(type="d", court="cand", docket_number="3:23-cv-00201", num_results=5, fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"])` (retry after rate-limit window)
    - Result: Returned *Andersen v. Stability AI Ltd.* (`cand/66732129`, Judge Orrick, filed `2023-01-13`, `dateTerminated: null`).
18. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 67569326, "date_filed__gte": "2026-09-01", "fields": ["id", "entry_number", "date_filed", "description"]})` (retry after rate-limit window)
    - Result: Returned 15 entries on *Kadrey v. Meta Platforms, Inc.* showing second-wave summary-judgment and partial-reconsideration briefing filed `2026-12-16` with hearing set for `2027-02-25`.
19. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 66732129, "date_filed__gte": "2026-06-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Returned 15 entries through `2026-12-17` on *Andersen v. Stability AI Ltd.*, showing ongoing source-code/expert discovery and Judge Orrick's `2026-12-11` order denying Rule 72 relief and stay motions.
20. `call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 70704683, "date_filed__gte": "2026-03-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Returned 10 entries on *Reddit, Inc. v. Anthropic PBC*, showing the `2026-03-30` federal termination was an order remanding the removed state-law action to San Francisco Superior Court.
21. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 71997720, "date_filed__gte": "2026-05-01", "fields": ["id", "entry_number", "date_filed", "description"]})`
    - Result: Returned 15 entries through `2026-12-10` on *The New York Times Co. v. Perplexity AI, Inc.*, showing orders granting motions to compel (`2026-12-01`) and entering a stipulated data inspection protocol (`2026-12-03`).
22. `search(type="o", court="ca9", filed_after="2024-01-01", q=""1202" AND ("copyright management information" OR "GitHub")", num_results=10, fields=["cluster_id", "caseName", "dateFiled", "docketNumber", "judge", "opinions"])`
    - Result: Returned *Doe v. GitHub, Inc.*, No. 24-7700 (9th Cir. Sept. 16, 2026, cluster `10974713`, opinion `11442341`).
23. `search_document(opinion_id=[11821901, 11243345], query="1202", snippet_size=350)`
    - Result: Returned 20 of 59 matches in *New York Times Co. v. Microsoft Corp.* (`11821901`, S.D.N.Y. Apr. 4, 2025), detailing dismissal without prejudice of The Times's § 1202(b)(1) and § 1202(b)(3) claims while sustaining companion publishers' § 1202(b)(1) claims; 0 matches in `11243345`.
24. `read_document(opinion_id=11442341, chunk_index=[0, 1], chunk_size=8000)`
    - Result: Returned chunks 0 and 1 (16,000 of 35,021 characters) of *Doe v. GitHub, Inc.*, No. 24-7700 (9th Cir. Sept. 16, 2026), affirming Rule 12(b)(6) dismissal of output-based DMCA § 1202(b) claims while leaving input-stage CMI-removal theories unaddressed as forfeited.
