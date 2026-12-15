# Retrieval

The following local lookups reconstructed the statpack in force for the three predictions.

- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`

Each resolved to build `7bcde3b105cb212283905eda17b827efc188e80c` with no alternative build. All case evidence came from the staged record. No corpus query, CourtListener lookup or web search was used.
