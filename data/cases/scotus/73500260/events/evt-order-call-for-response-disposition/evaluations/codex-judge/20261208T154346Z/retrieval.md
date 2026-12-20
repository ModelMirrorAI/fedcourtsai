# Retrieval

Checked the statpack in force for the October 29 predictions using the following local commands.

```sh
uv run --no-sync fedcourts statpack-at data/cases/scotus/73500260/record/blinded/gemini-baseline/ --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/73500260/record/blinded/claude-baseline/ --ref origin/main
uv run --no-sync fedcourts statpack-at data/cases/scotus/73500260/record/blinded/codex-baseline/ --ref origin/main
```

All three resolved to build `7bcde3b105cb212283905eda17b827efc188e80c`, with no alternative. Checked the prior-Term and terminal tables using `git show 7bcde3b105cb212283905eda17b827efc188e80c:metrics/statpack.md` and the corresponding `metrics/statpack.json` at that commit. These local reads produced no ranged corpus transfer. Case evidence came from the provisioned record. No corpus query, CourtListener lookup or web search was made for this evaluation.
