# Evaluator Retrieval Log (`gemini-judge`, `20261216T154332Z`)

## Historical statpack reconstruction (local git history)

- Ran `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `claude-baseline`, `gemini-baseline`, and `codex-baseline`. All three resolved to statpack build `886549a3ac32bdba039691b6d2ca7dc57bb72561` (`digest: sha256:1d7fbb9fce0582c4e5a8b7dbbb54fb504532c2bdd7ef8b9946c8145115860bde`, landed `2026-10-13T15:28:20-04:00`), confirming the prediction-time strictly-prior OT2016–2025 substantive interim pool (`53 / 549`) cited by all three candidates. Also inspected the committed `metrics/statpack.md` and `metrics/statpack.json`. No `fedcourts query` or `fedcourts open-events` corpus lookups were run.

## External lookups logged (disregarded for `predicted_reasoning_quality`)

During initial inspection of the December 15, 2026 docket entry noting `"Justice Alito, which whom Justice Thomas joins, dissenting. (Detached Opinion)"` (with no `record/opinion/` directory provisioned), three external lookups were executed before checking the staged-record-only rule for `predicted_reasoning_quality`:

1. **CourtListener MCP (`mcp_courtlistener_search`):** `type="o"`, `court="scotus"`, `filed_after="2026-12-01"`, `q=""Washington Interscholastic" OR "26A458" OR "K.M.K.""` — returned `0` results.
2. **Web search MCP (`mcp_websearch_web_search`):** `query=""26A458" "Alito" OR "Washington Interscholastic" supremecourt.gov"` — returned the Supreme Court docket page and slip PDF URL `https://www.supremecourt.gov/opinions/26pdf/26a458_4gd5.pdf`.
3. **Web fetch (`web_fetch`):** fetched `https://www.supremecourt.gov/opinions/26pdf/26a458_4gd5.pdf`.

Per `.github/prompts/evaluate.md` (*Grading the forecast document*: `"What you check against is the staged record, and only that... Do not fetch opinion text, an order, or commentary from anywhere else to settle a claim"`), the externally fetched PDF body was **disregarded** in all `predicted_reasoning_quality` and `predicted_reasoning_review` grades: every `central_claims` status and basis rests strictly on the staged `outcome.json` and `record/snapshots/2026-12-16.json` docket entries (logged transparently in `flags.json` as `info`).
