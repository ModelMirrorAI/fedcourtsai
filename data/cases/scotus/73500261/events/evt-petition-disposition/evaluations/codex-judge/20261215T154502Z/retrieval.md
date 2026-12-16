I checked the historical statpack against the three predictions with the following local lookups.

```sh
uv run fedcourts statpack-at data/cases/scotus/73500261/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
uv run fedcourts statpack-at data/cases/scotus/73500261/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
uv run fedcourts statpack-at data/cases/scotus/73500261/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
```

Each resolved to sal-v4 build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`, with no alternative build. I used the staged case record for all case facts. No corpus query, CourtListener lookup or web search was run for this evaluation.
