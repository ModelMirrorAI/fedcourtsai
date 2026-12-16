# Evaluator Retrieval Log (`gemini-judge`, `20261215T154502Z`)

## Placement-Time Statpack Verification (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Resolved `run_id: 20261029T212853Z` to statpack commit `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`, `alternative_sha: null`).
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Resolved `run_id: 20261029T212853Z` to statpack commit `7bcde3b105cb212283905eda17b827efc188e80c` (`alternative_sha: null`).
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - Resolved `run_id: 20261029T212853Z` to statpack commit `7bcde3b105cb212283905eda17b827efc188e80c` (`alternative_sha: null`).

No `uv run fedcourts query` or `uv run fedcourts open-events` corpus queries were run.

## CourtListener MCP Lookups (Authority Citation Verification)

1. `mcp_courtlistener_search` (`type="o"`, `case_name="Amezcua v. Eighth Judicial District Court"`, `fields=["caseName", "citation", "dateFiled"]`, `num_results=3`)
   - Verified *Amezcua v. Eighth Judicial District Court of Nevada*, 568 U.S. 981, 133 S. Ct. 526 (2012-10-29), confirming `gemini-baseline` misstated the year and reporter citation (`141 S. Ct. 1052 (2021)`).
2. `mcp_courtlistener_search` (`type="o"`, `case_name="Medhin v. United States"`, `fields=["caseName", "citation", "dateFiled"]`, `num_results=3`)
   - Verified *Medhin v. United States*, 308 A.3d 1242 (D.C. 2024-02-08), confirming `codex-baseline`'s citation (`308 A.3d 1242`) and `gemini-baseline`'s page slip (`308 A.3d 1217`).
3. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""petty" "Blanton" Gorsuch"`, `fields=["caseName", "citation", "dateFiled"]`, `num_results=3`)
   - Checked SCOTUS opinions mentioning `"petty"`, `"Blanton"`, and `Gorsuch` (returned *Edwards v. Vannoy*, 141 S. Ct. 1547 (2021-05-17)).
4. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Lesh v. United States"`, `fields=["caseName", "citation", "dateFiled", "judge"]`, `num_results=3`)
   - Returned *David Lesh v. United States*, 145 S. Ct. 2791 (2025-06-16).
5. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""Lesh" "petty" Gorsuch"`, `fields=["caseName", "citation", "dateFiled", "judge"]`, `num_results=2`)
   - Returned 0 matches.
6. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="David Lesh v. United States"`, `fields=["caseName", "citation", "dateFiled", "opinions"]`, `num_results=1`)
   - Confirmed *David Lesh v. United States*, 145 S. Ct. 2791 (2025-06-16), was a summary certiorari denial without a published dissent.

## Web Searches

None.
