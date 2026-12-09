# Evaluator Retrieval Log (`gemini-judge`, `20261209T154529Z`)

## Local CLI helpers (no corpus query egress)

1. `uv run fedcourts paths --court scotus --docket 9026000561 --event evt-petition-disposition --role evaluator`
   - Confirmed cell paths (`case_id: scotus/9026000561`, `event.yaml`, `outcome.json`). No `ranged corpus reads` transfer line.
2. `uv run fedcourts statpack-at data/cases/scotus/9026000561/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
   - Rebuilt historical statpack build `ca0c9e1a49e292692bdc5b092cd9f868561169b8` (`sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`, landed `2026-11-09T14:37:29+00:00`), shared by all three candidates' frozen `context.statpack_digest`, to verify each candidate's cited statpack figures against the build in force at prediction time (`20261113T010844Z`). No `ranged corpus reads` transfer line.
3. No `uv run fedcourts query` or `uv run fedcourts open-events` calls were needed (`petition.txt` staged the complete 88-page petition and bound Appendices A–G).

## CourtListener MCP

1. `search_document(opinion_id=11132123, query="corrective action plan", snippet_size=400)`
   - Checked the opinion ID cited by `gemini-baseline` and `codex-baseline` for *Ashraf v. DEA*; returned `"No text is available for this document."` (cluster re-ingested on CourtListener on `2026-11-29` under updated sub-opinion IDs).
2. `search(type="o", citation="153 F.4th 1161", num_results=3, fields=["caseName", "court", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Verified *Sualeh Ashraf v. United States Drug Enforcement Administration*, `153 F.4th 1161` (`cluster_id: 10665536`, `ca11`, filed `2025-09-03`), confirming Judge Abudu's lead opinion (`id: 11613812`) and Judge Tjoflat's concurrence (`id: 11613813`) on the Order to Show Cause / hearing-right framework.
3. `search_document(opinion_id=[11613812, 11613813], query="corrective", snippet_size=350)`
   - Checked whether full text was indexed on the re-ingested sub-opinion IDs (`"No text is available for this document."`; search snippets and `petition.txt` quotations confirmed the candidates' characterization).
4. `search(type="o", court="cadc", q=""Rule 36(e)(2)" "unpublished"", num_results=5, fields=["caseName", "dateFiled", "snippet"])`
   - Returned `0` results under that exact phrase pairing.
5. `search(type="o", court="cadc", q=""In re Grant" "unpublished" "binding"", num_results=3, fields=["caseName", "citation", "dateFiled", "snippet"])`
   - Verified *In re Grant*, `635 F.3d 1227` (D.C. Cir. Feb. 22, 2011), confirming `gemini-baseline`'s legal proposition that unpublished D.C. Circuit dispositions under D.C. Cir. Rule 36(e)(2) do not bind future D.C. Circuit panels.

## Web search (`websearch` MCP)

1. `web_search(query=""Rule 36(e)(2)" D.C. Circuit unpublished dispositions precedential", max_results=3)`
   - Verified D.C. Circuit Handbook XII.A and Circuit Rule 36(e)(2) text confirming that unpublished D.C. Circuit dispositions reflect that the panel sees no precedential value adding to published precedent.
