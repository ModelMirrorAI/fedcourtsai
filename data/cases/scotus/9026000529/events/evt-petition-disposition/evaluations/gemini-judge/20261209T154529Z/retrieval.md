No corpus queries, CourtListener MCP lookups, or web searches beyond the provisioned inputs.

Local statpack history verification (inside the blind, per `evaluate.md`):
- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000529/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> reconstructed historical statpack build `8a8367f41747` (`sha256:86f2abefec9e0321c5007631d1abc7bf17ab2188b12eda8f922d31c9905f9d14`, shared by all three candidates).
