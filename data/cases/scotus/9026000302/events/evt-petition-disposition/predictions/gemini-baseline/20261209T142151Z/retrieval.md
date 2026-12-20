# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset). No queries were run for this docket (`26-302` / `9026000302`) on CourtListener, in the corpus, or on the open web, and no open-web searches were executed.

## 1. CLI Path & Usage Checks (Local / Non-Retrieval)

- `uv run fedcourts paths --court "scotus" --docket "9026000302" --event "evt-petition-disposition" --role predictor`
  - Returned case id `scotus/9026000302`, corpus path, and event path (no ranged corpus transfer).
- `uv run fedcourts query --help`
  - Inspected structured filter flags prior to querying (no ranged corpus transfer).

## 2. Corpus Lookups (`uv run fedcourts query`)

- Executed structured docket-number lookups for the six prior class-action service-award petitions referenced in `record/same-question.json` and `record/documents/brief-in-opposition.txt`:
  ```bash
  for dn in 25-1411 24-464 24-259 22-634 22-389 19-504; do
    echo "=== $dn ==="
    uv run fedcourts query --court scotus --docket-number "$dn"
  done
  ```
  - Stderr transfer line captured on `25-1411`: `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (subsequent five invocations in the loop ran against the same corpus service; their output was truncated in the CLI preview buffer after returning all six matched rows).
  - Returned 1 resolved SCOTUS row per query (6 rows total):
    1. `25-1411` (`scotus/73522552`, *Eric Alan Isaacson v. Maribel Moses, et al.*): `disposition: "denied"`, `date_cert_denied: "2026-11-09"`, `distribution_count: 2`, `cvsg_date: null`, `has_opinion: false`, Chamber of Commerce listed as other party/amicus.
    2. `24-464` (`scotus/72484175`, *Thomas J. Dart, Sheriff, Cook County, Illinois, et al. v. Quintin Scott*): `disposition: "denied"`, `date_cert_denied: "2025-02-24"`, `distribution_count: 1`, `cvsg_date: null`, `has_opinion: false`.
    3. `24-259` (`scotus/72483969`, *Eric Alan Isaacson v. Meta Platforms, Inc., fka Facebook, Inc.*): `disposition: "denied"`, `date_cert_denied: "2025-01-27"`, `distribution_count: 2`, `cvsg_date: null`, `has_opinion: false`.
    4. `22-634` (`scotus/72477328`, *Richard Estle Carson, III v. Kathryn Hyland, et al.*): `disposition: "denied"`, `date_cert_denied: "2023-04-17"`, `distribution_count: 1`, `cvsg_date: null`, `has_opinion: false`.
    5. `22-389` (`scotus/72475720`, *Charles T. Johnson v. Jenna Dickenson*): `disposition: "denied"`, `date_cert_denied: "2023-04-17"`, `distribution_count: 4`, `cvsg_date: null`, `has_opinion: false`.
    6. `19-504` (`scotus/66725825`, *Kara Bowes v. Christina Melito, et al.*): `disposition: "denied"`, `date_cert_denied: "2019-12-16"`, `distribution_count: 1`, `cvsg_date: null`, `has_opinion: false`.

- Executed a structured era/disposition prior lookup on 2020s SCOTUS grants:
  ```bash
  uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5
  ```
  - Stderr transfer line: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`
  - Returned 5 recent OT2026 granted rows (`25-1236` *Abrams v. United States*, `25-944` *Robinhood Markets, Inc. v. Sodha*, `26-239` *Mullin v. Refugee and Immigrant Center*, `26A560` *Mullin v. Friends of the Ruidosa Church*, `25-1408` *Goldman Sachs Bank USA v. Brown*), illustrating the multi-distribution, federal-petitioner, CVSG, and amicus profiles of granted cases.

## 3. CourtListener MCP Lookups

- `mcp_courtlistener_search(type="o", court="scotus", docket_number="25-1411", fields=["caseName", "dateFiled", "docketNumber", "judge", "status"])`
  - `query_id: "5cbe8951"`, `count: 0`, `results: []` — confirmed no separate opinion, dissent from denial, or statement respecting denial accompanied the November 9, 2026 denial in *Isaacson v. Moses*.
- `mcp_courtlistener_search(type="o", court="scotus", docket_number="24-464", fields=["caseName", "dateFiled", "docketNumber", "judge", "status"])`
  - `query_id: "48c8480e"`, `count: 1`, `results: [{"caseName": "Thomas J. Dart v. Quintin Scott.", "dateFiled": "2025-02-24", "docketNumber": "24-464", "judge": "", "status": "Published"}]` — confirmed summary order-list denial with no authoring Justice.
- `mcp_courtlistener_search(type="o", court="scotus", docket_number="22-389", fields=["caseName", "dateFiled", "docketNumber", "judge", "status"])`
  - `query_id: "1d9395a0"`, `count: 1`, `results: [{"caseName": "Charles T. Johnson v. Jenna Dickenson.", "dateFiled": "2023-04-17", "docketNumber": "22-389", "judge": "", "status": "Published"}]` — confirmed summary order-list denial with no authoring Justice.

## 4. Web Searches

- None attempted.
