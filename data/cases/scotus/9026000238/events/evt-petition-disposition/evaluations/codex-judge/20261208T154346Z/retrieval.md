I used the provided outcome, docket, case documents and blinded candidate records. I checked the contemporaneous local statpack with the command below. All three predictions share the October 6 run ID and have no recorded statpack digest. The command returned build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` with no alternative build.

```sh
uv run fedcourts statpack-at data/cases/scotus/9026000238/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline
```

No corpus query, CourtListener lookup or web search was used.
