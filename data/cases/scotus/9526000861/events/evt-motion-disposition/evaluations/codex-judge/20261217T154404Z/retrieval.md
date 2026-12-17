Reviewed the provisioned record and the interim and applicant-class tables in `metrics/statpack.md`. Checked the digest of `metrics/statpack.json` against the three frozen contexts.

Ran `uv run --no-sync fedcourts statpack-at data/cases/scotus/9526000861/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` to verify the applicant-class comparison. Build `6189fd055f412363b91a3f70538418ed7ff85376` matches the recorded and committed digest. No alternative build was reported.

No corpus queries, CourtListener lookups or web searches.
