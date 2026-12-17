I checked the current `metrics/statpack.md` and recovered each prediction’s original tables with the following commands.

- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

All three matched build `17af8b835a9e3084235113a95a265347bd0bd2ba` from December 7. I checked the relist and federal petitioner tables against that build. I made no corpus queries, CourtListener requests or web searches.
