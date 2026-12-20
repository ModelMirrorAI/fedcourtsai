Reviewed the staged case and blinded candidate records and the committed statpack. The following local lookups identified the historical statpack used to assess the candidates’ base-rate reasoning.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/gemini-baseline --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/codex-baseline --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/claude-baseline --ref origin/main
git show 1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5:metrics/statpack.md
```

All three lookups resolved to the same build, with no alternative. These were statpack history reads. No corpus, CourtListener, or web lookup was made.
