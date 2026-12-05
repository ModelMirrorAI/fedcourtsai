# Retrieval log

- `uv run fedcourts query --help` — usage text.
- `uv run fedcourts query --court scotus --disposition granted --era modern --limit 5` — usage error (`--era` takes a decade token); no rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — 5 generic granted priors (Abrams v. United States; Robinhood Markets v. Sodha; Mullin v. RAICES; Mullin v. Friends of the Ruidosa Church; Goldman Sachs Bank USA v. Brown). stderr: `ranged corpus reads: 35 GET(s), 9043968 byte(s)`. Not used in the number.
- `uv run fedcourts query --docket-number 25-962` — refused (needs `--court`); not retried, since the companion docket was provisioned under `record/related/`.
- `metrics/statpack.md` — CVSG-status cut (paid scored segment).
- Web search: "Baxter v. Philadelphia Board of Elections Pennsylvania Supreme Court decision mail ballot date requirement" — results covered the case through the grant of review and argument scheduling; no final decision found. No forecast of this case surfaced.
- CourtListener MCP: not used.
