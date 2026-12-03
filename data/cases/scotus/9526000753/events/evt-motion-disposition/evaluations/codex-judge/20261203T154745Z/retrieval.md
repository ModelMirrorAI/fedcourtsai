Compared the committed interim table with the statpack pinned by all three predictions. The following local command recovered build `b64a740008f6a35574b7704f8670eb9f3e72c3f4` from the statpack history. Its digest matched all three frozen contexts.

```sh
uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

All case facts came from the provisioned record. No corpus queries, CourtListener calls or web searches were used.
