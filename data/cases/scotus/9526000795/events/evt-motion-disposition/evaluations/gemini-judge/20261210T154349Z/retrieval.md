# Evaluator Retrieval Log — `scotus/9526000795` (`evt-motion-disposition`)

- `uv run fedcourts paths --court "scotus" --docket "9526000795" --event "evt-motion-disposition" --role evaluator` — resolved case, event, and outcome paths (non-retrieval helper).
- `uv run fedcourts query --court scotus --docket-number 26-480 --limit 1` — checked companion certiorari petition *Judy A. Brannberg v. John A. Cimino, et al.*, No. `26-480` (referenced in `record/documents/application.txt` as distributed for the December 4, 2026 Conference), for evaluation context on the December 9, 2026 mootness disposition (`date_cert_denied: "2026-12-07"`, `disposition: "denied"`). Stderr transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- Read committed `metrics/statpack.md` and `metrics/statpack.json` (*The interim docket (applications)*) to verify the candidates' strictly-prior ten-Term interim base-rate and applicant-class figures (all three candidates matched the committed statpack's prior-Term counts, so no `statpack-at` rebuild was required).
- No CourtListener MCP calls and no web searches.
