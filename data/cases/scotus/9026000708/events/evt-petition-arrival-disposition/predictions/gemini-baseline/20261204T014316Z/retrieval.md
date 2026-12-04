# Retrieval Audit Log

Mode: `forward` (`record/context.json` carries `"mode": "forward"`, `"cutoff": "2026-12-04"`). No published or external forecast of *Tavaris Banks v. United States* (No. 26-708) was sought or encountered.

## 1. Corpus CLI Queries (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 10 recent OT2026 SCOTUS denials to verify schema and corpus connectivity.
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - `ranged corpus reads: 41 GET(s), 10747904 byte(s)`
   - Returned 10 recent OT2026 SCOTUS grants to inspect recent grant distribution counts and metadata.
3. `uv run fedcourts query --court scotus --docket-number 23-437`
   - `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Returned *Anthony A. Anderson v. United States* (`scotus/72480012`, CAAF `22-0193`): cert denied `2024-02-20` on `distribution_count: 1`, `salience_version: "sal-v10"`.
4. `uv run fedcourts query --court scotus --docket-number 25-685`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned *Robert D. Schneider v. United States* (`scotus/73279533`, counsel John Michael Fredericks, CAAF): cert denied `2026-01-12` on `distribution_count: 1`.
5. `uv run fedcourts query --court scotus --docket-number 26-574`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached in range session; printed inside chained call)
   - Returned *Brock T. Anderson v. United States* (`scotus/9026000574`, counsel John Michael Fredericks, CAAF `26-0259`): docketed Oct. 30, 2026, distributed for Dec. 4, 2026 conference (`distribution_count: 1`, `response_requested: null`).
6. `uv run fedcourts query --court scotus --docket-number 25-6623`
   - Returned *Hamed Kian v. Florida* (`scotus/9025006623`): cert granted June 15, 2026.
7. `uv run fedcourts query --court scotus --docket-number 26-131`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned *Jonatan O. RosarioMartinez v. United States* (`scotus/9026000131`, CAAF `25-0102`): docketed `2026-07-29` (after *Kian v. Florida* grant), distributed once (`2026-09-28`), cert denied `2026-10-05` with no hold for *Kian*.
8. `uv run fedcourts query --court scotus --docket-number 23-242`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned *Jonathan M. Martinez v. United States* (`scotus/72479801`, CAAF consolidated 16-petitioner challenge): cert denied `2024-02-20` on `distribution_count: 1`.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", q='"83 M.J. 291" OR ("Article 52" AND "Ramos")', num_results=20)`
   - Located *United States v. Anderson*, No. 22-0193/AF (C.A.A.F. June 29, 2023), and subsequent service CCA opinions (*Causey*, *Colletti*, *Peters*, *RosarioMartinez*, *Wheeler*) applying *Anderson*.
2. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2024-01-01", q='"Armed Forces" OR "83 M.J. 291" OR "court-martial" AND "unanimous"', num_results=20)`
   - Returned `0` SCOTUS opinions/separate writings since 2024-01-01 discussing court-martial unanimity or `83 M.J. 291`, confirming zero separate opinions respecting denial.
3. `mcp_courtlistener_search(type="o", q='"Kian v. Florida" OR "25-6623"', num_results=10)`
   - Returned 28 Florida District Court of Appeal decisions citing *Kian v. Florida* (`25-6623`) on Florida's 6-person felony jury rule.
4. `mcp_courtlistener_search(type="o", q='"22-0193/AF"', num_results=5)`
   - Retrieved opinion metadata (`opinion_id=9406126`) for CAAF's lead decision in *United States v. Anderson*.
5. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2024-01-01", q='"Ramos v. Louisiana" AND ("court-martial" OR "Uniform Code of Military Justice" OR "sixth-person" OR "six-person" OR "Williams v. Florida" OR "Kian")', num_results=20)`
   - Returned `0` matching SCOTUS opinions, confirming no written SCOTUS opinions linking *Ramos*/*Kian* to courts-martial.
6. `mcp_courtlistener_read_document(opinion_id=9406126, chunk_index=[0, 1, 2], chunk_size=8000)` and `mcp_courtlistener_read_document(opinion_id=9406126, chunk_index=[3, 4, 5], chunk_size=8000)`
   - Read CAAF's 5–0 opinion in *United States v. Anderson*, 83 M.J. 291 (C.A.A.F. 2023), verifying its Sixth Amendment text analysis and Fifth Amendment *Weiss* due-process analysis.

## 3. Open-Web / Official Docket Retrieval (`forward` mode)

1. `google_web_search` on `"United States v. Anderson" "83 M.J. 291" certiorari "unanimous" court-martial` and `"Kian v. Florida" "25-6623" Supreme Court`:
   - Identified the Sixth Amendment 12-person felony jury question in *Kian v. Florida* (No. 25-6623, granted June 15, 2026, set for argument Jan. 13, 2027) and the pending CAAF petition in *Brock T. Anderson v. United States* (No. 26-574).
2. `google_web_search` restricted to `site:supremecourt.gov` (`"Article 52" "Ramos" "court-martial"`, `"83 M.J. 291"`, `"John Michael Fredericks" "Armed Forces"`, `"non-unanimous" "Article 52" "Kian v. Florida"`, `"hold this case pending resolution of Kian v. Florida"`, `"Does the Fifth Amendment's Due Process Clause permit conviction in a court-martial by the non-unanimous vote"`):
   - Identified *Martinez* (No. 23-242), *Schneider* (No. 25-685), *RosarioMartinez* (No. 26-131), and *Brock T. Anderson* (No. 26-574), confirming that *Brock T. Anderson* carries the verbatim Question Presented and *Kian* hold request by the same counsel.
3. `web_fetch` on official `supremecourt.gov` docket pages:
   - `https://www.supremecourt.gov/docket/docketfiles/html/public/26-574.html` (*Brock T. Anderson v. United States*)
   - `https://www.supremecourt.gov/docket/docketfiles/html/public/26-708.html` (*Tavaris Banks v. United States* — confirmed unchanged from `2026-12-04.json` snapshot, response due Jan. 4, 2027)
   - `https://www.supremecourt.gov/docket/docketfiles/html/public/26-239.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/25-685.html` (*Schneider v. United States* — denied Jan. 12, 2026)
   - `https://www.supremecourt.gov/docket/docketfiles/html/public/26-131.html` (*RosarioMartinez v. United States* — SG waiver Aug. 11, 2026, cert denied Oct. 5, 2026 without hold for *Kian*).
