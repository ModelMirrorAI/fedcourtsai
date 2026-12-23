I checked the interim tables in the committed `metrics/statpack.md` and used the following local commands to verify the build available at prediction time.

- `uv run --no-sync fedcourts statpack-at --help`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9526000859/record/blinded/codex-baseline --ref origin/main`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9526000859/record/blinded/gemini-baseline --ref origin/main`
- `uv run --no-sync fedcourts statpack-at data/cases/scotus/9526000859/record/blinded/claude-baseline --ref origin/main`

All three identified the same December 14 build with no alternative. I read its interim and applicant tables using `git show 6189fd055f412363b91a3f70538418ed7ff85376:metrics/statpack.md` and checked coverage using `git show 6189fd055f412363b91a3f70538418ed7ff85376:metrics/statpack.json`. These local checks produced no ranged corpus reads line. I made no corpus queries, CourtListener lookups or web searches.
