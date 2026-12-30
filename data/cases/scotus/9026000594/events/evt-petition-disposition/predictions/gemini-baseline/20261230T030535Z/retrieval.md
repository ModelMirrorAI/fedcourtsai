# Retrieval Log (`scotus/9026000594`, `evt-petition-disposition`, `forward` mode)

All lookups beyond the provisioned files in `data/cases/scotus/9026000594/record/` and `metrics/statpack.md` are logged below, including failed or refused CLI invocations. No external forecasts, odds, or commentary predicting the outcome of No. 26-594 or companion No. 26-589 were queried or encountered.

## 1. Local / Ranged Corpus Lookups (`fedcourts` CLI)

1. `uv run fedcourts paths --court "scotus" --docket "9026000594" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - No ranged corpus reads; resolved case/event paths and CLI option help.
2. Chained corpus prior sweep:
   - `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
     - Transfer line: `ranged corpus reads: 40 GET(s), 10485760 byte(s)`
     - Returned 10 recent OT2026 SCOTUS grants, including paired SG + private companion grants `26-96` (*Department of the Interior v. Shoshone-Bannock Tribes*) / `26-109` (*J.R. Simplot Co. v. Shoshone-Bannock Tribes*) and `26-199` (*HISA v. NHBPA*) / `26-201` (*FTC v. NHBPA*).
   - `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10`
     - Returned 10 recent OT2026 GVR rows (including `26-116` *Allen v. Caster*).
   - `uv run fedcourts query --court scotus --merits-judgment any --case-name "Alliance for Hippocratic" --limit 5`
     - Returned *FDA v. Alliance for Hippocratic Medicine* (`23-235`) and *Danco Laboratories v. Alliance for Hippocratic Medicine* (`23-236`).
3. `uv run fedcourts open-events --help` and `uv run fedcourts open-events --court scotus | head -n 50`
   - Refused on the second command (no ranged reads): `open-events` requires `--docket` or `--docket-number` for a single case rather than listing court-wide open events.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 40`
   - Transfer line: `ranged corpus reads: 62 GET(s), 16252928 byte(s)`
   - Returned 40 recent 2020s SCOTUS cert grants to check whether any other Tucker Act / federal grant-termination petition had already been granted in OT2026.
5. `uv run fedcourts query --court scotus --case-name "Sustainability Institute" --limit 5` (chained with `Solutions in Hometown`, `Thakur`, `Climate United`)
   - Refused (Exit Code 2, no ranged reads): `--case-name is served over the rows carrying a merits judgment only; add --merits-judgment any`.
6. `uv run fedcourts query --court scotus --docket-number 26-210`
   - Transfer line: `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
   - Returned `scotus/9026000210` (*Donald J. Trump, et al. v. Neeta Thakur, et al.*), SG petition from CA9 `25-4249`, `disposition: "denied"` on `2026-11-16` (`distribution_count: 1`).
7. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 25`
   - Transfer line: `ranged corpus reads: 50 GET(s), 13107200 byte(s)`
   - Returned 25 recent SCOTUS GVR dispositions and distribution counts.
8. `uv run fedcourts query --court scotus --originating-court cadc --disposition granted --era 2020s --limit 20`
   - Refused (Exit Code 2, no ranged reads): `No such option: --originating-court`.
9. Chained companion-pair lookup:
   - `uv run fedcourts query --court scotus --docket-number 23-235` (`ranged corpus reads: 19 GET(s), 4980736 byte(s)`)
   - `uv run fedcourts query --court scotus --docket-number 23-236`
   - `uv run fedcourts query --court scotus --docket-number 26-109`
   - `uv run fedcourts query --court scotus --docket-number 26-199`
   - `uv run fedcourts query --court scotus --docket-number 26-201`
   - Returned full rows confirming consolidated plenary grants for both petitions in *FDA/Danco*, *DOI/Simplot*, and *HISA/FTC*.
10. Chained lookup around *Twitter v. Taamneh*:
    - `uv run fedcourts query --court scotus --docket-number 21-1496` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — returned *Twitter, Inc. v. Taamneh* (`granted`, Google and Facebook participating as Rule 12.6 respondents supporting petitioner).
    - `uv run fedcourts query --court scotus --docket-number 21-1497` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — unrelated docket (*YoungBear v. Miller*).
    - `uv run fedcourts query --court scotus --docket-number 21-1498` (`ranged corpus reads: 0 GET(s), 0 byte(s)`) — unrelated docket (*Herterich v. San Francisco*).
11. Chained SG + private companion lookup:
    - `uv run fedcourts query --court scotus --docket-number 23-1300` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — *NRC v. Texas* (`granted`, `distribution_count: 1`).
    - `uv run fedcourts query --court scotus --docket-number 23-1312` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — *Interim Storage Partners, LLC v. Texas* (`granted`, `distribution_count: 1`).
    - `uv run fedcourts query --court scotus --docket-number 24-354` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — *FCC v. Consumers' Research* (`granted`, `distribution_count: 2`).
    - `uv run fedcourts query --court scotus --docket-number 24-422` (`ranged corpus reads: 0 GET(s), 0 byte(s)`) — *SHLB Coalition v. Consumers' Research* (`granted`, `distribution_count: 2`).
12. Chained *Arthrex* and *Calumet* lookup:
    - `uv run fedcourts query --court scotus --docket-number 19-1434` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — *United States v. Arthrex* (`granted`, `distribution_count: 2`, `vacated`).
    - `uv run fedcourts query --court scotus --docket-number 19-1458` (`ranged corpus reads: 1 GET(s), 262144 byte(s)`) — *Arthrex, Inc. v. Smith & Nephew* (`granted`, `distribution_count: 2`).
    - `uv run fedcourts query --court scotus --docket-number 19-1459` (`ranged corpus reads: 0 GET(s), 0 byte(s)`) — *Polaris Innovations Ltd. v. Kingston Technology Co.* (held for *Arthrex*, `disposition: "gvr"`, `distribution_count: 3`).
    - `uv run fedcourts query --court scotus --docket-number 23-1229` (`ranged corpus reads: 0 GET(s), 0 byte(s)`) — *EPA v. Calumet Shreveport Refining* (`granted`, `distribution_count: 3`, `merits_decided: "2025-06-18"`, `merits_judgment: "vacated"`).
13. `uv run fedcourts query --court scotus --docket-number 23-1230`
    - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned *Growth Energy, et al. v. Calumet Shreveport Refining, L.L.C., et al.* (`scotus/72479538`), companion petition from the same Fifth Circuit judgment (`22-60266, 22-60425, 22-60433, 22-60434`), held while Growth Energy participated as a Rule 12.6 respondent in `23-1229`, redistributed for cleanup conference (`distributed_for_conference: "2025-06-26"`, `distribution_count: 4`), and resolved as `disposition: "gvr"` on `2025-06-30`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Department of Education v. California", num_results=5)` — returned 4 results, identifying `604 U.S. 650` (2025-04-04, cluster `10373019`, per curiam opinion `11812489`).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="National Institutes of Health v. American Public Health", num_results=5)` — returned 0 results under full caption match.
3. `mcp_courtlistener_search(type="o", court="ca4", case_name="Sustainability Institute v. Trump", num_results=5)` — returned 1 result (`165 F.4th 817`, 2026-04-29, opinion `11587193`).
4. `mcp_courtlistener_read_document(opinion_id=11812489)` — read full text (`7,018` chars) of *Department of Education v. California*, 604 U.S. 650 (2025) (5–4 stay on Tucker Act grounds; Roberts, C.J., and Sotomayor, Kagan, and Jackson, JJ., dissenting).
5. `mcp_courtlistener_search(type="o", court="scotus", q=""American Public Health" "Tucker Act"", num_results=5)` — returned 0 results in opinion index.
6. `mcp_courtlistener_read_document(opinion_id=11587193, chunk_index=0, chunk_size=8000)` — read opening chunk of *The Sustainability Institute v. Trump*, 165 F.4th 817 (4th Cir. 2026) (Fourth Circuit Tucker Act grant-termination decision).
7. `mcp_courtlistener_search(type="o", case_name="Thakur v. Trump", num_results=5)` — returned 7 results (`148 F.4th 1096` and related CA9 / N.D. Cal. opinions).
8. `mcp_courtlistener_search(type="o", court="ca1", case_name="New York v. Trump", num_results=5)` — returned 2 results (`133 F.4th 51` and `171 F.4th 1`, 2026-03-16).

## 3. Web Searches (`websearch` MCP)

1. `mcp_websearch_web_search(query=""26-589" "Climate United Fund" site:supremecourt.gov OR site:justice.gov", max_results=5)` — returned `supremecourt.gov` DocketPDF snippets for No. 26-589 filings (State Banks BIO, SG cert reply, Senator Capito et al. amicus brief, SG extension letter).
2. `mcp_websearch_web_search(query="("Sustainability Institute" OR "Solutions in Hometown" OR "Thakur") "Tucker Act" site:supremecourt.gov", max_results=5)` — returned `supremecourt.gov` DocketPDF snippet for SG cert reply in No. 26-210 (*Trump v. Thakur*, explaining CA9 had already agreed with the Government that APA claims were barred by the Tucker Act).
3. `mcp_websearch_web_search(query=""26-589" "Zeldin" "QUESTIONS PRESENTED" site:supremecourt.gov OR site:justice.gov", max_results=5)` — returned `supremecourt.gov` DocketPDF snippets of Questions Presented and introductions in No. 26-589 petition, BIOs, and SG reply (noting the 20-month D.C. Circuit administrative stay over ~$16B expires if cert is denied).
4. `mcp_websearch_web_search(query="("26-594" OR "Citibank's petition" OR "companion petition") site:supremecourt.gov/DocketPDF/26/26-589", max_results=5)` — returned Citibank's November 17, 2026 Rule 12.6 notice in No. 26-589 and SG's November 11, 2026 letter opposing a 30-day extension so the Court can hear the cases in OT2026.
5. `mcp_websearch_web_search(query=""QUESTIONS PRESENTED" "ZELDIN" "Tucker Act" site:supremecourt.gov/DocketPDF/26/26-589", max_results=5)` — returned `supremecourt.gov` snippets from No. 26-589 petition, BIOs, and SG reply.
6. `mcp_websearch_web_search(query=""injunction against Citibank" OR "Citibank's petition" OR "No. 26-594" site:supremecourt.gov/DocketPDF/26/26-589", max_results=5)` — returned `supremecourt.gov` snippets from No. 26-589 filings referencing Citibank's Rule 12.6 status and companion petition.
7. `mcp_websearch_web_search(query=""Citibank" "20261221185032481" OR "Citibank" "grant" site:supremecourt.gov/DocketPDF/26/26-589/438313", max_results=5)` — returned snippet from SG's December 21, 2026 cert reply in No. 26-589 addressing respondents' argument that the injunction compels specific performance only from Citibank.
8. `mcp_websearch_web_search(query=""American Public Health" "2658" "Barrett" "Kavanaugh" "Tucker Act"", max_results=5)` — returned client-alert and Court of Federal Claims order summaries confirming the exact 2025 vote alignment in *NIH v. American Public Health Ass'n*, 145 S. Ct. 2658 (2025) (Thomas, Alito, Gorsuch, Kavanaugh for full stay; Barrett concurring in partial stay; Roberts, Sotomayor, Kagan, Jackson dissenting from grant-termination stay).
9. `mcp_websearch_web_search(query=""petition for a writ of certiorari is granted" "judgment is vacated, and the case is remanded" "in light of" "26-" OR "25-" OR "24-" site:supremecourt.gov/orders", max_results=5)` — returned 2026 SCOTUS Order Lists showing GVR summary-disposition formatting.
10. `mcp_websearch_web_search(query=""Rule 12.6" "hold" "petition" "companion" site:supremecourt.gov", max_results=5)` — returned Rule 12.6 filings in No. 26-589 and historical cases (*Kelly*, *Taamneh*).
11. `mcp_websearch_web_search(query=""Twitter, Inc. v. Taamneh" "21-1496" ("Google" OR "Facebook") "petition for a writ of certiorari" site:supremecourt.gov/orders", max_results=5)` — returned SCOTUS Journal and Order Lists confirming no separate cert petitions were filed by Google/Facebook in *Taamneh*.
12. `mcp_websearch_web_search(query=""24-354" "24-422" "Competitive Carriers" site:supremecourt.gov", max_results=5)` — returned *Consumers' Research* briefs confirming Competitive Carriers Association was a co-petitioner inside No. 24-422.
13. `mcp_websearch_web_search(query=""consolidated, and a total of one hour is allotted for oral argument" ("denied" OR "held") site:supremecourt.gov/orders", max_results=5)` — returned SCOTUS consolidation orders (*Match-E-Be-Nash-She-Wish Band / Salazar v. Patchak*, *Perez / Nickols v. Mortgage Bankers*, *United States v. Arthrex*).
14. `mcp_websearch_web_search(query="("26-96" "26-109") OR ("26-199" "26-201") site:supremecourt.gov/orders", max_results=5)` — returned December 11 and December 16, 2026 Miscellaneous Orders consolidating Nos. 26-199/26-201 and Nos. 26-96/26-109.
15. `mcp_websearch_web_search(query=""judgment is reversed" "petition for a writ of certiorari is denied" "companion" OR "held" site:supremecourt.gov", max_results=5)` — returned general SCOTUS Order Lists and cert filings.
16. `mcp_websearch_web_search(query=""for further consideration in light of" ("070224zor" OR "063023zor" OR "063025zor" OR "062926zor" OR "CERTIORARI -- SUMMARY DISPOSITIONS") site:supremecourt.gov/orders", max_results=5)` — returned June–December 2026 SCOTUS Order Lists showing post-merits GVR summary dispositions.
17. `mcp_websearch_web_search(query=""companion petition" ("held" OR "hold") ("GVR" OR "denied as moot" OR "vacated" OR "Rule 12.6") "same judgment" site:supremecourt.gov", max_results=5)` — returned cert filings discussing hold-and-GVR practice (*Arthrex* / *Polaris*).
18. `mcp_websearch_web_search(query=""23-1229" "Growth Energy" "petition for a writ of certiorari" site:supremecourt.gov", max_results=5)` — identified companion docket No. 23-1230 (*Growth Energy v. Calumet Shreveport Refining*), then queried in the local corpus above.
