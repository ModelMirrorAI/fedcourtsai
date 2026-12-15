Read the provisioned outcome, docket, case documents, blinded predictions and retrieval logs. Checked the committed statpack, then recovered the build identified by all three frozen prediction contexts with the following command.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000110/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline
```

The recovered build was `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede`, with digest `sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`. This was a local statpack-history lookup. No corpus queries, CourtListener lookups or web searches were made.
