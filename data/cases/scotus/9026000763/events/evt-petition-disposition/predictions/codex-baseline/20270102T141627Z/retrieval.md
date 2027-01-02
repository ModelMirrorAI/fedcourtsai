# Retrieval

I read the committed `metrics/statpack.md` cert tables and `metrics/statpack.json` Term, segment and fee-class counts. I resolved the event with `uv run fedcourts paths --court scotus --docket 9026000763 --event evt-petition-disposition --role predictor` and checked `uv run fedcourts query --help` for filters.

## Corpus

1. `uv run fedcourts query --court scotus --citation '523 U.S. 538' --citation '322 U.S. 238' --limit 2` returned no rows. The coverage note reported only 195 rows with reporter citations.
   `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
2. `uv run fedcourts query --court scotus --era 2020s --disposition denied --decided-before 2026 --limit 3` returned Brumley (25-1360), GEO Group (25-828) and Pheasant (25-6911). All had multiple distributions. I gave these outcome-filtered examples no weight as a rate.
   `ranged corpus reads: 28 GET(s), 7143424 byte(s)`

## CourtListener MCP

1. `search` for opinions in scotus, case name `Calderon v. Thompson`, filed after 1998-01-01 and before 1998-12-31, limit 2. Returned the reverse-caption order and the requested case, cluster 118202.
2. `search` for opinions in scotus, case name `Hazel-Atlas Glass Co. v. Hartford-Empire Co.`, filed after 1944-01-01 and before 1944-12-31, limit 2. Returned a June entry and the May decision, cluster 103987.
3. `call_endpoint` on `docket-entries` for Fifth Circuit docket 74654506, date_filed__gte 2026-10-28 and date_filed__lte 2026-12-14, requesting entry number, date and description. Empty result, leaving entries 123 and 127 unverified.
4. `read_document` opinion 9433623 returned the Calderon majority. I checked the discussion of the power to recall a mandate at 549–50.
5. `read_document` opinion 103987 returned Hazel-Atlas. I checked the majority's discussion of the proof of fraud and influence on the judgment at 245–47.

## Websearch MCP

1. `"Rule 27" "reply" Federal Rules of Appellate Procedure "wait" "motion" advisory committee notes site:law.cornell.edu/rules/frap/rule_27` returned a Cornell LII snippet on the 1967 notes, addressing responses and procedural orders. It did not resolve the reply issue.
2. `site:law.cornell.edu/rules/frap/rule_27 "reply to a response" "7 days" motion reply subdivision (a)(4)` returned the [Cornell LII rule text](https://law.cornell.edu/rules/frap/rule_27) in a snippet confirming the seven-day period runs from service.
