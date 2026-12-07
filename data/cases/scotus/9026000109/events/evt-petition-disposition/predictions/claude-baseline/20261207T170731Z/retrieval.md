# Retrieval log

- `metrics/statpack.md` — relist, CVSG, amicus-count cuts and the sal-v10 band table.
- `uv run fedcourts query --help`
- `uv run fedcourts query --court scotus --docket-number 26-96` — stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Returned the companion SG petition row: pending, `distribution_count` 2, `distributed_for_conference` 2026-12-11.
- `uv run fedcourts query --court scotus --disposition granted --era modern` — refused: unknown era `modern` (usage error; not re-issued).
- `websearch.web_search`: "NDAA fiscal year 2027 Simplot land exchange Shoshone-Bannock ratify Blackrock provision" — 5 results; reporting dated 2026-12-03 (Idaho Capital Sun / East Idaho News) that the proposed FY2027 NDAA contains a provision ratifying the land patent; advocacy pieces from the Tribes and Idaho Conservation League.
- `websearch.web_search`: "Simplot Shoshone-Bannock Supreme Court petition land exchange Don plant December 2026" — 5 results; the cert petition copy, the Ninth Circuit opinion on FindLaw, the same news reports. Nothing stating a disposition or a forecast.
- No CourtListener MCP calls.
