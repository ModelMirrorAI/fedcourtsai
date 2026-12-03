# Evaluator Retrieval Log (`gemini-judge`, `20261203T154745Z`)

## Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> resolved `sha256:fd5663458ec5695c511036676871c8b9ac6fc89a4340e693042dbf8aa3372df7` to build `b64a740008f6a35574b7704f8670eb9f3e72c3f4` (`2026-11-30T06:08:19+00:00`).
- `uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> resolved to `b64a740008f6a35574b7704f8670eb9f3e72c3f4`.
- `uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> resolved to `b64a740008f6a35574b7704f8670eb9f3e72c3f4`.
- Also consulted committed `metrics/statpack.md` and `metrics/statpack.json` (whose OT2016–OT2025 interim per-Term and applicant-class figures match `b64a740008f6`).

## Corpus CLI Lookups (`uv run fedcourts query`)

1. Initial batch verification of SCOTUS dockets cited across candidates:
   - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26-6246 --limit 2` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26-76 --limit 2` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Subsequent dockets in the same loop (`26-78`, `25-6623`, `26A686`, `25A926`, `22A941`, `26A716`, `25-6853`) populated the local corpus service cache; re-queried with compact field projection to inspect every row cleanly:
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26-6246 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26-76 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26-78 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 25-6623 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26A686 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 25A926 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 22A941 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 26A716 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - `NO_COLOR=1 uv run fedcourts query --court scotus --docket-number 25-6853 --limit 2` — `ranged corpus reads: 0 GET(s), 0 byte(s)`

## External / MCP / Web Lookups

- CourtListener MCP calls: none.
- Web searches (`google_web_search` / `web_fetch`): none.
