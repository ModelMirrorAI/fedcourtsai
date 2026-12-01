# Retrieval log

1. CourtListener MCP `search` (type r, q `"X.AI" Grok`, filed after 2026-01-01, newest first, 40 results): returned the list of related xAI/Grok dockets (the W.D. Ark. Doe cases before Judge Brooks, the N.D. Cal. cases, the JPML docket MDL No. 3205). Metadata only.
2. CourtListener MCP `search` (type r, court jpml, q `Grok`): returned MDL No. 3205 (docket 74927317) plus unrelated hits.
3. CourtListener MCP `call_endpoint` docket-entries for docket 74767532 (this case), newest 8: same entries as the snapshot; entries 30–33 carry no description. Nothing deciding the event.
4. CourtListener MCP `call_endpoint` docket-entries for docket 74927317 (JPML MDL No. 3205), newest 10: briefing closed 2026-11-06, related-action notices through 2026-11-16; no transfer order yet.

No corpus lookups, no web searches.
