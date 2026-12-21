# Retrieval Log — `scotus/9526000886` / `evt-motion-disposition`

## 1. Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court scotus --docket 9526000886 --event evt-motion-disposition --role predictor`
   - Local path check; no ranged corpus reads.
2. `uv run fedcourts query --help`
   - Checked structured filter flags before querying; no ranged corpus reads.
3. `uv run fedcourts query --court scotus --era 2020s --decided-before 2026-12-18 --limit 15`
   - Stderr: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
   - Returned: 15 resolved OT2026 SCOTUS cert petitions and substantive applications prior to December 18, 2026, including `26A861` (*Julie Russell v. Bruce Calder*, denied in 1 day without response request or referral) and `26A458` (*K.M.K. v. Washington Interscholastic Activities Association*, response requested, referred to Court, 4 amicus briefs, denied).
4. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Arbitr" --decided-before 2026-12-18 --limit 10` (executed once chained immediately after lookup #3 above, and re-run once standalone to verify its transfer and note output)
   - Stderr (standalone verification run): `ranged corpus reads: 113 GET(s), 29622272 byte(s)`
   - Returned: 0 rows (`note: merits-judgment filter: no judged row matched in scope (scotus)` — no parsed-judgment SCOTUS caption matched literal substring `"Arbitr"`).
5. `uv run fedcourts query --court scotus --include-applications --originating-court ca9 --decided-before 2026-12-18 --limit 20`
   - Failed with CLI usage error (`No such option: --originating-court`); no ranged corpus reads.
6. `uv run fedcourts query --court scotus --include-applications --disposition granted --era 2020s --decided-before 2026-12-18 --limit 15`
   - Stderr: `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
   - Returned: 15 granted OT2026 applications (predominantly time-extension grants admitted by `--include-applications`, e.g., `26A862`, `26A869`).
7. `uv run fedcourts query --court scotus --disposition granted --era 2020s --decided-before 2026-12-18 --limit 30`
   - Stderr: `ranged corpus reads: 22 GET(s), 5767168 byte(s)`
   - Returned: 30 granted OT2026 cert petitions and substantive applications, including 9 granted OT2026 substantive applications (`26A560`, `26A512`, `26A476`, `26A428`, `26A406`, `26A308`, `26A388`, `26A326`, `26A274`), confirming all recent interim grants involved federal/state sovereign applicants or high-salience election challenges rather than private commercial disputes.
8. `uv run fedcourts query --court scotus --disposition denied --era 2020s --decided-before 2026-12-18 --limit 40`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm local corpus service cache)
   - Returned: 40 recently denied OT2026 cert petitions and substantive applications (`26A861`, `26A458`, and December 14, 2026 conference denials).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="AIG Baker Sterling Heights", court="ca11", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Returned 2 clusters, locating *AIG Baker Sterling Heights, LLC v. American Multi-Cinema, Inc.*, 579 F.3d 1268 (11th Cir. 2009) (`cluster_id=78449`, `opinion_id=78449`).
2. `mcp_courtlistener_search(type="o", case_name="Thai-Lao Lignite", court="ca2", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Returned 2 clusters, locating *Thai-Lao Lignite (Thailand) Co. v. Government of the Lao People's Democratic Republic*, 864 F.3d 172 (2d Cir. 2017) (`cluster_id=8443402`, `opinion_id=8414787`).
3. `mcp_courtlistener_search(type="o", q='"60(b)(5)" "New York Convention"', filed_before="2026-12-18", num_results=15, fields=["caseName", "court_id", "citation", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Returned 11 opinions total nationwide mentioning both terms, including *Compañía de Inversiones Mercantiles S.A. v. Grupo Cementos de Chihuahua S.A.B. de C.V.*, 58 F.4th 429 (10th Cir. 2023), *Thai-Lao Lignite*, 864 F.3d 172 (2d Cir. 2017), and *Steel Corp. of the Philippines v. International Steel Services, Inc.*, 354 F. App'x 689 (3d Cir. 2009) (`opinion_id=8475216`), confirming no circuit has allowed pre-award payment offsets under Rule 60(b)(5) against an un-annulled foreign arbitral award.
4. `mcp_courtlistener_read_document(opinion_id=78449, chunk_index=[0, 1], chunk_size=8000)`
   - Read majority opinion in *AIG Baker*, 579 F.3d at 1269–74.
5. `mcp_courtlistener_search_document(opinion_id=[8414787, 8475216], query="60(b)", snippet_size=500)`
   - Retrieved 20 snippets in *Thai-Lao Lignite* (65 matches) and snippets in *Steel Corp. of the Philippines* analyzing Rule 60(b), `9 U.S.C. §§ 13, 208`, and Article V of the New York Convention.
6. `mcp_courtlistener_read_document(opinion_id=8475216, chunk_index=0, chunk_size=8000)`
   - Read opening chunk of *Steel Corp. of the Philippines*, 354 F. App'x 689 (3d Cir. 2009).
7. `mcp_courtlistener_read_document(opinion_id=78449, chunk_index=[4, 5, 6], chunk_size=8000)`
   - Read end of majority opinion and Judge Kravitch's partial dissent in *AIG Baker*, 579 F.3d at 1276–79.
8. `mcp_courtlistener_search(type="o", q='"AIG Baker" "60(b)(5)"', filed_before="2026-12-18", num_results=20, fields=["caseName", "court_id", "citation", "dateFiled", "cluster_id", "snippet"])`
   - Returned 11 citing opinions nationwide, locating *Wells Fargo Bank, N.A. v. WMR e-PIN, LLC*, 653 F.3d 702 (8th Cir. 2011) (`opinion_id=613100`).
9. `mcp_courtlistener_search_document(opinion_id=613100, query="AIG Baker", snippet_size=700)`
   - Retrieved 2 matching excerpts in *Wells Fargo Bank*, 653 F.3d at 715.
10. `mcp_courtlistener_read_document(opinion_id=613100, chunk_index=[13, 14], chunk_size=4000)`
    - Read *Wells Fargo Bank*, 653 F.3d at 715–16, rejecting reliance on `9 U.S.C. § 13` and *AIG Baker* to raise pre-award matters under Rule 60(b)(5).

## 3. Web Searches

None attempted.
