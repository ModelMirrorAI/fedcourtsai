The case evidence came from the provisioned outcome, docket, briefs and blinded candidate files. I checked the September statpack locally with the following commands.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/73279966/record/blinded/codex-baseline --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
uv run --no-sync fedcourts statpack-at data/cases/scotus/73279966/record/blinded/gemini-baseline --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
uv run --no-sync fedcourts statpack-at data/cases/scotus/73279966/record/blinded/claude-baseline --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
```

All three resolved to statpack build `73762050f49cd68912e89c864e25a792e498b45a` from September 14, 2026. I used its sal-v4 table and paid-petition CVSG row to check the candidates’ references. There were no corpus queries, CourtListener lookups or web searches during evaluation.
