# Retrieval Log

## Corpus Lookups

- None (`corpus/corpus.db` was not staged locally; base rates were read directly from the committed `metrics/statpack.md` and `metrics/statpack.json`).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca9", case_name="International Partners for Ethical Care", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Returned 2 Ninth Circuit opinion clusters:
     - `International Partners for Ethical Care Inc v. Inslee`, `146 F.4th 840` (`cluster_id: 10641209`, `dateFiled: "2025-07-25"`, `opinion_id: 11846673` — the panel opinion already provisioned in `record/documents/decision-below.txt`).
     - `International Partners for Ethical Care Inc v. Ferguson`, `161 F.4th 604` (`cluster_id: 10748295`, `dateFiled: "2025-12-05"`, `opinion_id: 11839830` [Judge VanDyke's dissent from denial of rehearing en banc] and `opinion_id: 11839831`).
2. `mcp_courtlistener_read_document(opinion_id=11839831)`
   - Attempted to read the text of Judge Tung's December 5, 2025 dissent from denial of rehearing en banc (which had been truncated by the 150,000-character pipeline cap in `record/documents/petition.txt`).
   - Returned `{"doc_type": "opinion", "doc_id": 11839831, "error": "No text is available for this document."}`.

## Web Searches

- None.
