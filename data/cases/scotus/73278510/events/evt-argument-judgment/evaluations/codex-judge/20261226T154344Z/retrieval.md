# Retrieval

I used the provisioned case record, the committed statpack, and local scoring and schema files. No corpus query, CourtListener lookup or web search.

For each of `codex-baseline`, `claude-baseline` and `gemini-baseline`, I ran `uv run fedcourts statpack-at data/cases/scotus/73278510/record/blinded/<alias>/ --ref origin/main`. Each resolved to `d10986950e33d4e4eded89ca015d38a17a7b55d7` with no alternative. I read only that build’s `metrics/statpack.md` and `metrics/statpack.json` via `git show` for the historical comparison. I used the harness’s `merits_base_rate` on the current pack for the baseline described in the reviews.
