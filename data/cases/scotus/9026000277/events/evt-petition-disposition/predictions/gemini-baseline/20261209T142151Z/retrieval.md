# Retrieval Log (`scotus/9026000277` — `evt-petition-disposition`)

Mode: `forward` (`cutoff: null`, `decided_before: null`).

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court scotus --docket 9026000277 --event evt-petition-disposition --role predictor`
   - Result: resolved `case_id = scotus/9026000277`, `corpus = corpus/corpus.db`, and `event = data/cases/scotus/9026000277/events/evt-petition-disposition/event.yaml`. (No ranged corpus read.)
2. `uv run fedcourts query --help`
   - Result: printed structured filter options for `fedcourts query`. (No ranged corpus read.)
3. `uv run fedcourts query --court scotus --salience-band state --originating-court cadc --status resolved --limit 25`
   - Result: CLI usage error (`No such option: --salience-band`); re-issued with supported flags below. (No ranged corpus read.)
4. `uv run fedcourts query --court scotus --docket-number 26-298 --include-open && uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 20`
   - Transfer stderr line: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: returned the corpus row for vided companion docket `scotus/9026000298` (*Chamber of Commerce of the United States, et al. v. Environmental Protection Agency, et al.*, No. 26-298, listing counsel blocks including Elbert Lin, D. John Sauer, Seth L. Johnson, Alexandra Caitlin Lim, and Brunn Wall Roysden III) plus 20 resolved 2020s granted SCOTUS certiorari priors.

## 2. CourtListener MCP (`courtlistener`)

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Whitman v. American Trucking"`, `num_results=3`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"]`)
   - Result: 1 match — *Whitman v. American Trucking Assns., Inc.*, 531 U.S. 457 (2001), `cluster_id=118410`, `opinion_id=118410`.
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Michigan v. EPA"`, `num_results=3`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"]`)
   - Result: 1 match — *Michigan v. EPA*, 576 U.S. 743 (2015), `cluster_id=2812587`, `opinion_id=2812587`.
3. `mcp_courtlistener_search_document` (`opinion_id=118410`, `query="109(d)"`, `snippet_size=400`)
   - Result: 2 snippets from *Whitman*, 531 U.S. at 462–63, 470, discussing five-year review under CAA § 109(d)(1), `42 U.S.C. § 7409(d)(1)`, and CASAC economic-effects advice under `§ 7409(d)(2)(C)(iv)`.
4. `mcp_courtlistener_search_document` (`opinion_id=118410`, `query="economic costs"`, `snippet_size=400`)
   - Result: 7 snippets from *Whitman*, 531 U.S. at 467–74, holding that `§ 7409(b)` does not permit economic implementation costs to be considered in setting NAAQS.
5. `mcp_courtlistener_search_document` (`opinion_id=2812587`, `query="Whitman"`, `snippet_size=400`)
   - Result: 6 snippets from *Michigan v. EPA*, 576 U.S. 743, describing *Whitman*'s "modest principle" and distinguishing threshold `"appropriate and necessary"` regulatory decisions under `42 U.S.C. § 7412(n)(1)(A)`.
6. `mcp_courtlistener_search_document` (`opinion_id=2812587`, `query="pay no attention to cost"`, `snippet_size=400`)
   - Result: 0 literal matches.
7. `mcp_courtlistener_search_document` (`opinion_id=2812587`, `query="Kavanaugh"`, `snippet_size=400`)
   - Result: 2 snippets from *Michigan v. EPA* citing and quoting Judge Kavanaugh's separate opinion below in *White Stallion Energy Center, LLC v. EPA*, 748 F.3d 1222, 1266 (D.C. Cir. 2014).

## 3. Web Search MCP (`websearch`) and Web Fetch

1. `mcp_websearch_web_search` (`query=""Brief of Federal Respondents in support" OR "acquiesce" certiorari "Solicitor General" grant rate Supreme Court"`, `max_results=5`)
   - Result: empirical legal scholarship on Solicitor General cert-stage recommendations and grant rates.
2. `mcp_websearch_web_search` (`query=""26-277" "26-298" "Kentucky" "Environmental Protection Agency" NAAQS PM2.5 certiorari"`, `max_results=5`)
   - Result: docket PDF metadata for Nos. 26-277 and 26-298 and Harvard EELP regulatory tracker timeline confirming pending status.
3. `mcp_websearch_web_search` (`query=""Kentucky_Chamber_cert_response" OR ("Brief for the Federal Respondents" "26-277" "26-298")"`, `max_results=5`)
   - Result: located the Department of Justice OSG copy of *Brief for the Federal Respondents in Support of Petitioners* in Nos. 26-277 and 26-298 (`https://www.justice.gov/osg/media/1464421/dl?inline=` and `https://www.justice.gov/sites/default/files/2026-10/kentucky_chamber_cert_response.pdf`), noting the D.C. Circuit opinion citation at `179 F.4th 963`.
4. `mcp_websearch_web_search` (`query=""Solicitor General" "in support" certiorari "Environmental Protection Agency" OR "Clean Air Act" 2025 OR 2026"`, `max_results=5`)
   - Result: returned Kentucky AG and Supreme Court PDF links for the No. 26-277 cert petition.
5. `mcp_websearch_web_search` (`query=""BRIEF FOR THE FEDERAL RESPONDENTS IN SUPPORT OF PETITIONERS" OR "BRIEF FOR RESPONDENTS IN SUPPORT OF PETITIONERS" site:justice.gov/osg OR site:scotusblog.com"`, `max_results=8`)
   - Result: historical OSG/SCOTUSblog filings supporting petitioners.
6. `mcp_websearch_web_search` (`query=""Warren Petersen" "Steve Montenegro" "26-298" OR "PM2.5" dismiss"`, `max_results=5`)
   - Result: background on Arizona legislative leaders Warren Petersen and Steve Montenegro (co-petitioners in No. 26-298).
7. `mcp_websearch_web_search` (`query="site:justice.gov "kentucky_chamber_cert_response.pdf" "certiorari" OR "Question" OR "cost" OR "thorough review""`, `max_results=8`)
   - Result: excerpts from OSG's *Brief for the Federal Respondents in Support of Petitioners* showing OSG supports certiorari on both the `§ 7409(d)(1)` thorough-review question and the midcycle cost-consideration question.
8. `mcp_websearch_web_search` (`query="site:justice.gov "D. JOHN SAUER" "BRIEF FOR THE FEDERAL RESPONDENTS IN SUPPORT OF PETITIONERS" "PETITION" "CERTIORARI""`, `max_results=8`)
   - Result: recent OSG cert-stage filings signed by Solicitor General D. John Sauer.
9. `web_fetch` (`url="https://www.justice.gov/sites/default/files/2026-10/kentucky_chamber_cert_response.pdf"`)
   - Result: summarized the full argument, vehicle analysis, and conclusion (`"The Court should grant review and correct the court of appeals' errors"` / `"The petitions for writs of certiorari should be granted"`) of the unstaged October 2, 2026 *Brief for the Federal Respondents in Support of Petitioners*.
10. `mcp_websearch_web_search` (`query=""Brief for the Federal Respondents in Support of Petitioners" OR "Brief for the Federal Respondent in Support of Petitioner" certiorari"`, `max_results=8`)
    - Result: general Supreme Court cert-stage practice commentary.
11. `mcp_websearch_web_search` (`query=""Brief of Federal Respondents in support filed" "certiorari" Supreme Court"`, `max_results=8`)
    - Result: empirical studies on Solicitor General cert-stage support in Supreme Court practice.
12. `mcp_websearch_web_search` (`query=""PM2.5" OR "particulate matter" NAAQS EPA Zeldin 2026 rulemaking OR rescind OR reconsider"`, `max_results=5`)
    - Result: Harvard EELP tracker entry reporting the July 17, 2026 district court order in *Alliance of Nurses for Healthy Environments et al. v. Zeldin*, No. 26-03118 (N.D. Cal.), ordering EPA to issue attainment designations under the 2024 PM2.5 NAAQS by February 6, 2027.
