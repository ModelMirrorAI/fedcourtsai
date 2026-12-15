# Retrieval log — `gemini-judge` (`scotus/9026000515`, `evt-petition-disposition`, `20261215T154502Z`)

## 1. Local `fedcourts` CLI & statpack reconstruction
- `uv run fedcourts paths --court scotus --docket 9026000515 --event evt-petition-disposition --role evaluator` — resolved cell paths (no corpus HTTP reads).
- `uv run fedcourts statpack-at data/cases/scotus/9026000515/record/blinded/codex-baseline/ --ref HEAD --out-dir /tmp/statpack-at/codex-baseline` and `uv run fedcourts statpack-at data/cases/scotus/9026000515/record/blinded/codex-baseline/ --ref HEAD --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/codex-baseline` — reconstructed prediction-time statpack build `a0d62ae61654bc0a58a6437b888a34a2a248cb94` (`sha256:43224abac2bb0f0345ecf1f208a4c5c1229f4514030d2604ba6ab51a139bed19`, landed `2026-11-23T06:02:06+00:00`), shared by all three candidates, to verify their quoted base-rate cuts (`cafc` `n=888`, `relist_bucket=0` `n=10,311`, `amicus=0` `n=11,215`, `sal-v8`/`sal-v9` baseline reached `5.18%`).
- No `fedcourts query` calls were needed because `outcome.json`, the staged record, `statpack-at`, and CourtListener settled every candidate claim.

## 2. CourtListener MCP lookups (verifying candidates' lower-court citations)
- `mcp_courtlistener_search_document` (`opinion_id=9383092`, `query="Rakas"`, `snippet_size=600`) — verified `codex-baseline`'s citation to Judge Hertling's March 29, 2023 Court of Federal Claims opinion (*Jones VI*), pp. 43–44 & n.22 (`Rakas v. Illinois`, `439 U.S. 128, 143 n.12 (1978)`), beyond the staged `appendix.txt` 150,000-character cap.
- `mcp_courtlistener_search_document` (`recap_document_id=265550302`, `query="Rakas"`, `snippet_size=600`) — verified `gemini-baseline`'s RECAP document reference (`ECF No. 209`, March 29, 2023) for the same *Rakas* passage.
- `mcp_courtlistener_search` (`type="o"`, `citation="171 Fed. Cl. 576"`) — `0` opinion-index results (`Jones VII` is cited at `App. 3a` of `appendix.txt`).
- `mcp_courtlistener_search` (`type="o"`, `citation="809 F.3d 564"`) — located *Jones v. Norton*, `809 F.3d 564` (10th Cir. 2015) (`opinion_id=3166148`).
- `mcp_courtlistener_search` (`type="r"`, `court="uscfc"`, `docket_number="1:13-cv-00227"`, `entry_date_filed_after="2024-05-01"`, `entry_date_filed_before="2024-06-30"`) — verified CFC docket `7503339` May 7, 2024 judgment entry (`ECF No. 269`).
- `mcp_courtlistener_search_document` (`opinion_id=3166148`, `query="handed"`, `snippet_size=400`) and (`opinion_id=3166148`, `query="autopsy"`, `snippet_size=400`) — cross-checked `App. 5a` and `Pet. 8 n.3` against the Tenth Circuit record, confirming Todd Murray was right-handed (not left-handed) and underwent only an external physical examination rather than an autopsy.
- `mcp_courtlistener_search_document` (`recap_document_id=265550302`, `query="790 F.3d"`, `snippet_size=400`) and `mcp_courtlistener_search` (`type="o"`, `citation="790 F.3d 1000"`) — verified `gemini-baseline`'s citation to *Ute Indian Tribe v. Utah*, `790 F.3d 1000` (10th Cir. 2015) (panel: Hartz, Gorsuch, Moritz), cited in *Jones VI*.

## 3. Web searches
- None (`web_search` not called).
