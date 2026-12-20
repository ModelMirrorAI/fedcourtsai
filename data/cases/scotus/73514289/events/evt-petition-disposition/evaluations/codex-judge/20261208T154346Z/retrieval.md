The case evidence came from the provisioned docket, outcome, briefs and blinded candidate records. I checked the committed statpack and reconstructed the prediction-time tables with these local commands.

```sh
uv run fedcourts statpack-at data/cases/scotus/73514289/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
uv run fedcourts statpack-at data/cases/scotus/73514289/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
uv run fedcourts statpack-at data/cases/scotus/73514289/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
```

All three resolved to sal-v4 build `a14b36a1e190a86d6a01df2ce410f5f9e54fb98b`, with no alternative build. There were no evaluator corpus queries, CourtListener lookups or web searches.
