# Retrieval log

- Read committed `metrics/statpack.md`, "The interim docket (applications)" section and its applicant-class table.
- `uv run fedcourts query --court scotus --era modern --disposition granted --include-applications --limit 15`: usage error (unknown era token); no rows.
- `uv run fedcourts query --court scotus --disposition granted --era 2020s --include-applications --limit 40`: returned recent OT2026 application rows labelled granted (mostly extension-type applications; a few government applications by caption). `ranged corpus reads: 23 GET(s), 6029312 byte(s)`. Used only as shape; not relied on.
- `uv run fedcourts query --court scotus --disposition denied --era 2020s --include-applications --limit 40`: ten recent denied private applications. `ranged corpus reads: 0 GET(s), 0 byte(s)`.
- websearch `web_search`: "HUD Continuum of Care NOFO district court Rhode Island vacated First Circuit denies stay Supreme Court application". Returned local-government and grant-site pages confirming the August 7, 2026 vacatur and September 16, 2026 First Circuit stay; nothing on this application.
- websearch `web_search`: "Supreme Court emergency application Trump administration grant funding stay granted OR denied December 2026". Returned a Ballotpedia tracker snippet (unrelated row), news of an unrelated D.R.I. ruling, and 2025 coverage of the NIH and Education Department grant stays. Nothing about this application's outcome; no forecast.
- CourtListener MCP `search` (opinions, court "ca1 scotus"): validation error, invalid court value.
- CourtListener MCP `search` (opinions, ca1, "Continuum of Care" HUD stay, filed after 2026-01-01): one result, *State of Washington v. HUD*, No. 26-1217 (1st Cir. Apr. 1, 2026), the FY2025 NOFO case. Not read; not relied on.
