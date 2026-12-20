# Retrieval Log

Mode: `forward` (from `record/context.json`, `snapshot_date: 2026-12-20`).

## Local Corpus Lookups

- None (`corpus/corpus.db` is not checked out on this runner; only `corpus/corpus.db.ref` is present, and Supreme Court priors do not apply to district-court trial events).

## CourtListener MCP Lookups

All 25 CourtListener MCP calls attempted during this run, including validation errors and rate-limit responses:

1. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 75500153, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]})`
   - **Result**: Returned all docket entries for `cand/75500153` (*Skyhorse Publishing, Inc. v. SpaceX Super Intelligence Corp.*), confirming Entries 1–5 match the `2026-12-20.json` snapshot, Entry 5 (`2026-12-18`, `Notice (Other)`) has `is_available=false`, and no subsequent order or dismissal exists as of December 20, 2026.
2. `search(type="d", party_name="Skyhorse Publishing", num_results=20, fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "cause", "nature_of_suit", "assignedTo"])`
   - **Result**: Returned 9 federal dockets (`query_id="70a9bf56"`), confirming `cand/75500153` is currently the only federal AI-training copyright docket naming Skyhorse Publishing, Inc. as a party.
3. `search(type="d", nature_of_suit="820", q=""SpaceX Super Intelligence" OR "X.AI" OR "SpaceXAI"", num_results=30, fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "cause", "nature_of_suit", "assignedTo"])`
   - **Result**: Returned 57 copyright dockets (`query_id="49d3609f"`), surfacing four sibling N.D. Cal. suits against SpaceX Super Intelligence: *Cambronne, Inc. v. SpaceX Super Intelligence Corp.* (`3:26-cv-13187`, `docket_id=75073720`, Judge Orrick), *Chicken Soup for the Soul, LLC v. SpaceX Super Intelligence Corp.* (`3:26-cv-13188`, `docket_id=75073718`, Judge Pitts), *Cognella, Inc. v. SpaceX Super Intelligence Corp.* (`3:26-cv-13189`, `docket_id=75073775`, Judge Gilliam), and *New York Times Co. v. SpaceX Super Intelligence LLC* (`5:26-cv-15533`, `docket_id=75434550`, Judge Orrick), plus *Carreyrou v. Anthropic PBC* (`5:25-cv-10897`) and *Cambronne Inc. v. Meta Platforms, Inc.* (`3:26-cv-03725`).
4. `search(type="o", court=["cand", "ca9"], filed_after="2025-01-01", q="("Anthropic" OR "Meta Platforms" OR "OpenAI" OR "X.AI") AND ("shadow" OR "LibGen" OR "Books3" OR "fair use") AND copyright", num_results=20, fields=["cluster_id", "caseName", "court_id", "dateFiled", "citation", "judge", "snippet"])`
   - **Result**: Error — HTTP 429 burst throttle (`Rate limit exceeded: 25/min. Expected available in 4 seconds`).
5. `search(type="o", court=["cand", "ca9"], filed_after="2025-01-01", q="("Anthropic" OR "Meta Platforms" OR "OpenAI" OR "X.AI") AND ("shadow" OR "LibGen" OR "Books3" OR "fair use") AND copyright", num_results=20, fields=["cluster_id", "caseName", "court_id", "dateFiled", "citation", "judge", "snippet"])`
   - **Result**: Returned 0 results (`query_id="2d816527"`).
6. `call_endpoint(endpoint_id="docket-entries", num_results=30, query={"docket": 75073720, "fields": ["id", "entry_number", "date_filed", "description"]})`
   - **Result**: Returned 15 docket entries for *Cambronne, Inc. v. SpaceX Super Intelligence Corp.* (`3:26-cv-13187`), showing filing by Elizabeth Brannen on Nov. 4, 2026, waivers of service (answers due Jan. 11, 2027), magistrate declination on Nov. 19, 2026, reassignment to Judge William H. Orrick on Nov. 24, 2026, and Entry 12 (`id=489768436`) filed Dec. 18, 2026.
7. `call_endpoint(endpoint_id="docket-entries", num_results=30, query={"docket": 75073718, "fields": ["id", "entry_number", "date_filed", "description"]})`
   - **Result**: Returned 17 docket entries for *Chicken Soup for the Soul, LLC v. SpaceX Super Intelligence Corp.* (`3:26-cv-13188`), showing filing by Elizabeth Brannen on Nov. 4, 2026, waivers of service (answers due Jan. 11, 2027), magistrate declination, reassignment to Judge P. Casey Pitts on Nov. 20, 2026, and Entry 12 (`id=489768400`) filed Dec. 18, 2026.
8. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 75073775, "fields": ["id", "entry_number", "date_filed", "description"]})`
   - **Result**: Returned 15 docket entries for *Cognella, Inc. v. SpaceX Super Intelligence Corp.* (`4:26-cv-13189`), showing filing by Elizabeth Brannen on Nov. 4, 2026, waivers of service (answers due Jan. 11, 2027), magistrate declination, reassignment to Judge Haywood S. Gilliam, Jr. on Nov. 23, 2026, and Entry 11 (`id=489768391`) filed Dec. 18, 2026.
9. `get_endpoint_item(endpoint_id="docket-entries", item_id=489768436, fields=["id", "entry_number", "date_filed", "description", "recap_documents"])`
   - **Result**: Returned Entry 12 (`2026-12-18`) in *Cambronne, Inc. v. SpaceX Super Intelligence Corp.* (`3:26-cv-13187-WHO`), showing RECAP document `505795513` has description `"Administrative Motion per Civil Local Rule 7-11"` (`is_available=false`), explaining the simultaneous Dec. 18, 2026 `Notice (Other)` filings across the higher-numbered sibling SpaceX Super Intelligence dockets (including ECF No. 5 in *Skyhorse*).
10. `search(type="o", filed_after="2025-01-01", q="("Bartz" AND "Anthropic") OR ("Kadrey" AND "Meta") OR ("Entrepreneur Media" AND "Meta")", num_results=20, fields=["cluster_id", "caseName", "court_id", "dateFiled", "citation", "judge", "snippet"])`
    - **Result**: Returned 8 opinion clusters (`query_id="6ae33893"`), including *Andrea Bartz v. Anthropic PBC*, 787 F. Supp. 3d 1007 (`cluster_id=11231850`, June 23, 2025) and 791 F. Supp. 3d 1038 (`cluster_id=11397454`, July 17, 2025); *Richard Kadrey v. Meta Platforms, Inc.*, 788 F. Supp. 3d 1026 (`cluster_id=11240501`, June 25, 2025); *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc* (`ca3`, Sept. 30, 2026); and *Reddit, Inc. v. Anthropic PBC*, 826 F. Supp. 3d 1059 (`cand`, Mar. 30, 2026).
11. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 75434550, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - **Result**: Returned 18 docket entries for *New York Times Co. v. SpaceX Super Intelligence LLC* (`5:26-cv-15533`), filed Dec. 7, 2026, assigned to Judge William H. Orrick, waiver of service returned Dec. 17, 2026 (answer due Feb. 16, 2027).
12. `search(type="d", court="cand", nature_of_suit="820", q=""Anthropic" OR "Meta Platforms" OR "OpenAI" OR "NVIDIA"", num_results=30, fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo"])`
    - **Result**: Returned 129 N.D. Cal. copyright dockets (`query_id="ddc7cd6b"`), showing termination dates and survival trajectories across AI copyright cases (including *Bartz v. Anthropic PBC*, terminated July 20, 2026; *Kadrey v. Meta Platforms, Inc.*; *Reddit, Inc. v. Anthropic PBC*; *Dubus v. NVIDIA Corp.*; *Beaulier v. Meta Platforms, Inc.*).
13. `search(type="d", court="cand", nature_of_suit="820", q=""Elizabeth Brannen" OR "Stris" OR "ClaimsHero"", num_results=30, fields=["docket_id", "caseName", "docketNumber", "dateFiled", "dateTerminated", "assignedTo", "attorney"])`
    - **Result**: Returned 21 N.D. Cal. copyright dockets (`query_id="df9a8cc0"`) litigated by Elizabeth Brannen / Stris & Maher LLP across Anthropic, Meta, OpenAI, Google, and SpaceX Super Intelligence.
14. `call_endpoint(endpoint_id="docket-entries", num_results=25, query={"docket": 72069211, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - **Result**: Returned latest 25 entries in *Carreyrou v. Anthropic PBC* (`5:25-cv-10897-PCP`), showing consolidated Motion to Dismiss (ECF No. 228) and Motion to Stay Discovery (ECF No. 232) argued Dec. 17, 2026 before Judge Pitts and taken under submission, plus Joint Statement of Recent Decision (ECF No. 241, Dec. 14, 2026, `id=489085894`).
15. `call_endpoint(endpoint_id="docket-entries", num_results=25, query={"docket": 73264109, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - **Result**: Returned latest 25 entries in *Cambronne Inc. v. Meta Platforms, Inc.* (`3:26-cv-03725-VC`), showing plaintiffs' Motion for Partial Summary Judgment (ECF No. 315) filed Dec. 16, 2026, with hearing set Feb. 25, 2027 before Judge Vince Chhabria.
16. `call_endpoint(endpoint_id="docket-entries", num_results=25, query={"docket": 72505713, "fields": ["id", "entry_number", "date_filed", "description"]})`
    - **Result**: Returned latest 25 entries in *Chicken Soup for the Soul, LLC v. Meta Platforms Inc.* (`3:26-cv-02333-VC`), showing plaintiffs' Motion for Partial Summary Judgment (ECF No. 195) filed Dec. 16, 2026, with hearing set Feb. 25, 2027.
17. `get_endpoint_item(endpoint_id="docket-entries", item_id=489085894, fields=["id", "entry_number", "date_filed", "description", "recap_documents"])`
    - **Result**: Returned full extracted text of ECF No. 241 (`2026-12-14`) in *Cambronne / Carreyrou v. Anthropic PBC* (`5:25-cv-10897-PCP`), identifying the joint supplemental authority as *In re OpenAI, Inc. Copyright Infringement Litig.*, No. 25-1756, 2026 WL 3748983 (2d Cir. Dec. 4, 2026).
18. `search(type="rd", court="cand", available_only=true, filed_after="2025-01-01", description="Order on Motion to Dismiss", q="("LibGen" OR "shadow" OR "1202(b)") AND ("Meta" OR "Anthropic" OR "OpenAI" OR "NVIDIA")", num_results=15, fields=["docket_id", "caseName", "docketNumber", "entry_date_filed", "document_number", "description", "snippet"])`
    - **Result**: Returned 30 RECAP documents (`query_id="d1a2e1ec"`), including Judge Chhabria's March 30, 2026 Order Denying Motion to Dismiss in *Entrepreneur Media, LLC v. Meta Platforms, Inc.* (`3:25-cv-09579-VC`, Doc. 55, `docket_id=71883091`) and Judge Breyer's August 26, 2026 Order Granting Motion to Dismiss in *Beaulier v. Meta Platforms, Inc.* (`3:26-cv-02632-CRB`, Doc. 32, `docket_id=73020880`).
19. `get_endpoint_item(endpoint_id="clusters", item_id=11231850, fields=["id", "case_name", "date_filed", "sub_opinions"])`
    - **Result**: Returned cluster record for *Andrea Bartz v. Anthropic PBC* (`2025-06-23`), linking `opinion_id=11827190`.
20. `call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry__docket": 71883091, "document_number": 55, "fields": ["id", "document_number", "description", "page_count", "is_available"]})`
    - **Result**: Validation error (`document_number` requires string `"55"`, not integer `55`).
21. `call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry__docket": 73020880, "document_number": 32, "fields": ["id", "document_number", "description", "page_count", "is_available"]})`
    - **Result**: Validation error (`document_number` requires string `"32"`, not integer `32`).
22. `search(type="o", court="ca2", docket_number="25-1756", num_results=5, fields=["cluster_id", "caseName", "dateFiled", "citation", "judge"])`
    - **Result**: Returned 1 opinion cluster (`cluster_id=11238141`, *In Re: OpenAI, Inc. Copyright Lit.*, filed `2026-12-04`, `query_id="3f8312ff"`).
23. `call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry__docket": 71883091, "document_number": "55", "fields": ["id", "document_number", "description", "page_count", "is_available"]})`
    - **Result**: Returned `recap_document_id=474097795` (3-page Order on Motion to Dismiss in *Entrepreneur Media, LLC v. Meta Platforms, Inc.*).
24. `call_endpoint(endpoint_id="recap-documents", num_results=5, query={"docket_entry__docket": 73020880, "document_number": "32", "fields": ["id", "document_number", "description", "page_count", "is_available"]})`
    - **Result**: Returned `recap_document_id=491481004` (11-page Order on Motion to Dismiss in *Beaulier v. Meta Platforms, Inc.*).
25. `get_endpoint_item(endpoint_id="clusters", item_id=11238141, fields=["id", "case_name", "date_filed", "sub_opinions"])`
    - **Result**: Error — HTTP 429 hourly throttle (`Rate limit exceeded: 300/hour. Expected available in 1719 seconds`). Degraded gracefully with no further CourtListener calls.

## Web Searches (`google_web_search`)

1. `google_web_search(query=""787 F. Supp. 3d 1007" OR "788 F. Supp. 3d 1026" "fair use" "Bartz" "Kadrey" -fedcourts -forecast -prediction")`
   - **Result**: Returned doctrinal summaries of *Bartz v. Anthropic PBC*, 787 F. Supp. 3d 1007 (N.D. Cal. 2025) (LLM training and destructive scanning of purchased print books held transformative fair use; retention of pirated shadow-library copies held not fair use, followed by settlement) and *Kadrey v. Meta Platforms, Inc.*, 788 F. Supp. 3d 1026 (N.D. Cal. 2025) (summary judgment for Meta on fair use where authors failed to substantiate Factor 4 market substitution/harm).
2. `google_web_search(query=""25-1756" "In re OpenAI" "Second Circuit" OR "Entrepreneur Media" "Meta Platforms" "Motion to Dismiss" 2026 -fedcourts -forecast -prediction")`
   - **Result**: Returned doctrinal summaries of *In re OpenAI, Inc. Copyright Infringement Litigation*, No. 25-1756 (2d Cir. Dec. 4, 2026) (divided panel reversing standing dismissal and holding text-extraction CMI removal inflicts a concrete reproduction injury sufficient for Article III standing under DMCA § 1202(b)(1)) and *Entrepreneur Media, LLC v. Meta Platforms, Inc.*, No. 3:25-cv-09579-VC (N.D. Cal. Mar. 30, 2026) (denying Meta's motion to dismiss, with summary judgment set for Feb. 25, 2027 and jury trial set for May 24, 2027).
