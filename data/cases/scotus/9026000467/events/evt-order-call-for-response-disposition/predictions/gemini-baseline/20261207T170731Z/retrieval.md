# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; `context.cutoff` = `2026-11-06`).

## 1. Corpus CLI (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000467" --event "evt-order-call-for-response-disposition" --role predictor`
   - Returned resolved case/corpus/event paths (`scotus/9026000467`, `corpus/corpus.db`, `event.yaml`).
2. `uv run fedcourts query --help` (and `--help | cat`, `--help | grep`)
   - Inspected supported structured filter flags.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer: `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
   - Returned 10 recent 2020s granted SCOTUS cert petitions (e.g., *Abrams v. United States*, No. 25-1236; *Robinhood Markets, Inc. v. Sodha*, No. 25-944; *Goldman Sachs Bank USA v. Brown*, No. 25-1408).
4. `uv run fedcourts query --court scotus --citation "602 U.S. 143" --citation "561 U.S. 63" --limit 5`
   - Transfer: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Returned 0 rows with coverage note that reporter citations are populated on 195 SCOTUS rows in scope.
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm sidecar cache)
   - Returned 10 recent 2020s denied SCOTUS cert petitions (e.g., *The GEO Group, Inc. v. Nwauzor*, No. 25-828) to inspect response-requested and distribution patterns.
6. `uv run fedcourts query --court scotus --docket-number "24-1230"`
   - Transfer: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Returned *Coinbase, Inc., et al. v. Darren Kramer, et al.*, No. 24-1230 (denied 2025-10-06, 1 distribution, 2 amicus filers).
7. `uv run fedcourts query --court scotus --docket-number "26-467"`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (Note: executed in the same shell invocation right after `--docket-number "24-1230"`; returned empty without `--include-open` since `26-467` is unresolved).
8. `uv run fedcourts open-events --court scotus --stage merits`
   - Failed with usage error (`No such option: --stage`, exit code 2).
9. `uv run fedcourts open-events --help` and `uv run fedcourts open-events --court scotus --limit 30`
   - `--help` succeeded; `--limit 30` failed with usage error (`No such option: --limit`, exit code 2; `open-events` requires `--docket` or `--docket-number`).
10. `uv run fedcourts open-events --court scotus --docket 9026000467`
    - Returned open events `evt-order-call-for-response-disposition` and `evt-petition-disposition` (no transfer line printed by `open-events`).
11. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 30`
    - Transfer: `ranged corpus reads: 42 GET(s), 10944512 byte(s)`
    - Returned 30 recent 2020s granted SCOTUS cases to check for any active OT2026 FAA merits grant that could prompt a hold/GVR.
12. `uv run fedcourts query --court scotus --docket-number "25-1408"`
    - Transfer: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
    - Returned *Goldman Sachs Bank USA, dba Marcus by Goldman Sachs v. Rhea Ann Brown, et al.*, No. 25-1408 (cert granted 2026-11-06 from CA4).
13. `uv run fedcourts query --court scotus --docket-number "25-944"`
    - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned *Robinhood Markets, Inc., et al. v. Vinod Sodha, et al.*, No. 25-944 (cert granted 2026-11-13 from CA9 after CVSG).

## 2. CourtListener MCP Server

1. `mcp_courtlistener_search` (`type="o"`, `q=""W6LS" OR "Uprova Credit" OR "Otoe-Missouria" "delegation""`, `num_results=10`)
   - Returned *Joshua Harris v. W6LS, Inc.*, No. 24-2056 (7th Cir. June 5, 2026, cluster `10870786`, opinion `11338249`) and related lower-court decisions.
2. `mcp_courtlistener_search` (`type="o"`, `q=""Harris v. W6LS" OR "177 F.4th 777" OR "171 F.4th 957" OR "Dunn v. Global Trust Management""`, `num_results=15`)
   - Returned the original March 31, 2026 opinion (`171 F.4th 957`, cluster `10830602`), the June 5, 2026 amended opinion and order (`10870786`, `10870785`), and the district court opinion in *Dunn v. Global Trust Management, LLC* (`506 F. Supp. 3d 1214`).
3. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""Hengle" OR "Gingras" OR "Global Trust Management" OR "CashCall" OR "StockX" OR "MZM Construction" OR "Medley Opportunity" OR "Sequoia Capital Operations""`, `num_results=20`)
   - Returned SCOTUS cert denials in *Sequoia Capital Operations, LLC v. Gingras*, No. 19-331 (`140 S. Ct. 856`, Jan. 13, 2020), *CashCall, Inc. v. Morrissey*, No. 14-894 (`135 S. Ct. 2050`, May 4, 2015), and *CashCall, Inc. v. Inetianbor*, No. 14-775 (`135 S. Ct. 1735`, Apr. 6, 2015).
4. `mcp_courtlistener_search` (`type="o"`, `filed_after="2024-01-01"`, `q=""Fahy v. Minto" OR "Uprova Credit" OR "Tribal Contract Code" "arbitration""`, `num_results=15`)
   - Returned district court decisions *Fahy v. Minto Development Corp.* (`722 F. Supp. 3d 784`, N.D. Ill. 2024) and *Walton v. Uprova Credit LLC* (`722 F. Supp. 3d 824`, S.D. Ind. 2024); no subsequent appellate opinions found.
5. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""Treppa" OR "Medley Opportunity" OR "Haynes Investments" OR "Coinbase" OR "Global Trust" OR "Attix" OR "Carrington Mortgage""`, `num_results=20`)
   - Returned *Coinbase, Inc. v. Suski*, `602 U.S. 143` (2024), *Coinbase, Inc. v. Bielski*, `599 U.S. 736` (2023), and *Coinbase, Inc. v. Kramer*, `146 S. Ct. 104` (Oct. 6, 2025, cert denied).
6. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions-cited"`, `query={"cited_opinion": 11338249}`)
   - Returned 0 citing opinions for the June 5, 2026 amended opinion in *Harris v. W6LS*.
7. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions-cited"`, `query={"cited_opinion": 11851022}`)
   - Returned 0 citing opinions.
8. `mcp_courtlistener_search` (`type="o"`, `court="ca11"`, `q=""Global Trust Management""`, `num_results=5`)
   - Returned 0 indexed CA11 rows under that exact phrase.
9. `mcp_courtlistener_call_endpoint` (`endpoint_id="clusters"`, `query={"id": 9506539, "fields": ["id", "case_name", "date_filed", "sub_opinions"]}`)
   - Resolved opinion ID `9973152` for *Coinbase, Inc. v. Suski*, `602 U.S. 143` (2024).
10. `mcp_courtlistener_read_document` (`opinion_id=9973152`, `chunk_index=[0, 1, 2]`, `chunk_size=8000`) and (`opinion_id=9973152`, `chunk_index=[3, 4]`, `chunk_size=8000`)
    - Read full text of *Coinbase, Inc. v. Suski*, `602 U.S. 143` (2024), including Justice Jackson's opinion for a unanimous Court on *Rent-A-Center* severability ("applies equally") and Justice Gorsuch's concurrence.

## 3. Web Search MCP and Direct Supreme Court Docket Fetch

1. `mcp_websearch_web_search` (`query="site:supremecourt.gov "26-467" OR "W6LS""`, `max_results=5`)
   - Returned linked extension application PDF (`26A221`) on `supremecourt.gov`.
2. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-467.html`)
   - Retrieved the official live SCOTUS docket for No. 26-467: confirmed case remains pending, respondents' counsel Daniel A. Edelman appeared and obtained a 30-day extension on Nov 18, 2026 extending the response due date from Dec 7, 2026 to Jan 6, 2027, and zero amicus briefs have been filed.
3. `mcp_websearch_web_search` (`query=""Harris v. W6LS" "Seventh Circuit""`, `max_results=5`)
   - Returned FindLaw, CA7 slip opinion link, and Turtle Talk April 1, 2026 descriptive post title on the Seventh Circuit ruling (no forecasts).
4. `mcp_websearch_web_search` (`query=""Uprova Credit" OR "Minto Development" "Seventh Circuit" arbitration"`, `max_results=5`)
   - Returned district court filings/summaries in *Walton v. Uprova Credit LLC*; confirmed no conflicting circuit decision.
5. `mcp_websearch_web_search` (`query=""25-1408" "Goldman Sachs Bank USA" "Rhea Ann Brown" question presented"`, `max_results=5`)
   - Confirmed *Goldman Sachs Bank USA v. Brown* (No. 25-1408, granted Nov 6, 2026) concerns whether Bankruptcy Code 11 U.S.C. § 362(k) overrides arbitration agreements, not delegation-clause formation or severability.
6. `mcp_websearch_web_search` (`query=""25-944" "Robinhood Markets" "Sodha" question presented"`, `max_results=5`)
   - Confirmed *Robinhood Markets, Inc. v. Sodha* (No. 25-944, granted Nov 13, 2026) concerns Section 11(a) of the Securities Act of 1933, unrelated to the FAA.
