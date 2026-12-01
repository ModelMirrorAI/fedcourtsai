# Retrieval Log (`cand/72199828` — `evt-motion-trial-dismissal-103`)

## Corpus Queries & Web Searches
- **Corpus CLI (`fedcourts query` / `open-events`):** None (`corpus/corpus.db` was not present in the workspace, and district-court motion events carry no Supreme Court corpus priors).
- **Web searches / `web_fetch`:** None attempted.

## CourtListener MCP Calls (12 calls total)

1. **`search`** (`type="o"`, `court="cand"`, `case_name="Concord Music Group v. Anthropic"`, `filed_before="2025-06-01"`, `num_results=5`): Returned `0` results (Judge Lee's *Concord I* motion-to-dismiss orders are stored as RECAP documents rather than indexed opinions under that query).
2. **`search`** (`type="o"`, `court="ca9"`, `case_name="Doe v. GitHub"`, `filed_after="2026-09-01"`, `filed_before="2026-10-01"`, `num_results=5`): Returned `1` result — *Doe v. Github, Inc.*, No. 24-7700 (`cluster_id=10974713`, `opinion_id=11442341`, filed `2026-09-16`).
3. **`read_document`** (`opinion_id=11442341`, `chunk_index=[0, 1, 2, 3]`, `chunk_size=8000`): Returned chunks `0`–`3` (of `5`) of the Ninth Circuit's published opinion in *Doe v. GitHub, Inc.*, No. 24-7700 (Sept. 16, 2026).
4. **`search`** (`type="rd"`, `court="cand"`, `docket_number="5:24-cv-03811"`, `document_number=322`, `num_results=5`): Returned `1` result — *Concord I* (`cand/68889092`) ECF No. 322 (`recap_document_id=434420186`, filed `2025-03-26`, Judge Eumi K. Lee's Order Granting Motion to Dismiss With Leave to Amend).
5. **`read_document`** (`opinion_id=11442341`, `chunk_index=4`, `chunk_size=8000`): Returned chunk `4` (final pages and holding) of *Doe v. GitHub, Inc.*, No. 24-7700 (9th Cir. Sept. 16, 2026).
6. **`read_document`** (`recap_document_id=434420186`): Returned full extracted text (12 pages, 46,975 chars) of Judge Lee's March 26, 2025 Order Granting Motion to Dismiss With Leave to Amend in *Concord I* (`5:24-cv-03811-EKL`, ECF No. 322).
7. **`search`** (`type="rd"`, `court="cand"`, `docket_number="5:24-cv-03811"`, `description="Order on Motion to Dismiss"`, `num_results=10`): Returned `10` of `16` matching RECAP entries on *Concord I*, identifying ECF No. 461 (`recap_document_id=454570414`, filed `2025-10-06`, Judge Lee's Order Denying Motion to Dismiss First Amended Complaint).
8. **`read_document`** (`recap_document_id=454570414`): Returned full extracted text (10 pages, 38,711 chars) of Judge Lee's October 6, 2025 Order Denying Motion to Dismiss First Amended Complaint in *Concord I* (`5:24-cv-03811-EKL`, ECF No. 461).
9. **`search`** (`type="o"`, `court="cand"`, `judge="Lee"`, `q='"1202(b)" OR "motion to dismiss" copyright'`, `filed_before="2026-11-06"`, `num_results=15`): Returned `3` clusters (*In re Google Generative Ai Copyright Litigation*, `cluster_id=11096764`, filed `2025-09-11`; *Musi Inc. v. Apple Inc.*, `cluster_id=11124259`, filed `2026-03-16`; *Hdmi Licensing Administrator, Inc. v. Availink Inc.*, `cluster_id=11109150`, filed `2025-12-31`).
10. **`get_endpoint_item`** (`endpoint_id="clusters"`, `item_id=11096764`, `fields=["id", "case_name", "date_filed", "sub_opinions"]`): Returned cluster metadata for *In re Google Generative Ai Copyright Litigation*, pointing to `opinion_id=11599340`.
11. **`read_document`** (`opinion_id=11599340`, `chunk_index=[0, 1, 2]`, `chunk_size=8000`): Returned error `"No text is available for this document."`
12. **`analyze_citations`** (on the 5 reporter citations used in `predicted_reasoning.md` and `reasoning.md`: `550 U.S. 544`, `556 U.S. 662`, `851 F.3d 910`, `899 F.3d 666`, `203 F.3d 1122`): Extracted all 5 citations locally (`job_id="ba699615"`); upstream citation-lookup API returned rate-limited (`PENDING`), with all 5 citations independently confirmed verbatim from Judge Lee's orders in *Concord I* (ECF No. 322) and *Concord II* (ECF No. 141).
