## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9026000452 --event evt-order-judgment --role predictor` resolved the event and corpus paths. `uv run fedcourts query --help` supplied the filter syntax.
- Read the merits and complete-lineup sections of `metrics/statpack.md` and pooled prior decision Terms and pair counts from `justice_votes` in `metrics/statpack.json`.
- `uv run fedcourts query --court scotus --citation "554 U.S. 570" --citation "597 U.S. 1" --citation "602 U.S. 680" --limit 3` returned no matches and a sparse citation coverage note. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-198` returned Duncan v. Bonta, no disposition recorded as of December 13. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-238` returned Khaya v. Cook County, granted June 30, 2026, with a merits brief date of October 21 and no recorded judgment. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-566` returned Grant v. Higgins, granted June 30, 2026, with no recorded judgment. `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## CourtListener MCP

Each search and each document or item request below was a separate call. Opinion searches used type o and a limit of two.

| Search | Result | Document request and result |
| --- | --- | --- |
| ca3, 24-2415, July 15–19, 2026 | ANJRPC, July 17, cluster 10932907 | `read_document(11400454)` returned the combined en banc opinion, including the end of Part V and dissents. |
| scotus, 07-290 | District of Columbia v. Heller | `read_document(9435156)` returned the majority on common use, substitutes and powder storage. |
| scotus, 20-843 | Bruen, June 23 and July 29, 2022 entries | `read_document(11810142)` returned the June majority on modern arms, common use and analogy. |
| scotus, 22-915 | Rahimi and revisions | `read_document(11066646)` returned the combined opinions, including the historical comparison standard. |
| scotus, 24-203, relating to orders | Snope v. Brown | `read_document(11063131)` returned the order and Kavanaugh and Thomas writings. |
| scotus, Wolford, June 1–July 20, 2026 | Wolford v. Lopez, June 25, including snippets of the Kagan and Jackson dissents | `read_document(11810878)` returned Alito’s majority on analogues. `read_document(11810879)` returned Barrett’s concurrence on the level of generality. |
| ca9, 23-55805, March 1–April 30, 2025 | Two Duncan v. Bonta records for March 20 | `read_document(11849771)` returned Graber’s majority on accessories and alternative historical grounds. |
| cadc, 10-7036, October 1–8, 2011 | Two Heller II records for October 4 | `read_document(9484844)` returned Kavanaugh’s dissent advocating remand on the magazine provision. |
| scotus, Hemani, March 1–July 20, 2026 | United States v. Hemani, June 18 | `read_document(11344434)` reported no text available. |

- Oral argument `search` (type oa, scotus, 25-238, argued after October 1, 2026) returned Viramontes v. Cook County, December 2, audio ID 107882. The requested transcript field was unavailable in search.
- `get_endpoint_item(audio, 107882)` with id, case_name, transcript and stt_status rejected the transcript field.
- `get_endpoint_item(audio, 107882)` with id, case_name, stt_transcript and stt_status returned a partial machine transcription of the consolidated argument. I examined the passages concerning magazines and the common-use inquiry.

No web searches.
