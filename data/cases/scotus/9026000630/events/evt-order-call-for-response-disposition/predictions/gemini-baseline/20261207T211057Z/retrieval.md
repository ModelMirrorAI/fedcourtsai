# Retrieval Log

Cell mode: `forward` (`cutoff: 2026-12-03`, `cut_kind: date`; unrestricted forward retrieval, strictly avoiding any external forecasts, odds, or fedcourtsai surfaces).

## 1. `fedcourts` CLI Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000630" --event "evt-order-call-for-response-disposition" --role predictor` and `uv run fedcourts query --help`
   - Purpose: Confirm canonical paths and `fedcourts query` flags.
   - Result: Confirmed `case_id = scotus/9026000630`, event path, and CLI filter syntax (no corpus reads).
2. `uv run fedcourts open-events --help`
   - Purpose: Check `open-events` options before querying corpus rows.
   - Result: Usage/help text only (no corpus reads).
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 20`
   - Purpose: Retrieve recent OT2026 granted SCOTUS priors and check whether a lead case on 8 U.S.C. § 1225(b)(2)(A) had already been granted.
   - Result: Returned 20 recent granted SCOTUS petitions, including `scotus/9026000104` (*Rhoney v. Barbosa da Cunha*, No. 26-104, 2d Cir., `date_cert_granted: 2026-10-01`, Counsel of Record D. John Sauer and Michael King Thomas Tan) and `scotus/9026000426` (*DHS v. D.V.D.*, No. 26-426, 1st Cir., `date_cert_granted: 2026-10-01`).
4. `uv run fedcourts query --court scotus --docket-number 26-104` and `uv run fedcourts query --court scotus --docket-number 26-630`
   - Stats: `ranged corpus reads: 17 GET(s), 4456448 byte(s)` (on `26-104`); `ranged corpus reads: 0 GET(s), 0 byte(s)` (on `26-630`).
   - Result: Retrieved full corpus metadata for granted lead case No. 26-104 (*Rhoney v. Barbosa da Cunha*) and target docket No. 26-630 (*Mullin v. Guerrero Orellana*).
5. `uv run fedcourts query --court scotus --docket-number 25-1415`, `uv run fedcourts query --court scotus --docket-number 26-43`, and `uv run fedcourts query --court scotus --docket-number 26-568`
   - Stats: `ranged corpus reads: 0 GET(s), 0 byte(s)` on each call.
   - Result: Retrieved companion § 1225(b)(2)(A) rows: No. 25-1415 (*Putra v. Lopez-Campos*, 6th Cir., distributed Sept. 28, 2026, unresolved/held), No. 26-43 (*Buenrostro-Mendez v. Blanche*, 5th Cir., unresolved/held), and No. 26-568 (*Quinones v. Rodriguez Vazquez*, 9th Cir., filed Oct. 29, 2026, distributed for Dec. 11, 2026 Conference).
6. `uv run fedcourts query --court scotus --attorney "D. John Sauer" --era 2020s --limit 40`
   - Result: CLI error (`No such option: --attorney`); no corpus reads.
7. `uv run fedcourts query --court scotus --era 2020s --include-open --limit 60`
   - Stats: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
   - Result: Checked recent open/resolved 2020s SCOTUS rows for additional companion petitions.
8. `uv run fedcourts query --court scotus --docket-number 26-426` and `uv run fedcourts query --court scotus --docket-number 26-599`
   - Stats: `ranged corpus reads: 0 GET(s), 0 byte(s)` on each call.
   - Result: Retrieved metadata for No. 26-426 (*DHS v. D.V.D.*) and No. 26-599 (*EEOC v. R.G. & G.R. Harris Funeral Homes*, unrelated).
9. `uv run fedcourts query --court scotus --docket-number 26-572` and `26-605`, `26-610`, `26-615`, `26-620`, `26-625`, `26-628`, `26-629`, `26-631`, `26-632`
   - Stats: `ranged corpus reads: 0 GET(s), 0 byte(s)` on each call.
   - Result: Retrieved No. 26-572 (*Padula v. Cirrus Rojas*, 7th Cir., filed Oct. 29, 2026, Counsel of Record D. John Sauer and Michael King Thomas Tan, distributed for Dec. 4, 2026 Conference); nearby sampled numbers were unrelated dockets.
10. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 15`
    - Stats: `ranged corpus reads: 0 GET(s), 0 byte(s)`.
    - Result: Retrieved 15 recent OT2026 GVR rows confirming `disposition: "gvr"` labeling and distribution counts on clean-up GVRs.

## 2. CourtListener MCP Calls

None attempted (the provisioned 84-page First Circuit decision `decision-below.txt` and `lower-court-docket.txt` were already complete, and companion Supreme Court dockets/petitions were retrieved via `fedcourts query` and official `supremecourt.gov` / `justice.gov` filings).

## 3. Web Search (`mcp_websearch_web_search`) and Fetch (`web_fetch`) Calls

1. `mcp_websearch_web_search`: `"Guerrero Orellana" "26-630" OR "Solicitor General" petition certiorari`
   - Result: Returned `supremecourt.gov/docket/docketfiles/html/public/26-630.html` and lower-court district opinion summaries (FindLaw, CLINIC, ACLU Massachusetts).
2. `mcp_websearch_web_search`: `"Buenrostro-Mendez" OR "Lopez-Campos" OR "Hernandez Alvarez" OR "Santillan Quiroz" site:supremecourt.gov`
   - Result: Returned the cert petition, BIO, and reply brief PDFs in *Rhoney v. Barbosa da Cunha*, No. 26-104 (confirming the exact Question Presented on 8 U.S.C. § 1225(b)(2)(A)), plus the cert petition PDF in *Quinones v. Rodriguez Vazquez*, No. 26-568, and *Buenrostro-Mendez v. Blanche*, No. 26-43.
3. `mcp_websearch_web_search`: `"Guerrero Orellana" site:justice.gov OR "26-630" site:justice.gov`
   - Result: No OSG brief page indexed yet for *Mullin v. Guerrero Orellana* (only unrelated *Urias-Orellana v. Bondi* and immigration rosters).
4. `mcp_websearch_web_search`: `"26-104" "Barbosa da Cunha" site:supremecourt.gov`
   - Result: Confirmed Oct. 1, 2026 cert grant in No. 26-104 (*Rhoney v. Barbosa da Cunha*), paper-only Rule 34.6 uplift to electronic filing upon grant, and Nov. 30, 2026 filing of Petitioner's opening merits brief.
5. `mcp_websearch_web_search`: `"26-104" ("Lopez-Campos" OR "Hernandez Alvarez" OR "Santillan Quiroz" OR "Cirrus Rojas" OR "Rodriguez Vazquez" OR "Buenrostro-Mendez" OR "Avila") site:supremecourt.gov`
   - Result: Returned merits-stage amicus briefs in No. 26-104 (Center for Renewing America; Sen. Eric Schmitt) and respondent's BIO in *Putra v. Lopez-Campos*, No. 25-1415.
6. `mcp_websearch_web_search`: `"26-568" "Rodriguez Vazquez" OR "Rodriguez_Vazquez" site:supremecourt.gov`
   - Result: Returned unrelated older search hits using similar tokens.
7. `mcp_websearch_web_search`: `("Santillan Quiroz" OR "Hernandez Alvarez" OR "Cirrus Rojas" OR "Buele Morocho" OR "Lopez Garcia") "26-104" site:supremecourt.gov`
   - Result: Returned additional docket entries on No. 26-104 showing merits briefing schedule (Petitioner's merits brief filed Nov. 30, 2026; Respondent's merits brief due Jan. 13, 2027).
8. `mcp_websearch_web_search`: `"Docket for 26-568" OR "26-568.html" OR "Rodriguez_Vazquez_Final.pdf" "QUESTION PRESENTED" OR "hold" site:supremecourt.gov`
   - Result: Returned unrelated order lists / older PDFs.
9. `mcp_websearch_web_search`: `"26-630" "Response Requested" OR "Guerrero Orellana" "26-104"`
   - Result: Returned the Dec. 2, 2026 `Response Requested. (Due January 4, 2027)` entry on No. 26-630's docket page and district-court filings.
10. `mcp_websearch_web_search`: `"26-568" "Quinones" OR "Rodriguez Vazquez" site:supremecourt.gov`
    - Result: Failed with `search provider unreachable (ConnectError)`.
11. `mcp_websearch_web_search`: `"Mullin" "Guerrero" OR "Barbosa da Cunha" site:justice.gov/osg`
    - Result: Returned the SG's hold petition in *Quinones v. Rodriguez Vazquez* (`justice.gov/osg/media/1469476/dl?inline=`) explicitly asking the Court to hold pending *Rhoney v. Barbosa da Cunha*, No. 26-104, plus OSG brief pages for *Barbosa da Cunha* and *DHS v. D.V.D.*
12. `web_fetch`: `https://www.supremecourt.gov/docket/docketfiles/html/public/26-568.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-104.html`
    - Result: Retrieved full docket tables for No. 26-568 (filed Oct. 28, 2026; waiver Nov. 16; distributed Nov. 24 for Dec. 11, 2026 Conference) and No. 26-104.
13. `mcp_websearch_web_search`: `"pending its decision in Barbosa da Cunha" OR "Guerrero Orellana" "1225(b)(2)(A)" site:justice.gov/osg`
    - Result: Returned the SG's hold petition in *Padula v. Cirrus Rojas* (`justice.gov/osg/media/1470101/dl?inline=`), also asking the Court to hold pending *Barbosa da Cunha*.
14. `web_fetch`: `https://www.supremecourt.gov/docket/docketfiles/html/public/26-630.html`
    - Result: Verified every docket entry on No. 26-630 through Dec. 2, 2026 (`Response Requested. (Due January 4, 2027)`), confirming no later filings as of Dec. 7, 2026.
15. `mcp_websearch_web_search`: `"Cirrus Rojas" OR "Santillan Quiroz" OR "Hernandez Alvarez" site:supremecourt.gov/docket/docketfiles`
    - Result: Returned unrelated *Cirrus Design Corp.* docket pages and *DHS v. D.V.D.* (No. 26-426) docket snippet.
16. `mcp_websearch_web_search`: `"Guerrero Orellana" ("26-630" OR "26-104" OR "1252(f)" OR "petition for a writ of certiorari")`
    - Result: Returned No. 26-630 docket page and Judge Saris's district-court opinion summary noting § 1252(f)(1) discussion at the district-court stage.
17. `mcp_websearch_web_search`: `"Guerrero Orellana" OR "25-2152" OR "26-1094" site:justice.gov`
    - Result: Confirmed *Mullin v. Guerrero Orellana* is not yet posted on `justice.gov`.
18. `mcp_websearch_web_search`: `"Padula v. Cirrus Rojas" OR "Santillan Quiroz" OR "Hernandez Alvarez" site:justice.gov/osg`
    - Result: Returned OSG brief page `justice.gov/osg/brief/padula-v-cirrus-rojas` identifying its SCOTUS docket number as **No. 26-572**.
19. `web_fetch`: `https://www.justice.gov/osg/brief/mullin-v-guerrero-orellana` and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-572.html`
    - Result: Direct fetch of `justice.gov/osg/brief/mullin-v-guerrero-orellana` was restricted/unavailable; `supremecourt.gov` docket for No. 26-572 (*Padula v. Cirrus Rojas*) returned full entries confirming the identical Rule 34.6 paper-only filing (Oct. 28), ACLU waiver (Nov. 10), distribution (Nov. 17 for Dec. 4 Conference), and pre-Conference **Response Requested** (Nov. 24, due Dec. 24, 2026).
20. `web_fetch`: `https://www.supremecourt.gov/DocketPDF/26/26-572/432399/20261110133108868_2026.11.10%20Waiver%20Letter%20to%20SCOTUS%20Clerk%20-%20Padula%20v%20Cirrus%20Rojas.pdf` and `https://www.supremecourt.gov/DocketPDF/26/26-568/431052/20261028164704135_Rodriguez_Vazquez_Final.pdf`
    - Result: Confirmed verbatim SG hold-for-*Barbosa da Cunha* prayer in No. 26-568 and ACLU's explicit waiver letter citing *Rhoney v. Barbosa da Cunha*, No. 26-104, in No. 26-572.
21. `mcp_websearch_web_search`: `("Santillan Quiroz" OR "Hernandez Alvarez" OR "Castanon-Nava") "Barbosa da Cunha" OR "1225(b)(2)(A)" petition certiorari`
    - Result: Returned the original July 2026 *Barbosa da Cunha* petition PDF (`justice.gov`) explaining the earlier pre-grant relationship between *Lopez-Campos* (No. 25-1415) and *Barbosa da Cunha* (No. 26-104).
