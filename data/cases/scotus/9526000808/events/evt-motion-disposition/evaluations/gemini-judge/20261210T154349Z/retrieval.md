# Evaluator Retrieval Log (`scotus/9526000808` / `evt-motion-disposition`)

External/CLI lookups performed beyond the staged files under `data/cases/scotus/9526000808/` and committed `metrics/statpack.{md,json}`:

1. **`uv run fedcourts paths --court scotus --docket 9526000808 --event evt-motion-disposition --role evaluator` & `sha256sum metrics/statpack.json`**
   - Verified cell paths and confirmed that committed `metrics/statpack.json` (`sha256:738bfa525f425dafd5f499009f078f0bae1552017e1840c2065678a3e4e6dd51`) post-dated the statpack digest pinned on all three candidates (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`).
2. **`uv run fedcourts statpack-at data/cases/scotus/9526000808/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`**
   - Reconstructed the statpack build checked out when all three candidates ran (`build_sha: 17af8b835a9e3084235113a95a265347bd0bd2ba`, `landed_at: 2026-12-07T06:02:13+00:00`, matching `sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`) to verify the exact prior-Term interim figures quoted in the candidates' `reasoning.md` files.
3. **`uv run fedcourts query --court scotus --era 2020s --limit 10`, `uv run fedcourts query --court scotus --disposition denied --limit 5`, and `uv run fedcourts query --help`**
   - Audited the exact corpus-query commands logged by `gemini-baseline` and `claude-baseline` because `outcome.resolved_at` (`2026-12-08`) preceded the forward prediction run (`20261209T142151Z`). Confirmed from the `scotus/9526000808` corpus row (`predict_queued_at: "2026-12-09"`, `last_live_polled: "2026-12-10"`) and `--no-include-open` default filtering that `26A808`'s December 8 denial was not polled into `corpus.db` until `2026-12-10` and therefore did not appear in `fedcourts query` results during the December 9 predict run.
4. **CourtListener MCP / Web search:** None used (per evaluation contract, forecast-document claims were checked strictly against the staged record, and the full text of the Washington Supreme Court orders in Appendices A–D was staged in `record/documents/application.txt`).
