# Retrieval log

## Provisioned inputs and local tools

- Prompt and schemas: `.github/prompts/evaluate.md`, `schemas/evaluation.schema.json`, `schemas/agent_flags.schema.json`, `schemas/agent_tooling.schema.json`, `config/evaluators.yaml`.
- Event and outcome: `data/cases/scotus/73279966/events/evt-order-cvsg-disposition/event.yaml`, `data/cases/scotus/73279966/events/evt-order-cvsg-disposition/outcome.json`.
- Provisioned case record: `data/cases/scotus/73279966/record/context.json`, `data/cases/scotus/73279966/record/snapshots/2026-12-07.json`, `data/cases/scotus/73279966/record/documents/documents.json`, `questions-presented.txt`, and excerpts of `petition.txt`, `cert-reply.txt`, `sg-invited-brief.txt`, and `supplemental-brief.txt`.
- Blinded candidates: `prediction.json`, `reasoning.md`, `predicted_reasoning.md`, `retrieval.md`, and `retrieval_log.json` under `data/cases/scotus/73279966/record/blinded/{codex-baseline,gemini-baseline,claude-baseline}/`.
- Historical statpack rebuild (`statpack-at`): ran `uv run fedcourts statpack-at` against `origin/main` for `codex-baseline`, `gemini-baseline`, and `claude-baseline` (all resolved to build `73762050f49cd68912e89c864e25a792e498b45a`, `sha256:345aff2a4fcdad755e6606d092e6c2475966c0bd858d291155914ef722d88fe8`) to verify each candidate's `sal-v4` and CVSG base-rate citations against the pack in force at prediction time (`20260918T174135Z`).
- No `fedcourts query` or `fedcourts open-events` calls were needed or run (`ranged corpus reads: 0 GET(s), 0 byte(s)`).

## CourtListener MCP

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="GEO Group Menocal", num_results=5, fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", "syllabus"])` — retrieved *Geo Group, Inc. v. Alejandro Menocal*, `146 S. Ct. 774`, cluster `11075703`, decided `2026-02-25`. Confirmed that *Menocal* held an order denying a *Yearsley* defense is not immediately appealable under the collateral-order doctrine because *Yearsley* provides a merits defense rather than an immunity from suit (checking `gemini-baseline`'s characterization of *Menocal*).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Hencely Fluor", num_results=3, fields=["caseName", "dateFiled", "citation", "cluster_id", "syllabus"])` — retrieved *Hencely v. Fluor Corp.*, `146 S. Ct. 1086`, cluster `10846666`, decided `2026-04-22`. Confirmed the filing date and holding cited in `cert-reply.txt` and `supplemental-brief.txt` regarding Supremacy Clause preemption of state-law claims against federal contractors.

## Open web

- None.
