# Retrieval log

No corpus queries, CourtListener lookups or web searches.

Beyond the provisioned inputs I ran one local command, once (all three candidates recorded the same statpack digest, so one build serves all):

- `uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` — resolved the recorded digest `sha256:fd56…2df7` to build `b64a740008f6` (landed 2026-11-30), `alternative_sha` null. I read that build's interim section and applicant-class cuts to check the candidates' base-rate figures. No `ranged corpus reads` line (the command reads statpack history only).
- Read the committed `metrics/statpack.md` applicant-class table, which matches that build.
