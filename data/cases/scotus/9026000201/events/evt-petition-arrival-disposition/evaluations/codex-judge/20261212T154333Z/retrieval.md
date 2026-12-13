No corpus, CourtListener, or web lookups. I compared the checked-out statpack with the build in force at prediction time using the following read-only commands.

```sh
uv run --offline --no-sync fedcourts statpack-at data/cases/scotus/9026000201/record/blinded/claude-baseline --ref origin/main
uv run --offline --no-sync fedcourts statpack-at data/cases/scotus/9026000201/record/blinded/gemini-baseline --ref origin/main
uv run --offline --no-sync fedcourts statpack-at data/cases/scotus/9026000201/record/blinded/codex-baseline --ref origin/main
```

All three resolved to build `02dd6a20fccc232651e3e13cdea3da3066e41c5b` with no alternative. I read that build’s `metrics/statpack.md` and `metrics/statpack.json` with `git show` to check the candidates’ use of the prior-Term federal band.
