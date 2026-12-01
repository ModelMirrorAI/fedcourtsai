# Retrieval Log

All lookups attempted beyond the provisioned inputs (`data/cases/flnd/73320881/record/` and `event.yaml`), in chronological order, including failed or empty calls:

## Corpus CLI lookups

1. `uv run fedcourts corpus status` — Failed (`No such command 'corpus'`); inspected `uv run fedcourts --help` to identify `corpus-info` and `query`.
2. `uv run fedcourts corpus-info` — Failed locally because `corpus/corpus.db` is not pulled on disk (`corpus/corpus.db.ref` pointer only; `FEDCOURTS_CORPUS_SERVICE_URL` / `FEDCOURTS_CORPUS_BACKEND` configured).
3. `uv run fedcourts query --court flnd --include-open --limit 20` — Succeeded via ranged corpus backend; returned open N.D. Fla. watchlist dockets (`flnd/73320881` *Joshi*, `flnd/73614528` *Mall*, `flnd/73615017` *Askins*, `flnd/74707084` *Gourley*, `flnd/74722578` *Morales*, `flnd/74806746` *Grant*).
4. `uv run fedcourts query --topic "365 Personal Inj. Prod. Liability" --limit 20` — Succeeded via ranged corpus backend; returned 0 resolved Supreme Court priors under NOS 365.

## CourtListener MCP lookups

1. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73320881, "order_by": "-entry_number", "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"]}, num_results=40)` — Returned 40 of 89 entries on *Joshi v. OpenAI Foundation* (`4:26-cv-00222`), confirming `#75` (`2026-11-24`) is the latest entry (no post-snapshot ruling) and surfacing extracted plain text for amicus briefs `#57-1` (`recap_document_id=502336207`) and `#69-1` (`recap_document_id=502322491`), while confirming `#67`, `#71`, and `#75` have no archived RECAP text.
2. `search(type="o", court="flnd", q='"strict liability" OR "negligent entrustment" OR "First Amendment" "Walker" "12(b)(6)" "product"')` — Returned 0 published opinion hits.
3. `search(type="o", court="flnd", judge="Walker", q='"12(b)(6)" ("product liability" OR "negligent entrustment" OR "First Amendment" OR "wrongful death")')` — Returned 2 Judge Mark E. Walker First Amendment / Rule 12(b)(6) opinions (*Dream Defenders v. DeSantis*, 2021-08-09; *League of Women Voters of Florida, Inc. v. Lee*, 2021-10-08).
4. `search(type="o", citation="785 F. Supp. 3d 1157")` — Returned 0 hits in the opinion index under that reporter citation (subsequently retrieved directly from the RECAP docket in lookup #13 below).
5. `call_endpoint(endpoint_id="docket-entries", query={"docket": 74378772, "order_by": "-entry_number"}, num_results=20)` — Returned 0 entries for companion `case_id` `flnd/74378772` listed in `record/trial.json`.
6. `search(type="r", court="flnd", q='"MARK E. WALKER" ("wrongful death" OR "strict liability" OR "design defect" OR "negligent entrustment" OR "Rule 12(b)(6)")')` — Returned 52 N.D. Fla. RECAP dockets assigned to Judge Mark E. Walker involving tort, product-liability, and First Amendment claims.
7. `search(type="r", court="flmd", party_name="Character Technologies")` — Returned *Garcia v. Character Technologies, Inc.*, No. 6:24-cv-01903 (`docket_id=69300919`, Judge Anne C. Conway, filed 2024-10-22, terminated 2026-01-07).
8. `search(type="r", party_name="OpenAI", q='"wrongful death" OR "strict liability" OR "negligent entrustment" OR "design defect"', num_results=25)` — Returned 41 RECAP dockets nationwide, identifying active companion N.D. Fla. docket IDs (`73614528` *Mall*, `73615017` *Askins*, `74722578` *Morales*) as well as *In re Tumbler Ridge Shooting Litigation* (`cand/73260511`), *Lyons v. OpenAI Foundation* (`cand/72086157`), and *Florida AG v. Altman* (`flsd/73571809`).
9. `read_document(recap_document_id=502322491, chunk_index=[2, 3, 4, 5, 6], chunk_size=8000)` — Read the body and conclusion of the Law Professors' Amicus Brief (`ECF No. 69-1` on docket `73320881`).
10. `call_endpoint(endpoint_id="docket-entries", query={"docket": 69300919, "order_by": "-entry_number"}, num_results=15)` — Returned unnumbered clerk entries on *Garcia v. Character Technologies, Inc.* (`flmd/69300919`).
11. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73571809, "order_by": "-entry_number"}, num_results=15)` — Returned entries in *Office of the Attorney General, State of Florida v. Altman* (`flsd/73571809`), showing remand to Florida state court on 2026-09-08 (`#27`).
12. `call_endpoint(endpoint_id="docket-entries", query={"docket": 69300919, "order_by": "-date_filed"}, num_results=20)` — Returned closing entries in *Garcia v. Character Technologies, Inc.*, confirming Notice of Voluntary Dismissal with Prejudice (`#278`, 2026-10-15) and Order dismissing case with prejudice (`#280`, 2026-10-19) after settlement extensions (`#271`, `#276`, `#277`).
13. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73260511, "order_by": "-date_filed"}, num_results=30)` — Returned November 2026 entries in *In re Tumbler Ridge Shooting Litigation* (`cand/73260511`).
14. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73614528, "order_by": "-date_filed"}, num_results=25)` — Returned entries in companion action *Mall v. OpenAI Foundation* (`4:26-cv-00334`), confirming First Amended Complaint filed 2026-10-21 (`#36`) without naming Ikner.
15. `read_document(recap_document_id=502336207, chunk_index=[0, 1, 2, 3, 4], chunk_size=8000)` — Read the NetChoice & Chamber of Progress Amicus Brief (`ECF No. 57-1` on docket `73320881`).
16. `call_endpoint(endpoint_id="docket-entries", query={"docket": 74707084, "order_by": "-date_filed"}, num_results=15)` — Returned initial Complaint entries (`#1`, `#2`) in companion action *Gourley v. OpenAI Foundation* (`4:26-cv-00416`).
17. `call_endpoint(endpoint_id="docket-entries", query={"docket": 74806746, "order_by": "-date_filed"}, num_results=15)` — Returned entries (`#1`–`#17`) in companion action *Grant* (`4:26-cv-00459`).
18. `call_endpoint(endpoint_id="docket-entries", query={"docket": 69300919, "date_filed__gte": "2025-05-19", "date_filed__lte": "2025-05-23"}, num_results=15)` — Located Judge Anne C. Conway's May 21, 2025 Rule 12(b)(6) Order (`#115`, `recap_document_id=440217013`) in *Garcia v. Character Technologies, Inc.*.
19. `read_document(recap_document_id=440217013, chunk_index=[4, 5, 6, 7, 8], chunk_size=8000)` — Read First Amendment, product-status, strict-liability, and negligence rulings in Judge Conway's *Garcia* Order (`#115`).
20. `read_document(recap_document_id=440217013, chunk_index=[9, 10], chunk_size=8000)` — Read failure-to-warn, proximate-cause, wrongful-death, and decretal rulings in Judge Conway's *Garcia* Order (`#115`).
21. `search(type="r", party_name="Ramos", q="OpenAI", num_results=10)` — Located *Ramos v. OpenAI, Inc.* (`mowd/71469026`).
22. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73260511, "date_filed__gte": "2026-09-01", "date_filed__lte": "2026-11-20", "order_by": "-date_filed"}, num_results=25)` — Confirmed OpenAI's Rule 12(b)(6) motion (`#85`) in *In re Tumbler Ridge Shooting Litigation* was filed 2026-11-18 with hearing set for 2027-02-11 (no ruling yet).
23. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71469026, "order_by": "-date_filed"}, num_results=20)` — Confirmed *Ramos v. OpenAI, Inc.* (`mowd/71469026`) was a pro se suit dismissed on 2026-06-02 (`#82`).

## Web searches

1. `google_web_search(query='"OpenAI" "motion to dismiss" ("wrongful death" OR "strict liability" OR "negligence" OR "ChatGPT") ruling order 2026')` — Returned procedural summary of *Lyons v. OpenAI Foundation* (N.D. Cal. Apr. 13, 2026, denying *Colorado River* stay/dismissal) and California JCCP coordination (*In re ChatGPT Product Liability Cases*, JCCP No. 5431).
2. `google_web_search(query='"Phoenix Ikner" criminal trial sentencing plea 2026 Leon County Florida')` — Confirmed co-defendant Phoenix Ikner maintains a not-guilty plea and his Leon County capital murder trial was postponed in August 2026 into 2027.
3. `google_web_search(query='("Raine v. OpenAI" OR "ChatGPT Product Liability" OR "Character Technologies") (demurrer OR "motion to dismiss") (granted OR denied OR overruled OR sustained) 2025 2026')` — Confirmed *Garcia*, *P.J.*, and *Montoya* against Character Technologies settled in principle in January 2026 and were dismissed with prejudice in October 2026, and that no merits demurrer/12(b)(6) ruling had issued in *Raine* / JCCP No. 5431.
