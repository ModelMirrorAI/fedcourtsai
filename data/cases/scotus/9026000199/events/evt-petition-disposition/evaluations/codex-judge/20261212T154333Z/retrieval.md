The three predictions record the same statpack digest. I checked their historical comparisons against the matching local build with this command.

```sh
UV_CACHE_DIR=/tmp/uv-cache uv run --no-sync fedcourts statpack-at data/cases/scotus/9026000199/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline
```

The command returned build `ca0c9e1a49e292692bdc5b092cd9f868561169b8`, with the recorded digest and no alternative build. I read the historical tables in its `statpack.md`. All case evidence came from the provisioned record. No corpus query, CourtListener lookup or web search was used.
