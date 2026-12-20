# Retrieval Log — `gemini-judge` (`20261217T154404Z`)

No corpus queries (`fedcourts query` / `fedcourts open-events`), CourtListener MCP lookups, or web searches were performed during evaluation.

To verify each candidate's cited `sal-v3` base-rate figures against the statpack build in force at prediction time (`20260816T111104Z`), ran local git-history reconstruction via `fedcourts statpack-at`:

- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` → build `ab6fb84c09a602f661fc4b436c922fdc8de9c7fc` (`sha256:f8abdb31530370551ced5a16ef3db2ecf512b450e040799d9ec5d03b7b9f48c4`)
- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` → build `ab6fb84c09a602f661fc4b436c922fdc8de9c7fc`
- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` → build `ab6fb84c09a602f661fc4b436c922fdc8de9c7fc`

All other grading relied solely on the provisioned cell record (`event.yaml`, `outcome.json`, `record/context.json`, `record/snapshots/2026-12-17.json`, `record/documents/`, `record/blinded/`) and `metrics/statpack.md`.
