# Retrieval log

- No corpus query (`fedcourts query` / `open-events`), CourtListener lookup or web search was made.
- `uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` resolved build 1c4f550b7b75 (landed 2026-09-28, no alternative). I read its sal-v4 salience-band table to check the candidates' quoted anchor figures. All three candidates ran in the same prediction run, so the one build serves all three.
- Otherwise only the provisioned inputs: event, outcome, `record/context.json`, the 2026-12-07 snapshot's docket entries, the questions presented, the case summary, and each candidate's staged files.
