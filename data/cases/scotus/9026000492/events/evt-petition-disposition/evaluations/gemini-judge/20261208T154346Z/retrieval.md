No corpus queries (`fedcourts query` / `fedcourts open-events`), CourtListener MCP calls, or web searches were performed beyond the provisioned inputs.

Prediction-time statpack verification (`fedcourts statpack-at` against `origin/main` statpack history):

- `UV_CACHE_DIR=/tmp/fedcourtsai-uv-cache UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9026000492/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, landed `2026-11-16T06:03:46+00:00`)
- `UV_CACHE_DIR=/tmp/fedcourtsai-uv-cache UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9026000492/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, landed `2026-11-16T06:03:46+00:00`)
- `UV_CACHE_DIR=/tmp/fedcourtsai-uv-cache UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9026000492/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, landed `2026-11-16T06:03:46+00:00`)
