The historical statpack was reconstructed locally for each prediction. All three lookups returned build `886549a3ac32bdba039691b6d2ca7dc57bb72561` with no alternative build. The sal-v4 Term rows were used to check the candidates' choice of reference population.

- `uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
- `uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`

No corpus queries, CourtListener lookups or web searches were made.
