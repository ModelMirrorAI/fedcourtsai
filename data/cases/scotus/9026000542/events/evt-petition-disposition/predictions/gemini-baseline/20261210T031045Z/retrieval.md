# External Retrieval Log

## Temporal Regime

- **Mode:** `forward` (`context.json`: `mode = "forward"`, `cutoff = null`, `decided_before = null`, `snapshot_date = "2026-12-10"`).
- **Compliance:** No retrieval call searched for this case (`scotus/9026000542`, `No. 26-542`, or *Hall v. Eastern Panhandle Anesthesia Associates*), its disposition, or any external prediction or commentary about it. All case facts were read solely from the provisioned directory `data/cases/scotus/9026000542/record/`.

## 1. Local Corpus CLI Queries (`uv run fedcourts query`)

1. **`uv run fedcourts query --court scotus --citation "601 U.S. 472" --limit 5`**
   - **Transfer stderr:** `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - **Result:** Returned 0 rows with the CLI note that only 195 SCOTUS corpus rows populate the reporter `citations` column and directing single-case citation lookups to the CourtListener MCP server.
   - **Impact on forecast:** Prompted verification of *Smith v. Spizzirri*, 601 U.S. 472 (2024), via CourtListener MCP instead.

2. **`uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`**
   - **Transfer stderr:** `ranged corpus reads: 6 GET(s), 1572864 byte(s)`
   - **Result:** Returned 5 recent 2020s resolved SCOTUS rows (`26A795`, and four additional recent OT2026 denied rows), confirming live OT2026 docket structure, zero-amicus/unrequested-response denial patterns, and schema conventions in the corpus.
   - **Impact on forecast:** Confirmed consistency with the aggregate OT2017–OT2026 base-rate tables in `metrics/statpack.md` and `record/context.json` (`cert_anchor` and `cert_amicus_line`).

## 2. CourtListener MCP Queries

1. **`mcp_courtlistener_search(type="o", citation="173 F.4th 64", num_results=5)`**
   - **Result:** Confirmed `Geneva Enterprises, LLC v. Aaron Chavez`, 173 F.4th 64 (4th Cir. Apr. 10, 2026) (`cluster_id: 10841487`, `opinion_id: 11815346`), authored by Judge King on interlocutory appellate jurisdiction over arbitration-stay orders under 9 U.S.C. § 16.
   - **Impact on forecast:** Verified that the sole precedent cited by the Fourth Circuit's June 23, 2026 unpublished opinion (`173 F.4th at 71`) is a recent, published Fourth Circuit decision governing interlocutory arbitration-stay appeals under the FAA.

2. **`mcp_courtlistener_search_document(opinion_id=11815346, query="stay", snippet_size=350)`**
   - **Result:** Returned `"No text is available for this document"` on CourtListener's full-text endpoint for that recently ingested F.4th opinion; the search snippet already confirmed the interlocutory arbitration-stay posture.
   - **Impact on forecast:** No gap created; the Fourth Circuit's proposition (`173 F.4th at 71`, applying 9 U.S.C. § 16(b) directly) is unambiguous from `decision-below.txt` and statutory text.

3. **`mcp_courtlistener_search(type="o", court="scotus", q=""Smith v. Spizzirri"", num_results=5)`**
   - **Result:** Confirmed *Smith v. Spizzirri*, 601 U.S. 472 (May 16, 2024) (`cluster_id: 9502724`, `opinion_id: 9969337`, Sotomayor, J.), holding that 9 U.S.C. § 3 requires a stay rather than dismissal when a party requests a stay pending arbitration and emphasizing that § 16(b) bars immediate appellate review of interlocutory arbitration stays.
   - **Impact on forecast:** Reinforced that 9 U.S.C. § 16(b)'s bar on interlocutory appeals of arbitration stays is recently reaffirmed, unanimous Supreme Court doctrine, leaving zero doctrinal appetite for Petitioner's attempt to bypass § 16(b) and Rule 54(b).

## 3. Web Search (`mcp_websearch_web_search`)

- **Calls made:** None (`0` calls). The provisioned filings (`petition.txt`, `appendix.txt`, `decision-below.txt`, `lower-court-docket.txt`, `questions-presented.txt`), docket snapshot (`2026-12-10.json`), committed statpack (`metrics/statpack.md`), and CourtListener MCP verification provided a complete record without needing open-web search.
