# Retrieval Log (`cand/66831340` — `evt-order-trial-judgment`)

Mode in `record/context.json`: `forward` (unrestricted retrieval permitted, subject to independent-forecast and outcome-screening rules). No web searches (`google_web_search` or `web_fetch`) were attempted.

## Local `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "cand" --docket "66831340" --event "evt-order-trial-judgment" --role predictor`
   - **Result:** Resolved `case_id` (`cand/66831340`), `corpus` (`corpus/corpus.db`), and `event` path.
2. `uv run fedcourts corpus status && uv run fedcourts corpus query --help`
   - **Result:** Failed (`Exit Code 2`: no subcommand `corpus`; CLI subcommands are top-level `query` and `stats`).
3. `uv run fedcourts --help` and `uv run fedcourts query --help && uv run fedcourts stats --help`
   - **Result:** Listed available CLI commands and options for `fedcourts query` and `fedcourts stats`.
4. `uv run fedcourts stats --group-by court`
   - **Result:** Returned `skipped: true` (`No corpus present — run after fedcourts corpus-pull`).
5. `uv run fedcourts query --court cand --limit 20`
   - **Result:** Returned 20 ranged-corpus `cand` AI-watchlist case metadata rows (e.g., *Anthropic PBC v. U.S. Department of War*, *SpaceXAI Corp. v. OpenAI, Inc.*); confirmed the ranged corpus holds watchlist metadata rather than resolved district-court trial disposition base rates.

## CourtListener MCP Lookups

1. `call_endpoint(endpoint_id="docket-entries", num_results=25, query={"docket": 66831340, "entry_number__gte": 418, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]})`
   - **Result:** Returned recent docket entries in *Mobley v. Workday, Inc.* (`66831340`), confirming the event remains undecided as of December 1, 2026 (latest entry 509 on Nov. 30, 2026) and surfacing newly uploaded text for `Dkt. 500` (`recap_document_id=502275567`, Joint Discovery Letter Brief re HiredScore Agreements, uploaded Nov. 30, 2026) and `Dkt. 499` (`recap_document_id=502275563`, AI Rights Project amicus motion).
2. `call_endpoint(endpoint_id="docket-entries", num_results=10, query={"docket": 66831340, "entry_number__in": "418,449,490,499", "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]})`
   - **Result:** Validation error (`Extra inputs are not permitted` on `entry_number__in` string syntax).
3. `search(type="o", court="cand", judge="Rita F. Lin", q=""summary judgment" ("Title VII" OR "ADEA" OR "FEHA" OR "disparate impact")", num_results=20)`
   - **Result:** `count: 0` (Judge Lin's district orders are indexed primarily in RECAP rather than the published opinion index under that judge filter).
4. `read_document(recap_document_id=502275563)`
   - **Result:** Returned full text (13,263 chars) of `Dkt. 499` (The AI Rights Project's Motion to File Amicus Curiae Brief in Support of Neither Party, set for hearing March 9, 2027).
5. `search(type="r", court="cand", assigned_to="Rita F. Lin", q="("class action" OR "collective") ("Title VII" OR "ADEA" OR "FEHA" OR "employment")", num_results=20)`
   - **Result:** `count: 123`; returned 20 N.D. Cal. RECAP dockets assigned to Judge Rita F. Lin involving employment/class claims (including *Mobley v. Workday*, *Salas v. United Airlines*, *Carlisle v. Amazon*, *Jara v. Regus*).
6. `search(type="o", court="cand", judge="Lin", q=""Rita F. Lin" ("disparate impact" OR "class certification" OR "decertification" OR "summary judgment") ("Title VII" OR "ADEA" OR "FEHA")", num_results=20)`
   - **Result:** `count: 0`.
7. `search(type="d", court="cand", assigned_to="Rita F. Lin", nature_of_suit="442", q="terminate OR judgment OR dismiss OR settlement", num_results=40)`
   - **Result:** `count: 22`; returned Judge Rita F. Lin's Nature of Suit `442 Civil Rights: Jobs` dockets and termination dates (including *Sanders v. Bay Area Air Quality Management District*, `67732400`, and *Salas v. United Airlines*, `64876883`).
8. `search(type="r", court="cand", nature_of_suit="442", q="("disparate impact" AND ("class" OR "collective")) ("decertification" OR "certify class" OR "settlement")", num_results=30)`
   - **Result:** `count: 44`; surfaced N.D. Cal. employment disparate-impact class and collective comparators, including *Heath v. Google LLC* (`4181820`, settled via collective settlement approval), *Stockwell v. City & County of San Francisco* (`4175872`), *Buchanan v. Tata Consultancy Services, Ltd.* (`4181787`), and *Dukes v. Wal-Mart Stores, Inc.* (`5781336`).
9. `call_endpoint(endpoint_id="docket-entries", num_results=20, query={"docket": 4181787, "entry_number__gte": 500, "fields": ["entry_number", "date_filed", "description"]})`
   - **Result:** Returned post-trial/appellate docket entries in *Buchanan v. Tata Consultancy Services, Ltd.* (`cand/4181787`), showing jury trial verdict and Ninth Circuit affirmance (`Dkt. 745`).
10. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 4175872, "entry_number__gte": 150, "fields": ["entry_number", "date_filed", "description"]})`
    - **Result:** Returned terminal docket entries in *Stockwell v. City & County of San Francisco* (`cand/4175872`) following denial of class certification and Rule 23(f) petition.
11. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 64876883, "entry_number__gte": 95, "fields": ["entry_number", "date_filed", "description"]})`
    - **Result:** Returned late docket entry numbers/dates in *Salas v. United Airlines* (`cand/64876883`, empty clerk descriptions in index).
12. `call_endpoint(endpoint_id="docket-entries", num_results=15, query={"docket": 67732400, "entry_number__gte": 100, "fields": ["entry_number", "date_filed", "description"]})`
    - **Result:** Returned trial/post-trial entries in *Sanders v. Bay Area Air Quality Management District* (`cand/67732400`) before Judge Rita F. Lin.
13. `search(type="r", q=""SafeRent Solutions" ("settlement" OR "final approval" OR "summary judgment" OR "dismiss")", num_results=10)`
    - **Result:** `count: 49`; returned *Louis v. SafeRent Solutions, LLC* (`mad/63335697`, terminated Nov. 20, 2024 upon final approval of class action settlement after surviving motion to dismiss on AI screening vendor disparate-impact liability).
14. `call_endpoint(endpoint_id="docket-entries", num_results=5, query={"docket": 4175872, "entry_number": 167, "fields": ["entry_number", "date_filed", "description"]})`
    - **Result:** Confirmed `Dkt. 167` in *Stockwell* (`STIPULATION AND ORDER RE: DISMISSAL OF CASE`).
15. `call_endpoint(endpoint_id="docket-entries", num_results=5, query={"docket": 4181787, "entry_number": 683, "fields": ["entry_number", "date_filed", "description"]})`
    - **Result:** Confirmed `Dkt. 683` judgment entry in *Buchanan v. Tata Consultancy Services*.
16. `call_endpoint(endpoint_id="docket-entries", num_results=5, query={"docket": 67732400, "entry_number__gte": 355, "entry_number__lte": 358, "fields": ["entry_number", "date_filed", "description"]})`
    - **Result:** Confirmed jury verdict and final judgment entries (`Dkts. 355–358`) in *Sanders v. Bay Area Air Quality Management District* before Judge Rita F. Lin.
