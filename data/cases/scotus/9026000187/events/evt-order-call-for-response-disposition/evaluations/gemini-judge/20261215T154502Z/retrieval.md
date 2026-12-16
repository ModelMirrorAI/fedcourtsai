# Evaluator Retrieval Log

## Statpack Placement Rebuilds (`fedcourts statpack-at`)

1. `uv run fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
   - Rebuilt placement-time statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, landed `2026-10-28T13:56:30-04:00`) for `run_id` `20261029T142045Z`.
2. `uv run fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
   - Rebuilt placement-time statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, landed `2026-10-28T13:56:30-04:00`) for `run_id` `20261029T180303Z`.
3. `uv run fedcourts statpack-at data/cases/scotus/9026000187/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
   - Rebuilt placement-time statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, landed `2026-10-28T13:56:30-04:00`) for `run_id` `20261029T142045Z`.

## Corpus CLI Queries

None (`fedcourts query` / `fedcourts open-events` not needed beyond the provisioned record and `statpack-at`).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="576 U.S. 389", num_results=2, fields=["caseName", "dateFiled", "citation", "court_id"])`
   - Verified *Kingsley v. Hendrickson*, 576 U.S. 389 (2015) (`scotus`, `2015-06-22`).
2. `mcp_courtlistener_search(type="o", citation="87 F.4th 593", num_results=2, fields=["caseName", "dateFiled", "citation", "court_id"])`
   - Verified *Short v. Hartman*, 87 F.4th 593 (4th Cir. 2023) (`ca4`, `2023-12-08`).
3. `mcp_courtlistener_search(type="o", citation="3 F.4th 198", num_results=2, fields=["caseName", "dateFiled", "citation", "court_id"])`
   - Verified *Cope v. Cogdill*, 3 F.4th 198 (5th Cir. 2021) (`ca5`, `2021-07-02`).
4. `mcp_courtlistener_search(type="o", case_name="Hare v. City of Corinth", court="ca5", num_results=3, fields=["caseName", "dateFiled", "citation", "court_id"])`
   - Verified *Hare v. City of Corinth*, 74 F.3d 633 (5th Cir. 1996) / 135 F.3d 320 (5th Cir. 1998).

## Web Searches

None.
