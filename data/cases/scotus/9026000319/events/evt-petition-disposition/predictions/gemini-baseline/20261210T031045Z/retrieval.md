# Retrieval Log — `scotus/9026000319` (`evt-petition-disposition`, run `20261210T031045Z`)

Cell ran in `forward` mode (`snapshot_date: 2026-12-10`). Every command and external lookup attempted beyond the provisioned inputs is listed below, including failed or throttled calls.

## 1. Corpus CLI (`fedcourts`)

1. **Path & CLI inspection**
   - Commands:
     - `uv run fedcourts paths --court "scotus" --docket "9026000319" --event "evt-petition-disposition" --role predictor`
     - `uv run fedcourts query --help`
   - Stderr / transfer: none (`0` corpus reads; CLI help and path resolution).

2. **Initial query attempt (invalid `--era` token — failed before corpus read)**
   - Command: `uv run fedcourts query --court scotus --era roberts --disposition gvr --limit 10` (chained with `uv run fedcourts query --court scotus --era roberts --disposition granted --limit 10`)
   - Outcome: Exit code 2 (`Unknown era 'roberts'; an era is one decade token...`). No corpus reads executed.

3. **2020s SCOTUS granted & GVR priors and companion/related docket lookups**
   - Command batch:
     - `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 8`
       - Transfer line: `ranged corpus reads: 41 GET(s), 10747904 byte(s)`
       - Returned: 8 recent 2020s SCOTUS granted cert petitions (e.g., No. `25-1236`, *Abrams v. United States*, granted 2026-12-04).
     - `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 8`
       - Returned: 8 recent 2020s SCOTUS GVR dispositions from cached pages.
     - `uv run fedcourts query --court scotus --docket-number 26-438 --include-open`
       - Returned: open corpus row for companion Second Circuit school-vaccination petition *Miller v. McDonald*, No. 26-438.
     - `uv run fedcourts query --court scotus --docket-number 25-581 --include-open`
       - Returned: open merits row for *St. Mary Catholic Parish in Littleton v. Roy*, No. 25-581.
     - `uv run fedcourts query --court scotus --docket-number 25A1342 --include-applications --include-open`
       - Returned: resolved extension-application row for *Perry v. Marteney*, No. 25A1342 (`application_kind: "extension"`, granted 2026-06-05).

4. **Attempted counsel query (invalid `--attorney` flag — failed before corpus read)**
   - Command: `uv run fedcourts query --court scotus --attorney "John J. Bursch" --limit 25`
   - Outcome: Exit code 2 (`No such option: --attorney`). No corpus reads executed.

5. **Prior vaccine/mandate cert petitions and recent 2020s denials**
   - Command batch:
     - `uv run fedcourts query --court scotus --docket-number 23-642`
       - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
       - Returned: *Karsjens v. Harpstead*, No. 23-642 (denied 2024-02-20, `distribution_count: 1`).
     - `uv run fedcourts query --court scotus --docket-number 21-1143`
       - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
       - Returned: *Dr. A. v. Hochul*, No. 21-1143 (denied 2022-06-30, `distribution_count: 10`, healthcare vaccine-mandate Free Exercise petition).
     - `uv run fedcourts query --court scotus --docket-number 24-1169`
       - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
       - Returned: *Jackson v. Methodist Health Service Corp.*, No. 24-1169 (denied 2025-10-06, `distribution_count: 1`).
     - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
       - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
       - Returned: 5 recent December 2026 denials (including No. `25-828`, *The GEO Group, Inc. v. Nwauzor*, denied 2026-12-07 post-CVSG).

6. ***Miller v. McDonald I* GVR prior**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-133`
   - Transfer line: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned: *Joseph Miller, et al. v. James V. McDonald*, No. 25-133 (`disposition: "gvr"`, `date_cert_granted: "2025-12-08"`, `distribution_count: 1`, showing 22 States filing amicus briefs in support of petitioners).

## 2. CourtListener MCP (`courtlistener`)

1. `search(type="o", case_name="Miller v. McDonald", fields=["caseName","court","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=10)`
   - Returned 50 matches (10 shown), including 2d Cir. *Miller I* (`130 F.4th 258`, opinion `11578131`), 2d Cir. *Miller II* (`180 F.4th 420`, June 30, 2026, opinion `11560797`), and 2d Cir. Nov. 17, 2026 order denying rehearing en banc (opinion `11530980`).
2. `search(type="o", case_name="St. Mary Catholic Parish v. Roy", fields=["caseName","court","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=10)`
   - Returned 2 matches: 10th Cir. (`154 F.4th 752`, Sept. 30, 2025, opinion `11963302`) and D. Colo. (`736 F. Supp. 3d 956`, opinion `12076425`).
3. `read_document(opinion_id=11530980, chunk_index=0, chunk_size=12000)`
   - Returned chunk 0 of 5 (`56,039` chars total) of the Second Circuit's Nov. 17, 2026 rehearing en banc denial order in *Miller v. McDonald*.
4. `read_document(opinion_id=11560797, chunk_index=0, chunk_size=12000)`
   - Returned error: `"No text is available for this document."`
5. `read_document(opinion_id=11530980, chunk_index=[1, 2, 3, 4], chunk_size=12000)`
   - Returned chunks 1–4 of 5 of opinion `11530980` (full text of Judges Park's and Menashi's dissents from denial of rehearing en banc in *Miller v. McDonald*).
6. `search(type="o", court="scotus", case_name="Mirabelli v. Bonta", fields=["caseName","court","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=5)`
   - Returned 1 match: *Mirabelli v. Bonta*, `146 S. Ct. 797` (decided March 2, 2026, No. `25A810`), with snippets of the per curiam opinion (`11554598`) and Justice Barrett's concurrence (`11554599`).
7. `read_document(opinion_id=11554598, chunk_index=0, chunk_size=14000)`
   - Returned error: `"No text is available for this document."`
8. `read_document(opinion_id=11554599, chunk_index=0, chunk_size=14000)`
   - Returned error: `"No text is available for this document."`
9. `search(type="o", court="scotus", q=""religious exemption" vaccine OR vaccination "strict scrutiny"", fields=["caseName","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=10)`
   - Failed with HTTP 429 throttle (`Rate limit exceeded: 25/min. Expected available in 4 seconds.`).
10. `search(type="o", court="scotus", case_name="We The Patriots", fields=["caseName","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=10)`
    - Failed with HTTP 429 throttle (`Rate limit exceeded: 25/min. Expected available in 4 seconds.`).
11. `search(type="o", court="scotus", q=""Dr. A." OR "We The Patriots" OR "Does 1-3 v. Mills"", fields=["caseName","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=10)`
    - Returned 25 matches (10 shown), including *We the Patriots USA Inc. v. Hochul*, `142 S. Ct. 734` (`21A125`, Dec. 13, 2021, Thomas, Alito, and Gorsuch would grant), *We the Patriots USA, Inc. v. Connecticut Office of Early Childhood Development*, `144 S. Ct. 2682` (`23-643`, June 24, 2024, cert denied with no noted dissents), and *We the Patriots USA, Inc. v. Ventura Unified School District*, `146 S. Ct. 323` (`25A322`, Oct. 17, 2025, application denied by full Court with no noted dissents).
12. `search(type="o", court="scotus", citation="142 S. Ct. 2569", fields=["caseName","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=5)`
    - Returned 1 unrelated match (*New Orleans v. New Orleans Water Works Co.*, `1891 U.S. LEXIS 2569`).
13. `search(type="o", court="scotus", citation="146 S. Ct. 879", fields=["caseName","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=5)`
    - Returned 8 matches (5 shown) from the Dec. 8, 2025 order list, confirming *Joseph Miller v. James [McDonald]*, No. `25-133`, `146 S. Ct. 879`.
14. `search(type="o", court="scotus", case_name="Dr. A. v. Kathy Hochul", fields=["caseName","dateFiled","citation","docketNumber","cluster_id","opinions"], num_results=5)`
    - Returned 0 matches.

## 3. Web Search MCP (`websearch`)

1. `web_search(query=""26-438" "Miller v. McDonald" supremecourt.gov docket", max_results=5)`
   - Returned supremecourt.gov docket for No. 26-438 (*Miller v. McDonald*): petition filed Sept. 28, 2026 (docketed Oct. 2, 2026), multi-state and organizational amicus briefs filed Oct. 30–Nov. 2, 2026, and respondents' brief in opposition filed Dec. 2, 2026.
2. `web_search(query=""25-581" "St. Mary Catholic Parish" supremecourt.gov", max_results=5)`
   - Returned supremecourt.gov merits filings for No. 25-581 (*St. Mary Catholic Parish in Littleton v. Roy*).
3. `web_search(query=""25-836" "Board of Education" "Equal Protection Moral Restoration" West Virginia Supreme Court 2026", max_results=5)`
   - Returned amicus filings and the Oct. 5, 2026 order of the Supreme Court of Appeals of West Virginia consolidating Nos. 25-740 and 25-836 and setting them for Rule 20 oral argument with no argument date yet set.
4. `web_search(query=""25A1342" supremecourt.gov", max_results=5)`
   - Returned general supremecourt.gov index pages (no specific 25A1342 order page).
5. `web_search(query=""26-319" supremecourt.gov docket", max_results=5)`
   - Returned the Oct. 13, 2026 Claremont Institute amicus brief PDF in No. 26-319 (already reflected on the provisioned Dec. 10, 2026 snapshot) and general supremecourt.gov docket search pages; no external forecasts surfaced.
6. `web_search(query=""St. Mary Catholic Parish" "25-581" questions presented "general applicability"", max_results=5)`
   - Returned case summary confirming oral argument on Nov. 3, 2026 and the United States Solicitor General's July 2026 merits amicus brief (`25-581tsacunitedstates.pdf`) setting out both questions presented in No. 25-581.
7. `web_search(query=""Miranda G." "25-836" "West Virginia" Supreme Court November OR December 2026 OR 2027", max_results=5)`
   - Returned *WV News* reporting that the Supreme Court of Appeals of West Virginia had not scheduled Rule 20 oral arguments in the consolidated school-vaccine exemption appeals (Nos. 25-740 & 25-836) before concluding its 2026 argument calendar in mid-November, pushing oral argument and a state-law decision into 2027.
