# Retrieval log

- `uv run fedcourts query --court scotus --merits-judgment any --case-name Howell` — empty result; stderr: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`, with a note that judged rows begin 2017-11-06, so Howell v. Howell (May 2017) is outside coverage.
- CourtListener MCP `search` (type `o`, case_name "Howell v. Howell", court `scotus`) — returned unrelated cases (an Indiana ex rel. Howell IFP order, two cert denials); the 2017 opinion was not in the first three results and I did not page further or read it.
- `metrics/statpack.md` — merits docket section (per-Term disturbed rates) and the per-Justice votes section; searched for "Lineup shapes" and found no such line.
- No web searches. `fedcourts paths` was not run; paths came from the kickoff prompt.
