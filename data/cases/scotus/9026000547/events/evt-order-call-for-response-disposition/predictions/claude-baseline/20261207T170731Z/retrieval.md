# Retrieval log

- `uv run fedcourts query --help`: read the flags.
- `uv run fedcourts query --court scotus --docket-number 25-6623` (run twice): returned the *Kian v. Florida* row (cert granted 2026-06-15, distribution_count 5, merits brief filed 2026-09-28, undecided). stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` on the first run; the second run's stderr was discarded.
- `metrics/statpack.md`: relist-count and CVSG cuts (paid scored segment), read for shape.
- `websearch` 1: "Kian v. Florida 25-6623 Supreme Court certiorari granted twelve-person jury Williams v. Florida". Confirmed the grant and question presented; also surfaced a Florida brief in opposition in No. 26-5990 raising the same question.
- `websearch` 2: "Kian v. Florida oral argument six-person jury justices Williams overrule December 2026". Background on the briefing (SCOTUSblog preview, Florida Bar News); nothing on the argument itself. One snippet was a social-media comment predicting the outcome of *Kian* (not of this petition); I did not rely on it.
- `websearch` 3: "Florida six-person jury petitions held pending Kian "response requested" unpreserved fundamental error supreme court". Returned general *Kian* coverage and the Florida Sixth DCA opinion in *Rogers v. State* that the petition itself cites; nothing on how the Court is treating follow-on petitions.
- No CourtListener MCP calls.
