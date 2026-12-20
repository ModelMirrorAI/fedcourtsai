# Retrieval Log — `scotus/9026000109` (`evt-order-relist-disposition`)

Mode: `forward` (`opened_at: 2026-12-07`). Below is every external and CLI lookup attempted beyond the provisioned files in `record/` and `metrics/statpack.md`.

## 1. Corpus CLI Lookups (`uv run fedcourts ...`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000109" --event "evt-order-relist-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: Printed cell path resolution (`case_id scotus/9026000109`, `corpus corpus/corpus.db`, `event .../event.yaml`) and CLI usage flags. No corpus reads performed.
2. `uv run fedcourts query --court scotus --era roberts --disposition granted --limit 15 && uv run fedcourts query --court scotus --era roberts --disposition denied --limit 15 && uv run fedcourts open-events --court scotus`
   - Result: Failed immediately on validation (`Unknown era 'roberts'; an era is one decade token — not a court, a Term or a date range`) and printed the valid closed vocabulary for `--era` and `--disposition`. No corpus reads performed (later chained commands did not execute).
3. Chained four-command lookup:
   - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
     - `ranged corpus reads: 46 GET(s), 11993088 byte(s)`
     - Result: Returned 15 recent 2020s SCOTUS granted rows (including OT2026 cert grants `25-1236`, `25-944`, `26-239`, `25-1408`, `26-12`, `26-204`, `25-1103`, `25-7026`, `25-1343`, `25-977`, `25-1349`, `26-104`, showing typical `distribution_count: 2`–`3` pre-grant relist patterns).
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Result: Returned 15 recent 2020s SCOTUS denied rows (including December 7, 2026 denials after 1–3 relists such as `25-828`, `25-1342`, `25-1359`, `25-1422`, `26-23`, `26-29`, `26-60`).
   - `uv run fedcourts query --court scotus --docket-number 26-96 --include-open`
     - `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
     - Result: Returned the open corpus row for vided companion petition No. `26-96` (*Department of the Interior, et al. v. Shoshone-Bannock Tribes of the Fort Hall Reservation, et al.*, `case_id: scotus/9026000096`, `distribution_count: 2`, `distributed_for_conference: 2026-12-11`, counsel of record `D. John Sauer`).
   - `uv run fedcourts query --court scotus --docket-number 18-1587`
     - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
     - Result: Returned *Atlantic Coast Pipeline, LLC v. Cowpasture River Preservation Association, et al.* (`scotus/66659531`, private developer companion petition paired with federal land-agency petition No. `18-1584`, `disposition: "granted"`, `date_cert_granted: "2019-10-04"`).
4. Chained historical paired-petition lookup:
   - `uv run fedcourts query --court scotus --docket-number 18-1584 && uv run fedcourts query --court scotus --docket-number 19-546 && uv run fedcourts query --court scotus --docket-number 21-1484 && uv run fedcourts query --court scotus --docket-number 22-859 && uv run fedcourts query --court scotus --docket-number 24-416`
   - `ranged corpus reads:` `0 GET(s), 0 byte(s)` on cached blocks (including `18-1584`, *United States Forest Service v. Cowpasture River Preservation Association*, `disposition: "granted"`), returning resolved rows confirming consolidation/grant dispositions in paired federal-government and private/state companion petitions (such as `18-1584` and `21-1484` *Arizona v. Navajo Nation*).
5. Chained 2020s paired SG + co-petitioner lookup:
   - `uv run fedcourts query --court scotus --docket-number 22-51 && uv run fedcourts query --court scotus --docket-number 23-1300 && uv run fedcourts query --court scotus --docket-number 23-1312 && uv run fedcourts query --court scotus --docket-number 24-354 && uv run fedcourts query --court scotus --docket-number 24-422`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)` (on `22-51`; cached blocks `0 GET(s), 0 byte(s)`).
   - Result: Returned *Department of the Interior v. Navajo Nation* (`22-51`, `disposition: "granted"`, `distribution_count: 2`), *NRC v. Texas* (`23-1300`, `disposition: "granted"`), *Interim Storage Partners, LLC v. Texas* (`23-1312`, `disposition: "granted"`), *FCC v. Consumers' Research* (`24-354`, `disposition: "granted"`), and *SHLB Coalition v. Consumers' Research* (`24-422`, `disposition: "granted"`).
6. Follow-up un-truncated inspection of `23-1312` and `24-422`:
   - `uv run fedcourts query --court scotus --docket-number 23-1312 && uv run fedcourts query --court scotus --docket-number 24-422`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)` on both.
   - Result: Confirmed full metadata on private companion petitions `23-1312` (`disposition: "granted"`, `merits_judgment: "reversed"`) and `24-422` (`disposition: "granted"`, `distribution_count: 2`, `merits_judgment: "reversed"`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `court="ca9"`, `case_name="Shoshone-Bannock Tribes"`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "docketNumber", "opinions"]`)
   - Result: `count: 19` (`query_id: 58222b90`). Matched the Ninth Circuit panel decision (`153 F.4th 748`, `cluster_id: 10658688`, filed `2025-08-22`, lead opinion by Judge Friedland and dissent by Judge Bumatay) and the order denying rehearing en banc (`173 F.4th 1012`, `cluster_id: 10846227`, filed `2026-04-21`), whose opinion snippets confirmed four separate writings: Judge Collins dissenting (`opinion_id: 11855301`); Judge Tung, joined by Judges Callahan, Bennett, R. Nelson, Bumatay, and VanDyke, dissenting (`opinion_id: 11855302`); Judge Tung respecting denial (`opinion_id: 11855303`); and Judge Friedland and District Judge Kennelly respecting denial (`opinion_id: 11855304`).
2. `mcp_courtlistener_read_document` (`opinion_id=11855301`, `chunk_index=0`, `chunk_size=12000`)
   - Result: Error `"No text is available for this document."`
3. `mcp_courtlistener_read_document` (`opinion_id=11855304`, `chunk_index=0`, `chunk_size=12000`)
   - Result: Error `"No text is available for this document."`

## 3. Open-Web Searches (`mcp_websearch_web_search`) and Page Reads (`web_fetch`)

1. `mcp_websearch_web_search`: `"S. 4784" OR "1091" "Blackrock Land Exchange" OR "Simplot" NDAA 2026 OR 2027` (`max_results: 5`)
   - Result: Returned Congress.gov text entry for `S. 4784` (`SEC. 1091. ASSESSMENT OF DEPARTMENT OF DEFENSE PHOSPHATE SUPPLY CHAIN VULNERABILITIES; RELATED LAND EXCHANGE AUTHORIZATION`), Respondent's Brief in Opposition PDF on `supremecourt.gov`, and December 3, 2026 *Idaho Capital Sun* reporting on tribal opposition to § 1091(b).
2. `mcp_websearch_web_search`: `"FY27 NDAA" OR "Fiscal Year 2027" "National Defense Authorization Act" December 2026 conference text` (`max_results: 5`)
   - Result: Returned summaries confirming the House passed `H.R. 8800` on July 22, 2026 (`216–212`) and committee background on `H.R. 8800` and `S. 4784`.
3. `mcp_websearch_web_search`: `"shoshone-bannock" "military-budget-bill" OR "NDAA" December 2026` (`max_results: 5`)
   - Result: Returned December 3, 2026 *Idaho Capital Sun* / *East Idaho News* syndications reporting that `S. 4784` had not advanced on the Senate floor and that the Shoshone-Bannock Tribes were pressing Congress to remove § 1091(b) from the FY2027 NDAA.
4. `mcp_websearch_web_search`: `"26-96" "Shoshone-Bannock" "Department of the Interior" reply OR petition site:supremecourt.gov OR site:justice.gov` (`max_results: 5`)
   - Result: Returned the Office of the Solicitor General's official brief pages and PDFs on `justice.gov` for No. `26-96` (*United States Dep't of the Interior v. Shoshone-Bannock Tribes of the Fort Hall Reservation*), including the Certiorari Petition (`media/1454536`) and November 3, 2026 Reply Brief (`media/1470096`).
5. `mcp_websearch_web_search`: `"26-96" "26-109" OR "S. 4784" OR "consolidat" "Shoshone-Bannock" site:justice.gov` (`max_results: 5`)
   - Result: Returned the same OSG brief index and PDF links on `justice.gov`.
6. `mcp_websearch_web_search`: `"National Defense Authorization Act for Fiscal Year 2027" compromise OR final text "December" 2026` (`max_results: 5`)
   - Result: Returned U.S. Chamber and legislative commentary noting ongoing House-Senate reconciliation of `H.R. 8800` and `S. 4784` targeting December 2026 floor action.
7. `web_fetch` on `https://idahocapitalsun.com/2026/12/03/idahos-shoshone-bannock-tribes-push-back-against-blm-simplot-land-swap-in-military-budget-bill`
   - Result: Confirmed factual details of `S. 4784` § 1091(b) (mandating/ratifying the 712-acre BLM / 667-acre Simplot Blackrock Land Exchange) and tribal pushback calling for its removal during NDAA negotiations.
8. `web_fetch` on `https://www.justice.gov/osg/media/1470096/dl?inline=` (Solicitor General's Reply Brief in No. `26-96`, initial extraction and verbatim verification of pages 10–12)
   - Result: Extracted the Solicitor General's responses on § 1292(b) interlocutory posture, curable NEPA/equal-value issues below, and proposed legislation (`S. 4784` vs. the House bill lacking ratification language), including the SG's explicit statement on page 12 that the Court could either grant plenary review now (and vacate under *Munsingwear* later if Congress ratifies the exchange) or briefly hold the petition until the 119th Congress ends on January 3, 2027 and grant plenary review this Term if Congress does not act.
9. `web_fetch` on `https://www.justice.gov/osg/media/1454536/dl?inline=` (Solicitor General's Petition for a Writ of Certiorari in No. `26-96`)
   - Result: Extracted the SG's Question Presented and procedural description of Simplot's parallel appeal (`No. 23-35544`) and companion posture.
10. `mcp_websearch_web_search`: `"NDAA" ("compromise" OR "conference" OR "final text" OR "Wicker" OR "Rogers") ("December 5, 2026" OR "December 6, 2026" OR "December 7, 2026" OR "Dec. 6, 2026" OR "Dec. 7, 2026")` (`max_results: 5`)
    - Result: Returned `ndaa.ai` legislative status tracker and Holland & Knight lame-duck NDAA timeline.
11. `mcp_websearch_web_search`: `site:rules.house.gov OR site:armedservices.house.gov OR site:armedservices.senate.gov "2027" "National Defense Authorization"` (`max_results: 5`)
    - Result: Returned June 2026 House Rules Committee print and report for `H.R. 8800`; confirmed no final December 2026 conference print posted yet on those committee sites.
12. `web_fetch` on `https://ndaa.ai/`
    - Result: Confirmed that as of December 7, 2026, no compromise FY2027 NDAA text has been officially released and no floor votes are yet scheduled ahead of the target December 18 recess and January 3, 2027 end of the 119th Congress.
