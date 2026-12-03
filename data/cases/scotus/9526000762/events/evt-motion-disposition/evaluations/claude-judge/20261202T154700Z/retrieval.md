# Retrieval log

- No corpus query, CourtListener lookup or web search.
- Read the committed `metrics/statpack.md` (interim docket section, applicant-class table) and `metrics/statpack.json` (`interim.terms`) to check the candidates' base-rate figures.
- `uv run fedcourts statpack-at data/cases/scotus/9526000762/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` resolved build `81baa3c7cb09` (digest `sha256:76409158...`, the digest all three candidates recorded; no alternative). Used to check the per-Term `unparsed` and `finer_*` counts.
- `git log` on this event's `outcome.json` only, to date its first commit (2026-12-02T05:07:08Z) for the leakage check.
