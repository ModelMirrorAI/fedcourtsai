# Retrieval Log — `gemini-judge` (`20261215T154502Z`)

Lookups executed beyond the provisioned case inputs (`record/` and `events/evt-petition-disposition/`):

- **Base-rate / historical statpack verification:**
  - Read `metrics/statpack.md` for current statpack context.
  - Ran `uv run fedcourts statpack-at` for `gemini-baseline`, `codex-baseline`, and `claude-baseline` (`--ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/<alias>`), reconstructing prediction-time statpack build `00ea7cdbd8989e73b87639116ddb40db43645fd1` (`sha256:d005407bc5e0e7667224a404346e1bcb4502721df88b4e2ef618d8f8484c0767`, landed `2026-11-25T15:04:30+00:00`) and verifying all three candidates' cited cohort denominators and historical counts against that build.
- **CourtListener MCP lookups:**
  - `courtlistener.search` (`type="o"`, `court="ca4"`, `case_name="Almonor"`, `num_results=5`) — returned 0 indexed opinion rows (`count: 0`); the full Fourth Circuit unpublished per curiam opinion (No. 24-4022, Dec. 16, 2025) was verified directly from `record/documents/appendix.txt` (App. 1a–15a).
  - `courtlistener.read_document` (`opinion_id=11343328`, chunks `0`, `1`, `2`, `3`, `31,815` chars) — read the full slip opinion of *Abouammo v. United States*, 608 U.S. 597 (decided June 11, 2026; revised June 16, 2026) ([view on CourtListener](https://www.courtlistener.com/opinion/11343328/opinion/)) to verify the candidates' characterizations of its holdings, footnote 3 reservation of statutory venue provisions, and citation of *Whitfield*'s overt-act conspiracy venue rule.
- **Corpus query CLI / web search:**
  - No `fedcourts query` / `fedcourts open-events` calls and no web searches were run.
