# Retrieval Log

Mode: `forward` (`snapshot_date`: `2026-11-26`). No corpus base-rate or `fedcourts query` / `open-events` lookups were performed (`uv run fedcourts paths` was run solely to resolve local paths). Below is every external retrieval call attempted during this run and what returned:

## CourtListener MCP Calls

1. **`mcp_courtlistener_get_endpoint_schema(endpoint_id="docket-entries")`**
   - Returned the REST schema and valid filter/field names for the `docket-entries` endpoint.
2. **`mcp_courtlistener_read_document(recap_document_id=501492948)`**
   - Attempted to fetch extracted text for Docket Entry 52 (`Order Denying SpaceXAI's Motion to Transfer Without Prejudice`, filed Nov. 13, 2026), which had empty `plain_text` in the snapshot. Returned an error: `"No text is available for this document."`
3. **`mcp_courtlistener_search(q='"Pace the Frontier"', type="r")`**
   - Searched RECAP dockets/filings for `"Pace the Frontier"` to identify any companion or parallel suits. Returned 2 results (an unrelated docket mentioning the phrase in a filing and `Buist v. Anthropic, PBC`); no companion antitrust suits surfaced.
4. **`mcp_courtlistener_search(court="cand", judge="Cousins", q='"Sherman Act" "15 U.S.C."', type="o")`**
   - Searched N.D. Cal. opinions by Judge Nathanael M. Cousins addressing Sherman Act claims. Returned 2 results, including *Oracle America, Inc. v. CedarCrestone, Inc.*, 938 F. Supp. 2d 895 (N.D. Cal. 2013) (`opinion_id=8707670`).
5. **`mcp_courtlistener_call_endpoint(endpoint_id="docket-entries", query={"docket": 74816200, "entry_number": {"gt": 50}, "fields": ["id", "entry_number", "date_filed", "description"], "order_by": "-entry_number"})`**
   - Checked live docket entries after Entry 50 on `cand/74816200`. Returned 7 entries (Entries 51 through 57, latest filed `2026-11-24`), confirming no post-snapshot filings or disposition orders exist as of December 1, 2026.
6. **`mcp_courtlistener_search(court="cand", judge="Cousins", q='"Bell Atlantic Corp. v. Twombly" "Section 1"', type="o")`**
   - Searched Judge Cousins opinions citing both *Twombly* and `"Section 1"`. Returned 0 results.
7. **`mcp_courtlistener_read_document(opinion_id=8707670, chunk_index=0)`**
   - Read chunk 0 of Judge Cousins's opinion in *Oracle America, Inc. v. CedarCrestone, Inc.*, 938 F. Supp. 2d 895 (N.D. Cal. 2013), dismissing Sherman Act § 1 counterclaims with leave to amend.
8. **`mcp_courtlistener_search(court="cand", q='"Rose v. SpaceXAI" OR "Skaggs v. X.AI"', type="o")`**
   - Searched N.D. Cal. opinions for the two unpublished arbitration/transfer orders cited in SpaceXAI's reply brief (ECF 49). Returned 0 indexed opinion results.
9. **`mcp_courtlistener_search(court="ca9", q='"In re Musical Instruments" "Twombly" "plus factors"', type="o", fields=["caseName", "citation", "dateFiled", "cluster_id"])`**
   - Searched Ninth Circuit Section 1 conspiracy pleading precedent. Returned 2 results: *Ramsey v. National Ass'n of Music Merchants, Inc.* (*In re Musical Instruments*), 798 F.3d 1186 (9th Cir. 2015) (`cluster_id=2830343`), and *D'Augusta v. American Petroleum Institute*, 117 F.4th 1094 (9th Cir. 2024) (`cluster_id=10118661`).
10. **`mcp_courtlistener_search(court="scotus", q='"Professional Engineers" "assumption that competition itself is unreasonable"', type="o", fields=["caseName", "citation", "dateFiled", "cluster_id"])`**
    - Verified Supreme Court horizontal-restraint precedent, returning 3 results including *National Society of Professional Engineers v. United States*, 435 U.S. 679 (1978) (`cluster_id=109833`), and *NCAA v. Board of Regents*, 468 U.S. 85 (1984).
11. **`mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=10118661, fields=["id", "case_name", "date_filed", "sub_opinions"])`**
    - Retrieved cluster metadata and sub-opinion IDs (`11633971`, `10585262`) for *D'Augusta v. American Petroleum Institute*, 117 F.4th 1094 (9th Cir. 2024).
12. **`mcp_courtlistener_read_document(opinion_id=10585262, chunk_index=[0, 1, 2])`**
    - Attempted to read *D'Augusta* sub-opinion `10585262`. Returned `"No text is available for this document."`
13. **`mcp_courtlistener_read_document(opinion_id=11633971, chunk_index=[0, 1])`**
    - Attempted to read *D'Augusta* sub-opinion `11633971`. Returned `"No text is available for this document."`
14. **`mcp_courtlistener_search(court="ca9", q='"Noerr-Pennington" "Sherman Act" "Twombly"', type="o", fields=["caseName", "citation", "dateFiled", "cluster_id"])`**
    - Searched Ninth Circuit *Noerr-Pennington* / Sherman Act authorities. Returned 6 results, including *ILWU v. ICTSI Oregon, Inc.*, 863 F.3d 1178 (9th Cir. 2017), *D'Augusta*, 117 F.4th 1094 (9th Cir. 2024), and *Coalition for ICANN Transparency, Inc. v. VeriSign, Inc.*, 611 F.3d 495 (9th Cir. 2010).
15. **`mcp_courtlistener_search(court="cand", q='"OpenAI" OR "Anthropic" "compel arbitration"', type="o", fields=["caseName", "citation", "dateFiled", "cluster_id"])`**
    - Searched N.D. Cal. opinions on consumer motions to compel arbitration (query returned 228 general N.D. Cal. arbitration opinions due to boolean operator precedence).
16. **`mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=2830343, fields=["id", "case_name", "date_filed", "sub_opinions"])`**
    - Retrieved cluster metadata and sub-opinion IDs for *In re Musical Instruments*, 798 F.3d 1186 (9th Cir. 2015).
17. **`mcp_courtlistener_read_document(opinion_id=2830343, chunk_index=0)`**
    - Read chunk 0 of *In re Musical Instruments & Equipment Antitrust Litigation*, 798 F.3d 1186 (9th Cir. 2015), addressing *Twombly* pleading standards and plus-factors in horizontal Section 1 suits.

## Web Searches (`google_web_search`)

18. **`google_web_search(query='"We Must Pace the Frontier" Anthropic OpenAI antitrust')`**
    - Returned factual background on the September 12, 2026 *"We Must Pace the Frontier"* essay, the same-day executive endorsements, and the filing of *Buist v. Anthropic, PBC*. No third-party forecasts surfaced.
19. **`google_web_search(query='"Buist v. Anthropic" "26-cv-10693"')`**
    - Returned factual status summaries of *Buist v. Anthropic, PBC* (confirming the December 11, 2026 response deadline, the November 13 and November 24 orders, and the November 30, 2026 publication of *"We Must Pace the Frontier, Part 2"*). No third-party forecasts surfaced.
20. **`google_web_search(query='"We Must Pace the Frontier, Part 2" Amodei November 2026')`**
    - Returned factual summaries of the November 30, 2026 follow-up essay proposing five principles for federal frontier AI legislation and announcing Anthropic's unilateral six-week pretraining delay to January 2027.
21. **`google_web_search(query='"Buist v. Anthropic" "November 13, 2026" "without prejudice" Cousins')`**
    - Returned factual reporting confirming Judge Cousins's November 13, 2026 denial without prejudice of SpaceXAI's motion to transfer/compel arbitration (ECF 52) and November 24, 2026 order striking SpaceXAI's discovery motion without prejudice (ECF 57).
22. **`google_web_search(query='"D'Augusta v. American Petroleum Institute" "117 F.4th 1094"')`**
    - Returned legal summaries of *D'Augusta v. American Petroleum Institute*, 117 F.4th 1094 (9th Cir. 2024), confirming affirmance of dismissal with prejudice of consumer Section 1 output-restriction claims, including under *Twombly* where public/political statements had obvious alternative explanations.
