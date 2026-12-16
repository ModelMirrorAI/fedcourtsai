# Evaluator Retrieval Log (`scotus/9026000170` — `evt-order-call-for-response-disposition`)

## 1. Prediction-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9026000170/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` (executed for `codex-baseline`, `claude-baseline`, and `gemini-baseline`)
  - Result: All three candidates (`run_id: 20261029T142045Z`) resolved cleanly to commit `7bcde3b105cb212283905eda17b827efc188e80c` (`landed_at: 2026-10-28T13:56:30-04:00`, `digest: sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`), matching `salience_version: sal-v4` in their frozen prediction contexts. Used to verify that each candidate's cited statpack figures matched the pack in force when it ran.

## 2. Corpus CLI (`fedcourts query`)

- None executed during evaluation; the staged record (`petition.txt` including the appended Federal Circuit opinion and PTAB order, `brief-in-opposition.txt`, `cert-reply.txt`, `2026-12-14.json`, and `outcome.json`) and reconstructed statpack covered the case record and statistical checks directly.

## 3. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `citation="579 U.S. 261"`, `num_results=3`, `fields=["caseName", "dateFiled", "citation", "judge"]`)
   - Result: Verified *Cuozzo Speed Technologies, LLC v. Lee*, 579 U.S. 261 (decided `2016-06-20`, `judge: "Breyer, Thomas"`), confirming that *Cuozzo* predated Justice Gorsuch's appointment when checking `claude-baseline`'s authorship remark.
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `citation="590 U.S. 45"`, `num_results=3`, `fields=["caseName", "dateFiled", "citation", "judge"]`)
   - Result: Verified *Thryv, Inc. v. Click-To-Call Technologies, LP*, 590 U.S. 45 (decided `2020-04-20`, `judge: "Ruth Bader Ginsburg"`).
3. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `citation="584 U.S. 357"`, `num_results=3`, `fields=["caseName", "dateFiled", "citation", "judge"]`)
   - Result: Verified *SAS Institute Inc. v. Iancu*, 584 U.S. 357 (decided `2018-04-24`, `judge: "Neil Gorsuch"`).

## 4. Web Searches

- None executed.
