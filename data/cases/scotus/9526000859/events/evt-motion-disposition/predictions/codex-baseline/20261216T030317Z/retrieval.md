# Retrieval beyond the staged record

## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9526000859 --event evt-motion-disposition --role predictor` confirmed the case and event paths. `uv run fedcourts query --help` supplied the filter syntax. Neither printed a transfer line.
- Read the interim and applicant tables in `metrics/statpack.md` and summed the OT2016–25 interim rows in `metrics/statpack.json`. The finer counts give 156/1,337 overall and the applicant table gives 63/906 for private, unmarked applications.
- `uv run fedcourts query --court scotus --citation '558 U.S. 183' --era 2000s --limit 1` returned no row and warned of sparse citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 18A1230 --decided-before 2026` returned Gupta v. Barr, denied without referral or a response request. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 21A190 --decided-before 2026` returned Gupta v. Garland, referred and denied without a response request. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 21A312 --decided-before 2026` returned a time extension, excluded from comparisons. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-5900` displayed only identifying, filing and distribution fields for the linked cert petition. It matched the appeal and showed one distribution for January 8, 2027. `ranged corpus reads: 1 GET(s), 262144 byte(s)`
- `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 500` was filtered locally for noncapital substantive applications. Only two appeared, both from the D.C. Circuit, so the sample gave no Eleventh Circuit comparisons. `ranged corpus reads: 60 GET(s), 15728640 byte(s)`

## CourtListener MCP

Each row records one call.

| Tool | Lookup | Result |
| --- | --- | --- |
| search, opinions | ca11, 24-13457, before April 1, 2026 | No match |
| search, opinions | scotus, 558 U.S. 183 | Hollingsworth v. Perry |
| search, opinions | ca9, 912 F.2d 1144 | De Long v. Hennessey |
| search, opinions | ca2, 792 F.2d 19 | Safir v. United States Lines |
| read_document | opinion 9413203 | Hollingsworth stay factors |
| read_document | opinion 8983812 | De Long on findings, notice and scope |
| read_document | opinion 8941345 | Safir modified the bar to allow leave |
| search, opinions | ca11, Gupta, unpublished, after March 25 and before March 27, 2026 | No match |
| search, RECAP | flmd, 6:23-cv-01806, document 73, before September 26, 2024 | September 24 order entry, document unavailable |
| search, RECAP | ca11, 24-13457, before April 1, 2026 | No match |
| search, opinions | ca11, Procup, 792 F.2d 1069 | Found en banc case with multiple writings |
| search, opinions | ca11, 792 F.2d 1069, opinions field | Identified lead opinion 9474957 |
| read_document | opinion 9474957 | Procup on access and possible restrictions on repetitive filings |

No web searches.
