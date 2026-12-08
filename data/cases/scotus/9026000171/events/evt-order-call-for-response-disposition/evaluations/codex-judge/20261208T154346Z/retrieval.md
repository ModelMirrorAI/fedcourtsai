Reviewed the provisioned docket, briefs, outcome and blinded candidate materials. Consulted the local statpack history to check the historical figures in the rationales.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/gemini-baseline --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/claude-baseline --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/codex-baseline --ref origin/main
```

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c` with no alternate build. Checked its `metrics/statpack.md` and `metrics/statpack.json` locally. No corpus, CourtListener or web lookups.
