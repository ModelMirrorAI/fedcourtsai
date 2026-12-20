# Retrieval Log

Beyond the provisioned case files under `data/cases/scotus/9026000205/` and the committed `metrics/statpack.md`, the following corpus, CourtListener MCP, and WebSearch MCP calls were executed during this run (listed in chronological order, including initial failed CLI flag invocations):

## 1. Corpus CLI Lookups (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000205" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: Resolved case/corpus/event paths (`scotus/9026000205`), confirmed `DECIDED_BEFORE` unset (`forward` mode), and printed `fedcourts query` options. No ranged corpus transfer.
2. `uv run fedcourts query --stage cert --exclude scotus/9026000205 --q "Statement as to jurisdiction" --limit 50 --json`
   - Result: Failed with usage error (`No such option: --stage`; `fedcourts query` uses structured filters rather than `--stage` / `--q`). No ranged corpus reads.
3. `uv run fedcourts query --court scotus --exclude scotus/9026000205 --disposition other --era 2020s --limit 30 --full`
   - Result: Failed with usage error (`No such option: --exclude`; unresolved cases are already screened out by default unless `--include-open`). No ranged corpus reads.
4. `uv run fedcourts query --court scotus --era 2020s --disposition dismissed --limit 40`
   - Transfer: `ranged corpus reads: 75 GET(s), 19595264 byte(s)`
   - Result: Returned 40 resolved 2020s SCOTUS `dismissed` rows for disposition-coding comparison.
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 100`
   - Transfer: `ranged corpus reads: 11 GET(s), 2883584 byte(s)`
   - Result: Returned 100 resolved 2020s SCOTUS `denied` rows.
6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 60`
   - Transfer: `ranged corpus reads: 34 GET(s), 8847360 byte(s)`
   - Result: Returned 60 resolved 2020s SCOTUS `granted` rows.
7. `uv run fedcourts query --court scotus --docket-number 16-865`
   - Transfer: `ranged corpus reads: 769 GET(s), 201523200 byte(s)`
   - Result: Returned row `scotus/65628970` (No. 16-865, bulk-imported 2010s row with `disposition: null`).
8. `uv run fedcourts query --court scotus --docket-number 21-12`
   - Transfer: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned row `scotus/62608359` (*Federal Election Commission v. Ted Cruz for Senate, et al.*, `disposition: "granted"` where jurisdiction was postponed to the merits hearing).
9. `uv run fedcourts query --court scotus --docket-number 24-109`
   - Transfer: Executed in the same shell batch immediately after `21-12` (`ranged corpus reads` line collapsed in tool display after `21-12`; warm 2020s index lookup).
   - Result: Returned *Louisiana v. Phillip Callais, et al.* (`disposition: "granted"` after probable jurisdiction noted).
10. `uv run fedcourts query --court scotus --docket-number 25-845`, `uv run fedcourts query --court scotus --docket-number 20-366`, and `uv run fedcourts query --court scotus --docket-number 20-561`
    - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (first query visible; subsequent two lines in the batched output collapsed in tool display).
    - Result: Returned rows for No. 25-845 (*Abbott v. LULAC*), No. 20-366 (*Trump v. New York*, 2020 Census three-judge direct appeal), and No. 20-561 (*Trump v. City of San Jose*, 2020 Census three-judge direct appeal).
11. `uv run fedcourts query --court scotus --docket-number 22-92` and `uv run fedcourts query --court scotus --docket-number 17-780`
    - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (first query visible; second line collapsed in tool display).
    - Result: Returned `scotus/72479205` (*Michael Banerian, et al. v. Jocelyn Benson, et al.*, No. 22-92, `disposition: "dismissed"`, `distribution_count: 1`, three-judge appeal dismissed as moot after election) and No. 17-780.
12. `uv run fedcourts query --court scotus --docket-number 23-969`, `uv run fedcourts query --court scotus --docket-number 25-234`, `uv run fedcourts query --court scotus --docket-number 16-743`, and `uv run fedcourts query --court scotus --docket-number 16-649`
    - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)` (first query visible; subsequent lines in batch collapsed in tool display).
    - Result: Returned `scotus/72483439` (*Charles Walen, et al. v. Doug Burgum, et al.*, No. 23-969, `cvsg_date: "2024-06-10"`, `distribution_count: 2`) and No. 25-234 (*State Board of Election Commissioners v. Mississippi NAACP*, `disposition: "gvr"`, `distribution_count: 2`), plus 2010s bulk rows for 16-743 and 16-649.

## 2. CourtListener MCP Lookups (`mcp_courtlistener_search`)

1. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2015-01-01", num_results=20, fields=["caseName", "dateFiled", "docketNumber", "citation", "snippet"], q='"The judgment is affirmed" OR "The appeal is dismissed for want of jurisdiction" "Motion to affirm"')`
   - Result: `count: 1` (`North Carolina v. Covington`, 585 U.S. 969, No. 17-1364, filed 2018-06-28; warning that `snippet` is not a filterable field name).
2. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2015-01-01", num_results=20, fields=["caseName", "dateFiled", "docketNumber", "citation"], q='"The judgment is affirmed."')`
   - Result: `count: 35` (20 returned, including `Republican Party of La. v. Fed. Election Comm'n`, No. 16-865, 2017-05-22; `Washington v. United States`, No. 17-269; `LeDure v. Union Pacific Railroad Co.`, No. 20-807; `OK Charter School Board v. Drummond`, No. 24-394).

## 3. WebSearch MCP Lookups (`mcp_websearch_web_search`)

1. `query='"26-205" "University of South Florida College Republicans" OR "Lutnick" Supreme Court relist OR "Motion to affirm"'` (`max_results=8`)
   - Result: Returned SCOTUSblog case page for 26-205, OSG brief page (Oct. 15, 2026), Supreme Court Case Tracker page, and lower-court coverage confirming pre-Dec. 7 docket entries and three amicus filings. No disposition (case still pending) and no third-party forecasts surfaced.
2. `query='"The judgment is affirmed" "Motion to affirm" "three-judge" standing Supreme Court order list'` (`max_results=8`)
   - Result: Returned OSG Motions to Affirm in prior three-judge direct appeals (*Alexander v. Mineta*; *Adams v. Clinton*, 531 U.S. 941 (2000)) showing summary affirmance practice.
3. `query='"Relist Watch" "26-205" OR "College Republicans" OR "Lutnick" scotusblog 2026'` (`max_results=8`)
   - Result: Returned OSG page, Supreme Court Case Tracker, and SCOTUSblog case page listing John Elwood's Dec. 2, 2026 Relist Watch post ("A half-dozen Thanksgiving leftovers") and Amy Howe's Aug. 19, 2026 filing post.
4. `query='"a-half-dozen-thanksgiving-leftovers" OR ("Unlike the other new relists, University of South Florida College Republicans v. Lutnick")'` (`max_results=8`)
   - Result: Returned SCOTUSblog 26-205 case page and OSG brief page.
5. `query='"APPEALS -- SUMMARY DISPOSITIONS" "The judgment is affirmed" OR "The appeal is dismissed" supremecourt.gov 2022 OR 2023 OR 2024 OR 2025 OR 2026'` (`max_results=8`)
   - Result: Returned general appellate / Supreme Court PDF hits; refined in subsequent `site:supremecourt.gov` queries below.
6. `query='"Further consideration of the question of jurisdiction is postponed" OR "Probable jurisdiction is noted" supremecourt.gov 2021 OR 2022 OR 2023 OR 2024 OR 2025 OR 2026'` (`max_results=8`)
   - Result: Returned `supremecourt.gov` docket pages for No. 21-12 (*FEC v. Ted Cruz for Senate*, postponing consideration of jurisdiction to the hearing on the merits), No. 24-109 (*Louisiana v. Callais*, noting probable jurisdiction after two relists), and No. 25-845 (*Abbott v. LULAC*).
7. `query='site:supremecourt.gov/docket/docketfiles/html/public "Statement as to jurisdiction" "Motion to affirm"'` (`max_results=8`)
   - Result: Returned `supremecourt.gov` docket pages for three-judge mandatory appeals No. 15-1262 (*McCrory v. Harris*), No. 17-1295 (*Rucho v. Common Cause*), No. 20-366 (*Trump v. New York*), and No. 20-561 (*Trump v. City of San Jose*).
8. `query='"University of South Florida College Republicans v. Lutnick" "summarily affirm" OR "dismiss" OR "probable jurisdiction" scotusblog'` (`max_results=8`)
   - Result: Returned a short descriptive snippet of John Elwood's Dec. 2, 2026 SCOTUSblog Relist Watch post noting that No. 26-205 is a direct appeal under the 1997 census statute rather than a cert petition and listing the Court's procedural options (with no prediction or probability stated), plus a snippet of the Solicitor General's Motion to Affirm.
9. `query='site:supremecourt.gov/docket/docketfiles/html/public "Statement as to jurisdiction" "Judgment AFFIRMED" OR "The judgment is affirmed"'` (`max_results=8`)
   - Result: Returned `supremecourt.gov` three-judge appeal dockets (including No. 24-109, No. 15-1262, No. 17-1364).
10. `query='site:supremecourt.gov/docket/docketfiles/html/public "Statement as to jurisdiction" "Appeal DISMISSED" OR "dismissed for want of jurisdiction"'` (`max_results=8`)
    - Result: Returned `supremecourt.gov` three-judge appeal dockets No. 17-780 (appeal dismissed for want of jurisdiction) and No. 22-92 (*Banerian v. Benson*).
11. `query='"22-92" "Banerian" "Benson" Supreme Court "The judgment is affirmed" OR "Appeal dismissed" OR "DISTRIBUTED"'` (`max_results=5`)
    - Result: Returned No. 22-92 Motion to Dismiss or Affirm and SCOTUSblog page confirming dismissal as moot after the 2022 election.
12. `query='"APPEAL -- SUMMARY DISPOSITION" "The judgment is affirmed."'` (`max_results=8`)
    - Result: Returned appellate practice articles on summary affirmances.
13. `query='site:supremecourt.gov/orders/courtorders "SUMMARY DISPOSITION" "The judgment is affirmed"'` (`max_results=8`)
    - Result: Returned Supreme Court Monday Order Lists showing `APPEAL -- SUMMARY DISPOSITION` orders in No. 16-649 (*North Carolina v. Covington*: `"The judgment is affirmed."`), No. 16-865 (*Republican Party of Louisiana v. FEC*: `"The judgment is affirmed. Justice Thomas and Justice Gorsuch would note probable jurisdiction and set the case for oral argument."`), and No. 23-969 (*Walen v. Burgum*).
14. `query='site:supremecourt.gov/docket/docketfiles/html/public "Motion to affirm" "Judgment AFFIRMED" "DISTRIBUTED"'` (`max_results=6`)
    - Result: Returned `supremecourt.gov` three-judge appeal dockets No. 16-166, No. 24-109, No. 15-1262, No. 24-110, No. 20-561, and No. 14-232 showing conference distribution counts prior to disposition.
15. `query='"16-865" "DISTRIBUTED for Conference" "Republican Party of Louisiana"'` (`max_results=6`)
    - Result: Returned FEC litigation records and OSG Motion to Dismiss or Affirm for No. 16-865.
