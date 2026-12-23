# Evaluator Retrieval Log — `scotus/9526000890` (`evt-motion-disposition`, `20261223T154346Z`)

No corpus queries (`fedcourts query`), CourtListener MCP lookups, or web searches were run beyond the provisioned case inputs and local statpack history reconstruction:

- Reconstructed the statpack build recorded in the three blinded candidates' `context.statpack_digest` (`sha256:bb386e6ec890a7cca0aaf4dff2b25f02a8dff970d8fdc5eae607968172ffe177` -> commit `cc342ebc318402db83100b25dda00646063b6dd6`) via `uv run fedcourts statpack-at data/cases/scotus/9526000890/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` to verify the candidates' OT2016–OT2025 interim base-rate figures.
