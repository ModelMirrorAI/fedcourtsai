# Retrieval log

- `uv run fedcourts paths --court scotus --docket 73280343 --event evt-argument-judgment --role predictor` — resolved paths.
- `metrics/statpack.md` — read "The merits docket (granted cases)" and "Per-Justice merits votes" sections.
- `uv run fedcourts query --help` — read usage.
- `uv run fedcourts query --court scotus --disposition affirmed --era roberts --limit 5` — usage error (returned help text; `affirmed` is not a disposition label).
- `uv run fedcourts query --court scotus --disposition affirmed --limit 5` — refused: "Unknown disposition 'affirmed'".
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — `ranged corpus reads: 35 GET(s), 9043968 byte(s)`; returned five recent granted dockets (Abrams v. United States, Robinhood v. Sodha, two Mullin dockets, Goldman Sachs v. Brown), none bearing on this case. Not used.
- No CourtListener MCP calls and no web searches.
