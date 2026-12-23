Used the provisioned docket, application, outcome and blinded materials, plus the committed interim tables in `metrics/statpack.md` and `metrics/statpack.json`.

- `uv run fedcourts statpack-at data/cases/scotus/9526000890/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` recovered build `cc342ebc318402db83100b25dda00646063b6dd6`. Both statpack files matched the committed copies byte for byte. All three candidates recorded the same digest.
- `uv run fedcourts query --help` checked the caption filter requirement against claude-baseline’s reported usage error.

No corpus queries, CourtListener lookups or web searches. Neither command reported ranged corpus reads.
