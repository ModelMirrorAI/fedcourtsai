I checked the historical statpack because the committed relist table has changed since the predictions. The following lookups all resolved to build `17af8b835a9e3084235113a95a265347bd0bd2ba`, landed December 7, 2026.

- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/claude-baseline --ref origin/main`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/gemini-baseline --ref origin/main`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000008/record/blinded/codex-baseline --ref origin/main`

I read the relist, CVSG and amicus rows with `git show 17af8b835a9e3084235113a95a265347bd0bd2ba:metrics/statpack.md | sed -n '110,137p'`. These were local statpack reads. I made no corpus queries, CourtListener lookups or web searches.
