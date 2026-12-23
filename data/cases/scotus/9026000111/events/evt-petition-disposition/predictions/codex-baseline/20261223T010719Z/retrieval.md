# Sources beyond the provisioned record

I read the modern cert, circuit, paid segment, fee and sal-v10 tables in `metrics/statpack.md` and pooled prior Term counts from `metrics/statpack.json`. I used `uv run fedcourts paths --court scotus --docket 9026000111 --event evt-petition-disposition --role predictor` for paths and `uv run fedcourts query --help` for filter syntax.

## Corpus queries

| Command | Transfer report | Result |
| --- | --- | --- |
| `uv run fedcourts query --court scotus --docket-number 25-417` | `ranged corpus reads: 21 GET(s), 5505024 byte(s)` | Nielsen v. Watanabe, granted June 22, 2026 after four distributions, no merits judgment recorded. |
| `uv run fedcourts query --court scotus --docket-number 23-976` | `ranged corpus reads: 1 GET(s), 262144 byte(s)` | Henning v. Snowden, denied October 7, 2024 after two distributions. |
| `uv run fedcourts query --court scotus --docket-number 23-324` | `ranged corpus reads: 1 GET(s), 262144 byte(s)` | Ferreyra v. Hicks, denied January 8, 2024 after two distributions. |
| `uv run fedcourts query --court scotus --docket-number 24-809` | `ranged corpus reads: 1 GET(s), 262144 byte(s)` | Goldey v. Fields, grant June 30, 2025 after four distributions. |
| `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 60` | `ranged corpus reads: 74 GET(s), 19398656 byte(s)` | 60 GVRs, 13 with one distribution, 31 with two and 16 with more. |

## CourtListener MCP

Each row lists one opinion search by case name and court and the separate document read it led to.

| search (type o) | read_document opinion_id | Relevant material |
| --- | --- | --- |
| Orellana v. Godec, ca4 | 11829440 | Independent warrant and joint task force reasons for finding a new context. |
| Snowden v. Henning, ca7 | 11583022 | Warrant and hotel location insufficient distinctions. |
| Egbert v. Boule, scotus | 12065063 | Overlap between steps, border security and alternative remedies. |
| Goldey v. Fields, scotus | 11243402 | Summary reversal in prison excessive-force case. |

- `search` with type oa, court scotus and case name Nielsen v. Watanabe returned November 9, 2026 argument 107523.
- `get_endpoint_schema` for audio identified the transcript field.
- `get_endpoint_item` for audio 107523 with case_name and stt_transcript returned the machine transcript. I reviewed exchanges on the new-context test, warrants, the Fourth Amendment and the government's proposed limits on the ruling.

## Web search

`websearch.web_search` for `site:supremecourt.gov 25-417 Nielsen Watanabe oral argument transcript Bivens 2026` was cancelled because interactive approval was unavailable. No results returned.
