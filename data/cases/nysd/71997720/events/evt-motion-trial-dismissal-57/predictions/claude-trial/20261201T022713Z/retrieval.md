# Retrieval beyond the provisioned inputs

All via the CourtListener MCP server; no web search, no corpus query.

1. `call_endpoint` docket-entries, docket 71997720 (this case), newest first — to see whether entries 95–104 (blank in the snapshot) had descriptions. They are still blank; no ruling on the motion visible.
2. `search` (type rd, S.D.N.Y., case name "Perplexity", motion-to-dismiss terms) — returned the briefing in this case, the Chicago Tribune case (docket 71996467), the Britannica case (71313411) and a CNN case (73402641). Identified sibling motions; no ruling among results.
3. `call_endpoint` docket-entries, docket 71313411 (Britannica v. Perplexity), newest first — recent entries are discovery and sealing orders; no decision on the motion to dismiss there.
4. `call_endpoint` docket-entries, docket 71996467 (Chicago Tribune v. Perplexity), newest first — the Nov 25, 2026 entry is a discovery order also to be docketed in this case, which explains entry 104 here; no ruling on the consolidated motion.
5. `search` (type rd) restricted to docket 71313411 for opinion/motion-to-dismiss entries — showed the motion there still pending with the same supplemental-authority notices; no ruling.
6. `search` (type o) for opinions on Perplexity / volitional conduct / RAG since June 2025 — zero results.
