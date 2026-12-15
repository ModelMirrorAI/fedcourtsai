# Retrieval log

No corpus query, CourtListener lookup or web search.

Beyond the provisioned inputs, one statpack rebuild to check candidates' base-rate figures against the build in force when they ran:

- `uv run fedcourts statpack-at data/cases/scotus/9026000097/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — build eb6830084a18 (landed 2026-10-19), `alternative_sha` null. All three candidates ran under the same run id, so the one build served for all. No `ranged corpus reads` line was printed.

Also read the committed `metrics/statpack.md` salience-band table for comparison.
