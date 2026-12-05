Consulted the staged record and the committed statpack. The three local lookups below identified the statpack available when each prediction ran.

```sh
uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/codex-baseline/ --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/claude-baseline/ --ref origin/main
uv run fedcourts statpack-at data/cases/scotus/73272488/record/blinded/gemini-baseline/ --ref origin/main
```

All three returned build `886549a3ac32bdba039691b6d2ca7dc57bb72561` with no alternative. Read that build’s `metrics/statpack.md` and `metrics/statpack.json` through local git to check the sal-v4 prior-Term reached population. There were no corpus queries, CourtListener lookups or web searches by the evaluator.
