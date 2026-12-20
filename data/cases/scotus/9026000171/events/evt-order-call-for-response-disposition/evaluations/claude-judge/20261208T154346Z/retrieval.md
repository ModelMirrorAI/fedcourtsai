# Retrieval log

- No corpus queries (`fedcourts query` / `open-events`), no CourtListener lookups, no web searches.
- `uv run fedcourts statpack-at data/cases/scotus/9026000171/record/blinded/candidate-{a,b,c}/ --ref origin/main --out-dir /tmp/statpack-at/candidate-{a,b,c}` — all three resolved to statpack build 7bcde3b105cb (landed 2026-10-28, digest sha256:84feb679…, no alternative). Base-rate use was graded against that build, not the committed pack.
- Otherwise only the provisioned inputs: event.yaml, outcome.json, record/context.json, the 2026-12-07 snapshot, the staged petition appendix and brief in opposition (grepped for the waiver holding), and the blinded candidates.
