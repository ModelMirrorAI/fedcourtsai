# Retrieval Log

Mode from `record/context.json`: `forward` (snapshot date `2026-11-28`). No external forecasts of this event were sought, encountered, or relied upon.

## 1. Local `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "nysd" --docket "71997720" --event "evt-order-trial-judgment" --role predictor`
   - **Result:** Resolved `case_id` (`nysd/71997720`), corpus pointer (`corpus/corpus.db`), and event path.
2. `uv run fedcourts corpus-status --json`
   - **Result:** Exited with code 2 (`No such option: --json`).
3. `uv run fedcourts corpus-status`
   - **Result:** Confirmed `corpus/corpus.db` is out of git with pointer present.
4. `uv run fedcourts corpus-query --help`
   - **Result:** Exited with code 2 (`No such command 'corpus-query'`).
5. `uv run fedcourts corpus-info`
   - **Result:** Raised `RuntimeError` (`the service backend has no client-side connection; fedcourts query and open-events forward to the corpus query service`).
6. `uv run fedcourts query --help`
   - **Result:** Printed CLI help confirming `fedcourts query` serves Supreme Court priors; per `.github/prompts/predict-trial.md`, no `fedcourts query` or `fedcourts open-events` corpus queries were executed.

## 2. CourtListener MCP Calls (11 attempted: 6 succeeded, 1 validation error, 4 HTTP 429 rate-limited)

1. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71997720, "fields": ["id", "entry_number", "date_filed", "description", "recap_documents"], "order_by": "-date_filed,-entry_number"}, num_results=20)`
   - **Result:** Failed with Pydantic validation error (`order_by` accepts a single field key such as `-entry_number` or `-id`, not a comma-separated pair).
2. `search(type="r", court="nysd", party_name="Perplexity AI")`
   - **Result:** Succeeded (7 results). Returned S.D.N.Y. RECAP dockets involving Perplexity AI, all currently open (`dateTerminated: null`), including *Cable News Network Inc v. Perplexity AI, Inc.* (`1:26-cv-04427`, docket `73402641`, assigned to Judge Preska), *The New York Times Co. v. Perplexity AI, Inc.* (`1:25-cv-10106`, docket `71997720`), *Chicago Tribune Co. v. Perplexity AI, Inc.* (`1:25-cv-10094`, docket `71996467`, assigned to Judge Preska), *Reddit, Inc. v. SerpApi LLC* (`1:25-cv-08736`, docket `71720563`), *Encyclopaedia Britannica, Inc. v. Perplexity AI, Inc.* (`1:25-cv-07546`, docket `71313411`), and *Dow Jones & Co., Inc. v. Perplexity AI, Inc.* (`1:24-cv-07984`, docket `69280523`).
3. `search(type="o", court="nysd", q=""Perplexity AI"")`
   - **Result:** Failed (`HTTP 429` rate limit exceeded, 300/hour).
4. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71997720, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-entry_number"}, num_results=15)`
   - **Result:** Succeeded (total count 156). Returned unnumbered (`entry_number: null`) docket entries first due to null-first descending ordering, confirming reassignment to Judge Preska (Dec. 29, 2025) and the Nov. 12, 2026 Interim Pretrial Conference minute entry.
5. `call_endpoint(endpoint_id="docket-entries", query={"docket": 69280523, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-entry_number"}, num_results=15)`
   - **Result:** Succeeded (total count 277). Returned unnumbered minute/clerk entries in *Dow Jones v. Perplexity AI*.
6. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71313411, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-entry_number"}, num_results=15)`
   - **Result:** Failed (`HTTP 429` rate limit exceeded).
7. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71997720, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-id"}, num_results=15)`
   - **Result:** Succeeded. Confirmed Entry #104 (`2026-11-25`) is the most recent docket entry in *NYT v. Perplexity AI* as of December 1, 2026 (matching snapshot `2026-11-28.json`), with entries 95–104 carrying empty descriptions on RECAP.
8. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71996467, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-id"}, num_results=15)`
   - **Result:** Succeeded. Retrieved latest docket entries in companion case *Chicago Tribune Co. v. Perplexity AI, Inc.*, including the full docket text of Entry #94 (`2026-11-25`), Judge Preska's Order directing Perplexity by December 7, 2026 to answer Plaintiffs' written questions and produce the October 15 Production in full and search-term hits from the November 4 Production (and directing the Clerk to docket the same order in *NYT v. Perplexity AI*, `25-CV-10106`, corresponding to Entry #104).
9. `call_endpoint(endpoint_id="docket-entries", query={"docket": 71313411, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-id"}, num_results=15)`
   - **Result:** Failed (`HTTP 429` rate limit exceeded).
10. `call_endpoint(endpoint_id="docket-entries", query={"docket": 69280523, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-id"}, num_results=10)`
    - **Result:** Succeeded. Retrieved latest entries through Entry #231 (`2026-11-06`) in *Dow Jones v. Perplexity AI*, showing Judge Failla's Oct. 29, 2026 Sealed Order granting Dow Jones's follow-on motion to compel and Oct. 30 / Nov. 6, 2026 orders authorizing Perplexity to share those discovery rulings and underlying productions with *The New York Times*, *Chicago Tribune*, and *Britannica*.
11. `call_endpoint(endpoint_id="docket-entries", query={"docket": 73402641, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-id"}, num_results=10)`
    - **Result:** Failed (`HTTP 429` rate limit exceeded).

## 3. Web Searches (`google_web_search`, 4 total)

1. `"Perplexity AI" copyright lawsuit "Dow Jones" OR "Britannica" OR "New York Times" ruling OR settlement 2025 2026`
   - **Result:** Confirmed no merits judgment or settlement in *Dow Jones*, *Britannica*, or *New York Times* v. *Perplexity AI* through late November 2026; noted Judge Failla's Aug. 21, 2025 order denying dismissal/transfer in *Dow Jones* and July/Oct. 2026 discovery milestones.
2. `"AI copyright" settlements OR "summary judgment" 2025 2026 Anthropic OpenAI Perplexity`
   - **Result:** Returned context on 2025–2026 AI copyright litigation outcomes, including Judge Alsup's June 2025 mixed summary judgment ruling and the subsequent $1.5B class settlement in *Bartz v. Anthropic* (final approval July 20, 2026), *In re OpenAI Copyright Infringement Litigation* MDL 3143 summary judgment briefing completion (Nov. 2026), *Kadrey v. Meta*, and the Third Circuit's affirmance in *Thomson Reuters v. Ross Intelligence*.
3. `"Perplexity" "Publishers' Program" OR publisher licensing deals OR valuation funding 2025 2026`
   - **Result:** Returned factual background on Perplexity's ad-sharing *Publishers' Program* (TIME, Fortune, Der Spiegel, LA Times, Gannett), its $42.5M *Comet Plus* publisher revenue-sharing pool (Aug. 2025), Getty Images licensing deal (Oct. 2025), and 2025–2026 funding/valuation rounds.
4. `"New York Times" AI licensing deal Amazon OR OpenAI OR Microsoft 2025 2026`
   - **Result:** Returned factual background on The New York Times Company's May 29, 2025 multi-year AI licensing agreement with Amazon (reported at ~$20–$25M/year covering *The Times*, *NYT Cooking*, and *The Athletic* for model training and real-time Alexa summaries/excerpts) and confirmed ongoing litigation with no settlement in *NYT v. OpenAI & Microsoft*.
