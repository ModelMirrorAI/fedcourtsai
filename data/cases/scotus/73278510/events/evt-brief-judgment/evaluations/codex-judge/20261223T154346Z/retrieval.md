No retrieval beyond the provisioned inputs.

Local checks used the committed merits table and the repository’s scoring functions. For each blinded alias I ran `uv run --no-sync fedcourts statpack-at data/cases/scotus/73278510/record/blinded/<alias> --ref origin/main` and checked the merits counts in memory with `GitStatpackHistory.file_at` for `metrics/statpack.json` at ab6fb84c09a602f661fc4b436c922fdc8de9c7fc. All three lookups returned that build with no alternative.
