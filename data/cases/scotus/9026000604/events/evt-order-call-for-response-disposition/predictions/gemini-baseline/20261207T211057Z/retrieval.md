# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; `context.json` `"mode": "forward"`).

## 1. Corpus Lookups (`uv run fedcourts query`)

1. **Companion and prior border-search cert dockets (batch 1):**
   - `uv run fedcourts query --court scotus --docket-number 26-208`
     - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
     - Returned: `scotus/9026000208`, *George Anibowei v. Todd Blanche, Attorney General, et al.*, pending OT2026 cert petition (CA5, 24-11042), showing petitioner/respondent counsel and 10 amicus counsel appearances.
   - `uv run fedcourts query --court scotus --docket-number 26-6011` (executed in same shell chain; re-queried individually below for exact read line)
   - `uv run fedcourts query --court scotus --docket-number 20-1043` (executed in same shell chain; re-queried individually below for exact read line)
   - `uv run fedcourts query --court scotus --docket-number 20-1505` (executed in same shell chain; returned *Merchant v. Mayorkas* prior cert row)

2. **Invalid free-text flag attempt (rejected CLI usage error):**
   - `uv run fedcourts query --court scotus --q "border search cell phone Fourth Amendment" --limit 15`
     - Returned: CLI usage error (`No such option: --q`; `fedcourts query` accepts structured flags only).

3. **Recent 2020s SCOTUS granted and GVR cert rows (metadata shape check):**
   - `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 20`
     - Stderr: `ranged corpus reads: 40 GET(s), 10420224 byte(s)`
     - Returned: 20 resolved `granted` SCOTUS rows from the 2020s era.
   - `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10` (chained after `--disposition granted`)
     - Returned: 10 resolved `gvr` SCOTUS rows from the 2020s era.

4. **Companion and prior border-search cert dockets (individual read verification):**
   - `uv run fedcourts query --court scotus --docket-number 26-6011`
     - Stderr: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
     - Returned: `scotus/9026006011`, *Jose Alejandro Belmonte Cardozo v. United States* (CA4, 25-4239), filed 2026-10-30, open IFP petition (`distribution_count: 0`).
   - `uv run fedcourts query --court scotus --docket-number 20-1043`
     - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
     - Returned: `scotus/72465054`, *United States v. Miguel Angel Cano* (CA9, 17-50151), `disposition: "denied"` on 2021-06-28 (`distribution_count: 2`).
   - `uv run fedcourts query --court scotus --docket-number 23-199`
     - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
     - Returned: `scotus/72479748`, *George Anibowei v. Alejandro N. Mayorkas, Secretary of Homeland Security, et al.* (CA5, 20-10059), `disposition: "denied"` on 2024-01-08 (`distribution_count: 2`).

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", court="ca5", case_name="Anibowei", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Result: Failed with HTTP 429 (`Rate limit exceeded: 1400/day. Expected available in 4901 seconds.`).
2. `mcp_courtlistener_search(type="o", court="ca4", case_name="Belmonte Cardozo", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions"])`
   - Result: Failed with HTTP 429 (`Rate limit exceeded: 1400/day. Expected available in 4901 seconds.`).

## 3. Web Search (`mcp_websearch_web_search`) and Public Docket/Filing Fetches (`web_fetch`)

1. `mcp_websearch_web_search(query='"Anibowei" "26-208" supreme court')`
   - Returned supremecourt.gov docket and amicus certificate-of-service PDF results for *George Anibowei v. Todd Blanche*, No. 26-208.
2. `mcp_websearch_web_search(query='"26-604" "Eta" OR "Belmonte Cardozo" "26-6011" supreme court')`
   - Returned supremecourt.gov docket link for No. 26-604 and a case-summary snippet noting the petition is pending (no forecast/odds).
3. `mcp_websearch_web_search(query='site:supremecourt.gov/docket/docketfiles/html/public/26-208.html OR "26-208" "Anibowei" "Brief of respondents" OR "DISTRIBUTED"')`
   - Returned docket snippet for No. 26-208 showing Sept. 14 waiver, amicus filings, and Sept. 23 distribution.
4. `mcp_websearch_web_search(query='site:supremecourt.gov/docket/docketfiles/html/public/26-6011.html OR "26-6011" "Belmonte Cardozo"')`
   - Returned supremecourt.gov docket link for No. 26-6011 (*Jose Alejandro Belmonte Cardozo v. United States*).
5. `mcp_websearch_web_search(query='"Alisigwe" supreme court certiorari OR "26-" "border search" "phone" supreme court 2026')`
   - Returned PPSA amicus brief in No. 26-208 discussing *United States v. Alisigwe* (2d Cir. Sept. 17, 2026) and Judge Lee's concurrence.
6. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-208.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-6011.html`
   - Returned full docket entries for No. 26-208 (10 amicus briefs, Sept. 29 CFR, Nov. 30 BIO filed) and No. 26-6011 (SG extension to Dec. 30, 2026).
7. `mcp_websearch_web_search(query='"26-208" "Anibowei" "Brief for the Respondents in Opposition" OR "DocketPDF/26/26-208" "20261130"')`
   - Returned URL for the Solicitor General's Nov. 30, 2026 Brief in Opposition in *Anibowei*, No. 26-208.
8. `mcp_websearch_web_search(query='"Belmonte Cardozo" "good faith" OR "good-faith" OR "181 F.4th 461"')`
   - Returned Fourth Circuit slip-opinion link (`25-4239-2026-07-13.pdf`) and summary of *United States v. Belmonte Cardozo*, 181 F.4th 461 (4th Cir. July 13, 2026).
9. `mcp_websearch_web_search(query='"Anibowei v. Bondi" "standing" OR "facial" OR "5th Cir" 2025')`
   - Returned Fifth Circuit slip opinion (`Anibowei v. Bondi`, No. 24-11042, Nov. 19, 2025) and *Anibowei* cert petition PDF.
10. `web_fetch` on `https://www.supremecourt.gov/DocketPDF/26/26-208/434109/20261130190405001_26-208_Anibowei_Opp.pdf`
    - Extracted the Solicitor General's merits and facial-challenge/threshold vehicle arguments against certiorari in *Anibowei*, No. 26-208.
11. `web_fetch` on `https://arklegal.ai/case/federal/1239068/anibowei-v-bondi` and `https://globalfreedomofexpression.columbia.edu/wp-content/uploads/2026/07/25-4239-2026-07-13.pdf`
    - Confirmed the Fifth Circuit reversed the Rule 12(b)(1) APA dismissal and affirmed under Rule 12(b)(6) on the rule of orderliness, and confirmed the Fourth Circuit in *Belmonte Cardozo* ruled solely on routine manual border search without reaching reasonable suspicion or good faith.
12. `mcp_websearch_web_search(query='"Anibowei v. Bondi" "en banc" OR "dissent" "March 20, 2026" OR "2026" 5th Cir')` and `mcp_websearch_web_search(query='"Anibowei" "Elrod" dissent "en banc" 2026')`
    - Checked whether rehearing en banc in *Anibowei* had written dissents.
13. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-604.html`
    - Verified live docket entries for *Daniel Samuel Eta v. United States*, No. 26-604 as of December 7, 2026 (no new filings or amicus briefs since the December 3 CFR).
14. `web_fetch` on `https://reason.com/wp-content/uploads/2026/08/Anibowei-v.-Blanche_Petition-for-Certiorari_8.14.26.pdf`
    - Verified from *Anibowei*'s petition appendix table of contents and text that the Fifth Circuit denied rehearing en banc on March 20, 2026 without written dissents.
