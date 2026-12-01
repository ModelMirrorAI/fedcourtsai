# Retrieval Log (`nysd/69280523` / `evt-order-trial-judgment`)

Mode: `forward` (`snapshot_date: 2026-11-30`). Below is every external retrieval call and local CLI lookup attempted beyond reading the provisioned files in `data/cases/nysd/69280523/`.

## Local CLI Calls

1. `uv run fedcourts paths --court "nysd" --docket "69280523" --event "evt-order-trial-judgment" --role predictor`
   - **Result**: Resolved `case_id` (`nysd/69280523`), `corpus` (`corpus/corpus.db`), and `event` path.
2. `uv run fedcourts corpus status` (and `uv run fedcourts --help`)
   - **Result**: `corpus` subcommand does not exist (exit code 2); help output confirmed CLI subcommands (`validate`, `paths`, etc.). Did not run `fedcourts query` or `open-events` (`used_corpus_query: false`).

## CourtListener MCP Calls

1. `mcp_courtlistener_call_endpoint` — `endpoint_id="docket-entries"`, `query={"docket": 69280523, "entry_number__gt": 225, "fields": ["id", "entry_number", "date_filed", "description"]}`
   - **Result**: Returned entries 226–231 (latest dated `2026-11-06`), confirming no post-snapshot docket entries had been filed through December 1, 2026.
2. `mcp_courtlistener_read_document` — `recap_document_id=493580450` (Dkt. 203 public letter-response on motion to compel)
   - **Result**: Error `"No text is available for this document."`
3. `mcp_courtlistener_read_document` — `recap_document_id=498923563` (Dkt. 223 redacted opposition letter on motion to compel)
   - **Result**: Error `"No text is available for this document."`
4. `mcp_courtlistener_search` — `type="o"`, `filed_after="2025-01-01"`, `q=""Perplexity AI" OR ("fair use" AND ("RAG" OR "retrieval-augmented" OR "answer engine" OR "large language model"))"`, `num_results=20`
   - **Result**: Returned 7 opinions, including *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc.*, No. 25-2153 (3d Cir. Sept. 30, 2026) (`opinion_id=11456501`), *Amazon.com Services, LLC v. Perplexity AI, Inc.*, No. 26-1444 (9th Cir. Aug. 4, 2026) (`opinion_id=11407013`), and Judge Failla's published Rule 12 opinion in this action (`797 F. Supp. 3d 305`).
5. `mcp_courtlistener_read_document` — `opinion_id=11456501`, `chunk_index=0`, `chunk_size=12000`
   - **Result**: Returned background and procedural posture of *Thomson Reuters v. Ross Intelligence* (3d Cir. Sept. 30, 2026).
6. `mcp_courtlistener_read_document` — `opinion_id=11407013`, `chunk_index=0`, `chunk_size=12000`
   - **Result**: Returned background of *Amazon.com Services, LLC v. Perplexity AI, Inc.* (9th Cir. Aug. 4, 2026) regarding Perplexity's Comet AI shopping agent dispute.
7. `mcp_courtlistener_search` — `type="d"`, `filed_after="2025-01-01"`, `party_name="Perplexity AI"`, `num_results=20`
   - **Result**: Returned first 20 of 27 federal RECAP dockets involving Perplexity AI, identifying trailing S.D.N.Y. publisher/platform copyright actions (*Encyclopaedia Britannica*, 1:25-cv-07546; *Chicago Tribune*, 1:25-cv-10094; *The New York Times*, 1:25-cv-10106; *CNN*, 1:26-cv-04427) and subpoena enforcement litigation.
8. `mcp_courtlistener_search` — `type="o"`, `filed_after="2025-01-01"`, `q=""fair use" AND ("OpenAI" OR "Anthropic" OR "Meta Platforms" OR "Stability AI" OR "New York Times")"`, `num_results=20`
   - **Result**: Returned 6 opinions, including *Intercept Media, Inc. v. OpenAI, Inc.*, 767 F. Supp. 3d 18 (S.D.N.Y. 2025), and *Emmerich Newspapers, Inc. v. Particle Media, Inc.*, No. 25-60550 (5th Cir. Aug. 27, 2026) (`opinion_id=11428246`).
9. `mcp_courtlistener_read_document` — `opinion_id=11456501`, `chunk_index=[2, 3, 4]`, `chunk_size=12000`
   - **Result**: Returned the full fair-use analysis and affirmance of partial summary judgment for the publisher in *Thomson Reuters v. Ross Intelligence* (3d Cir. Sept. 30, 2026), including its distinction of *Bartz v. Anthropic* and *Kadrey v. Meta*.
10. `mcp_courtlistener_read_document` — `opinion_id=11428246`, `chunk_index=[0, 1, 2]`, `chunk_size=12000`
    - **Result**: Returned the Fifth Circuit's August 27, 2026 opinion in *Emmerich Newspapers, Inc. v. Particle Media, Inc.* regarding news-aggregator snippet/full-text copyright and fair-use issues.
11. `mcp_courtlistener_get_more_results` — `query_id="6bc051bd"`, `num_results=20`
    - **Result**: Returned the remaining 7 federal RECAP dockets involving Perplexity AI (including *Reddit, Inc. v. Perplexity AI, Inc.*, 1:25-cv-08736, S.D.N.Y., and two terminated N.D. Cal. trademark/commercial suits).
12. `mcp_courtlistener_call_endpoint` — `endpoint_id="docket-entries"`, `query={"docket": 71313411, "order_by": "-entry_number", "fields": ["entry_number", "date_filed", "description"]}`, `num_results=15`
    - **Result**: Returned unnumbered/conference entries in *Encyclopaedia Britannica, Inc. v. Perplexity AI, Inc.* (S.D.N.Y. 1:25-cv-07546), confirming active discovery through October 2026 before Judge Rochon and Magistrate Judge Cave.
13. `mcp_courtlistener_call_endpoint` — `endpoint_id="docket-entries"`, `query={"docket": 71997720, "order_by": "-entry_number", "fields": ["entry_number", "date_filed", "description"]}`, `num_results=15`
    - **Result**: Returned unnumbered/conference entries in *The New York Times Co. v. Perplexity AI, Inc.* (S.D.N.Y. 1:25-cv-10106), confirming active litigation before Judge Preska including an interim pretrial conference on November 12, 2026.

## Web Searches

1. `google_web_search` — `query=""Perplexity AI" copyright lawsuit settlement OR licensing "Dow Jones" OR "Britannica" OR "New York Times" OR "Nikkei" OR "Reddit""`
   - **Result**: Confirmed that none of Perplexity's major news/publisher copyright suits (*Dow Jones*, *NYT*, *Reddit*, *Britannica*, *Nikkei/Asahi*) had settled as of late 2026, and summarized Perplexity's Publishers' Program / Comet Plus revenue-sharing model.
2. `google_web_search` — `query=""Bartz v. Anthropic" OR "Kadrey v. Meta" OR "OpenAI" copyright summary judgment settlement 2025 2026"`
   - **Result**: Summarized the June 2025 partial summary judgment and July 2026 final approval of the $1.5B class settlement in *Bartz v. Anthropic*, the June 2025 partial summary judgment for Meta in *Kadrey v. Meta*, and pending summary judgment briefing in *In re OpenAI* (S.D.N.Y.).
3. `google_web_search` — `query=""Dow Jones" "Perplexity" "Failla" 2026 discovery OR "motion to compel" OR valuation OR "Publishers' Program""`
   - **Result**: Summarized public reporting on 2026 discovery disputes in *Dow Jones v. Perplexity AI* (founder email searches, Perplexity's "badgering/entrapment" discovery arguments, web-scraper discovery, and cross-case sharing of sealed orders) and Perplexity's 2026 commercial valuation and revenue growth.
