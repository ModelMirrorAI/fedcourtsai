# Retrieval Log

## 1. CourtListener MCP Calls Attempted

All five CourtListener MCP lookups attempted during this run were rejected upstream with HTTP 429 rate-limit throttling (`Rate limit exceeded: 300/hour. Expected available in 1616–1617 seconds`):

1. `mcp_courtlistener_get_endpoint_item` — `endpoint_id="dockets"`, `item_id=75385786`, `fields=["id", "case_name", "date_filed", "date_last_filing", "date_terminated", "assigned_to_str"]`
   - **Result:** Error HTTP 429 (`Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1617 seconds.`).
2. `mcp_courtlistener_search` — `type="d"`, `party_name="Encyclopaedia Britannica"`, `filed_after="2023-01-01"`, `fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "suitNature", "cause", "assignedTo"]`
   - **Result:** Error HTTP 429 (`Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1616 seconds.`).
3. `mcp_courtlistener_search` — `type="d"`, `party_name="Anthropic"`, `q="copyright OR 820 OR DMCA"`, `fields=["docket_id", "caseName", "court_id", "docketNumber", "dateFiled", "dateTerminated", "assignedTo", "cause", "suitNature"]`
   - **Result:** Error HTTP 429 (`Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1616 seconds.`).
4. `mcp_courtlistener_search` — `type="o"`, `case_name="Thomson Reuters"`, `q="Ross Intelligence"`, `fields=["cluster_id", "caseName", "court_id", "dateFiled", "citation", "judge", "snippet"]`
   - **Result:** Error HTTP 429 (`Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1616 seconds.`).
5. `mcp_courtlistener_search` — `type="o"`, `case_name="Anthropic"`, `fields=["cluster_id", "caseName", "court_id", "dateFiled", "citation", "judge", "snippet"]`
   - **Result:** Error HTTP 429 (`Request was throttled. Rate limit exceeded: 300/hour. Expected available in 1616 seconds.`).

## 2. Corpus CLI Lookups

- None (`uv run fedcourts paths --court "ded" --docket "75385786" --event "evt-order-trial-judgment" --role predictor` was executed solely to resolve case paths; no `fedcourts query` or `fedcourts open-events` calls were made).

## 3. Web Searches (`google_web_search`)

Because this cell runs in `forward` mode and CourtListener MCP was rate-limited, seven targeted web searches were executed on parallel AI copyright litigation and controlling Third Circuit / District of Delaware precedent (explicitly excluding forecast and prediction-market domains):

1. **Query:** `"Bartz v. Anthropic" settlement OR "summary judgment" -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Summary of *Bartz v. Anthropic PBC* (No. 3:24-cv-05417, N.D. Cal.): June 23, 2025 split summary-judgment order (fair use for LLM training; no fair use for retaining pirated "central library" copies), followed by a $1.5 billion class settlement agreed in August/September 2025 and granted final approval on July 20, 2026.
2. **Query:** `"Concord Music" "Anthropic" settlement OR "summary judgment" OR dismiss -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Status of *Concord Music v. Anthropic I* (No. 5:24-cv-03811, N.D. Cal., cross-motions for summary judgment argued Oct. 21, 2026, pending with no settlement) and *Concord Music v. Anthropic II* (No. 5:26-cv-00880, N.D. Cal., Nov. 4, 2026 partial dismissal order and Dec. 4, 2026 Third Amended Complaint).
3. **Query:** `"Thomson Reuters" "Ross Intelligence" "Third Circuit" 2025 OR 2026 -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Summary of *Thomson Reuters Enterprise Centre GmbH v. Ross Intelligence Inc.* (No. 25-2153, 3d Cir.): Feb. 11, 2025 D. Del. summary-judgment opinion rejecting fair use on 2,243 Westlaw headnotes; May 23, 2025 § 1292(b) certification; Sept. 29, 2026 unanimous Third Circuit affirmance emphasizing commercial market substitution and AI training-data licensing markets (while noting Ross's tool was non-generative); Dec. 2, 2026 denial of rehearing.
4. **Query:** `"Encyclopaedia Britannica" "Perplexity" OR "OpenAI" copyright lawsuit -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Overview of Britannica's companion S.D.N.Y. actions: *Encyclopaedia Britannica, Inc. v. Perplexity AI, Inc.* (No. 1:25-cv-07546, filed Sept. 10, 2025) and *Encyclopaedia Britannica, Inc. v. OpenAI, Inc.* (No. 1:26-cv-02097, filed Mar. 13, 2026, stayed April 2026 pending consolidated MDL summary-judgment motions).
5. **Query:** `"Gregory B. Williams" "1404(a)" "Delaware" "Jumara" both incorporated -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Summary of Judge Gregory B. Williams's recent § 1404(a) rulings, specifically *Voxer, Inc. v. Google, LLC*, No. 1:25-cv-00873-GBW (D. Del. Dec. 14, 2026), denying transfer to N.D. Cal. under *Jumara* where both plaintiff and defendant are incorporated in Delaware and affording paramount deference to plaintiff's Delaware forum choice.
6. **Query:** `"Anthropic" copyright settlement OR transfer "Reddit" OR "publisher" 2025 OR 2026 -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Additional details on *Bartz v. Anthropic* July 2026 final approval / Dec. 2026 payout distribution (author/publisher split) and *Reddit v. Anthropic* (Sept. 2026 denial of dismissal on implied-in-fact contract scraping claims).
7. **Query:** `"Encyclopaedia Britannica" "Perplexity" "motion to dismiss" OR settlement 2026 -fedcourtsai -metaculus -polymarket -kalshi`
   - **Returned:** Procedural update on *Encyclopaedia Britannica v. Perplexity AI* (S.D.N.Y.): no settlement as of Dec. 2026, active RAG discovery ordered Sept. 2026, and oral argument on Rule 12(b)(6) motion to dismiss scheduled Dec. 4, 2026 for Feb. 12, 2027.
