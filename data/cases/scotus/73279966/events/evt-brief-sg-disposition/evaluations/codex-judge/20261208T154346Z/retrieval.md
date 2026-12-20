Used the committed statpack and its local history to check the base-rate context available to the October 23 forecasts. Each command returned build `eb6830084a187953fd58b91cb3c9125fc6775a7b` with no alternative build.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/73279966/record/blinded/claude-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/73279966/record/blinded/gemini-baseline --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/73279966/record/blinded/codex-baseline --ref origin/main
git show eb6830084a187953fd58b91cb3c9125fc6775a7b:metrics/statpack.md
git show eb6830084a187953fd58b91cb3c9125fc6775a7b:metrics/statpack.json
```

Case evidence came from the staged outcome, docket, filings and blinded candidate records. No corpus query, CourtListener lookup or web search was made.
