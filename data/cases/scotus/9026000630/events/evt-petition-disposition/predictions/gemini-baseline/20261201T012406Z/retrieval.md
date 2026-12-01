# Retrieval Log

Cell mode: `forward` (`record/context.json` has `mode: "forward"`, `cutoff: null`, `decided_before: null`). All lookups beyond the provisioned inputs are listed chronologically below.

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000630" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Stderr / read stats: none (resolved local paths and printed CLI usage).
2. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 20`
   - Read stats: `ranged corpus reads: 44 GET(s), 11534336 byte(s)`
   - Returned: 20 recent granted SCOTUS cert rows from OT2025–OT2026, including *Rhoney v. Barbosa da Cunha*, No. 26-104 (`scotus/9026000104`, granted `2026-10-01`, originating from CA2 No. 25-3141, with D. John Sauer for petitioner and Michael King Thomas Tan for respondent).
3. `uv run fedcourts open-events --help`
   - Read stats: none (printed CLI usage).
4. `uv run fedcourts query --court scotus --docket-number 26-104 --full`
   - Read stats: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned: full stored corpus row for *Philip L. Rhoney, Acting Director of the Buffalo Field Office of U.S. Immigration and Customs Enforcement v. Ricardo Aparecido Barbosa da Cunha*, No. 26-104 (`date_filed: 2026-07-23`, `distributed_for_conference: 2026-09-28`, `distribution_count: 1`, `date_cert_granted: 2026-10-01`).
5. `uv run fedcourts query --court scotus "Buenrostro-Mendez Lopez-Campos Hernandez Alvarez Santillan Quiroz Avila" --era 2020s --limit 20`
   - Read stats: none — CLI rejected positional text argument (`Got unexpected extra argument(s)`) because `fedcourts query` accepts structured flags only.
6. `uv run fedcourts query --court scotus --docket-number 25-1415 --include-open`
   - Read stats: `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached range)
   - Returned: open SCOTUS row for *Matthew Putra ... v. Juan Manuel Lopez-Campos*, No. 25-1415 (CA6, filed `2026-06-24`, distributed for `2026-09-28` Conference, `distribution_count: 1`, `disposition: null` — held).
7. `uv run fedcourts query --court scotus --docket-number 26-43 --include-open`
   - Read stats: `ranged corpus reads: 19 GET(s), 4980736 byte(s)` (run in compound shell command with #6 and #8; combined output inspected)
   - Returned: open SCOTUS row for *Victor Buenrostro-Mendez, et al. v. Todd Blanche, Attorney General, et al.*, No. 26-43 (CA5, distributed for `2026-09-28` Conference, held).
8. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 25`
   - Read stats: `ranged corpus reads: 0 GET(s), 0 byte(s)` (in compound command; superseded by the 50-row check below).
9. `uv run fedcourts query --court scotus --docket-number 26-568 --include-open` and `uv run fedcourts query --court scotus --docket-number 26-572 --include-open`
   - Read stats: `ranged corpus reads: 20 GET(s), 5242880 byte(s)` and `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: open SCOTUS rows for *Quinones v. Rodriguez Vazquez*, No. 26-568 (CA9, distributed for `2026-12-11`, `distribution_count: 1`) and *Padula v. Cirrus Rojas*, No. 26-572 (CA7, distributed for `2026-12-04`, response requested).
10. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 50`
    - Read stats: `ranged corpus reads: 59 GET(s), 15466496 byte(s)`
    - Returned: 50 recent SCOTUS GVR rows; `distribution_count` distribution was `{2: 28, 1: 10, 3: 7, 4: 2, 5: 2, 6: 1}` (40/50 with `>=2` distributions).
11. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 50`
    - Read stats: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
    - Returned: 50 recent denied SCOTUS rows; all 7 rows pending `>=5` months from filing to denial had `distribution_count >= 2`.
12. `uv run fedcourts query --court scotus --disposition gvr --decided-before 2026-08-01 --era 2020s --limit 30`
    - Read stats: `ranged corpus reads: 26 GET(s), 6815744 byte(s)`
    - Returned: 30 pre-August 2026 clean-up Conference GVR rows (June 29–30, 2026 order lists); 29 of 30 (96.7%) had `distribution_count >= 2` (`{2: 20, 3: 5, 4: 2, 5: 1, 6: 1, 1: 1}`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2026-01-01", q=""Al Otro Lado" OR "Blanche v. Lau"", fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions", "judge", "syllabus"])`
   - Query ID: `4eaaa3ae`, `count: 2`.
   - Returned: syllabi and opinion lineups for *Mullin v. Al Otro Lado*, 146 S. Ct. 2079 (June 25, 2026) (6–3, Alito, J., reversing CA9 on "arrives in the United States" in 8 U.S.C. §§ 1158(a)(1), 1225(a)) and *Blanche v. Lau*, 146 S. Ct. 1981 (June 23, 2026) (6–3, Thomas, J., vacating CA2 on "seeking an admission" under 8 U.S.C. § 1101(a)(13)(C)).

## 3. Web Searches and Fetches

1. `google_web_search(query='site:justice.gov "Guerrero Orellana" OR "26-630"')`
   - Returned summary confirming DOJ Solicitor General cert petition in *Mullin v. Guerrero Orellana* (No. 26-630, docketed Nov 13, 2026) from First Circuit's August 13, 2026 ruling on 8 U.S.C. § 1225 vs. § 1226 detention. Note: grounding source links included `fedcourts.ai` alongside `.gov` sources, though no forecast, call, or probability appeared in the summary.
2. `google_web_search(query='site:supremecourt.gov "26-630" OR "Guerrero Orellana"')`
   - Returned summary of public docket facts for No. 26-630 (filed Nov 10, 2026; docketed Nov 13, 2026; waiver filed; § 1225(b)(2)(A) vs. § 1226(a) issue). Grounding source links again included two `fedcourts.ai` URLs despite the `site:supremecourt.gov` filter, with zero forecast or probability content in the returned text. Appended `-site:fedcourts.ai` to all subsequent web searches and disclosed in `flags.json` (`forecast-exposure`, `info`).
3. `google_web_search(query='site:supremecourt.gov "26-104" "Barbosa da Cunha" OR "Rhoney" -site:fedcourts.ai')`
   - Returned summary of *Rhoney v. Barbosa da Cunha*, No. 26-104, including Question Presented verbatim and October 1, 2026 cert grant date.
4. `google_web_search(query='site:supremecourt.gov/docket/docketfiles/html/public/ "Buenrostro" OR "Lopez-Campos" OR "Hernandez Alvarez" OR "Santillan Quiroz" -site:fedcourts.ai')`
   - Returned docket numbers and status for *Buenrostro-Mendez v. Blanche* (No. 26-43) and *Putra v. Lopez-Campos* (No. 25-1415), both distributed for the 9/28/2026 Conference and held.
5. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-104.html`, `26-630.html`, and `25-1415.html`
   - Returned full docket proceedings for No. 26-104 (granted Oct 1, 2026; merits briefing extended with Petitioner's brief due Nov 30, 2026 and Respondent's brief due Jan 13, 2027), No. 26-630 (matching provisioned `2026-12-01.json`), and No. 25-1415 (distributed Sep 9, 2026 for 9/28/2026 Conference, held).
6. `google_web_search(query='site:justice.gov/osg "Guerrero Orellana" OR "Barbosa da Cunha" OR "Santillan Quiroz" OR "Hernandez Alvarez" -site:fedcourts.ai')`
   - Returned OSG brief listings for *Rhoney v. Barbosa da Cunha* (No. 26-104), *Quinones v. Rodriguez Vazquez*, and *Padula v. Cirrus Rojas*, noting OSG is asking for trailing petitions on the § 1225(b)(2)(A) split to be held pending *Barbosa da Cunha*.
7. `web_fetch` on `https://www.justice.gov/osg/brief/quinones-v-rodriguez-vazquez-petition`, `https://www.justice.gov/osg/brief/dhs-v-dvd-petition`, and `https://www.justice.gov/osg/brief/mullin-v-guerrero-orellana-petition`
   - Failed/blocked (`web_fetch` reported technical restrictions accessing `justice.gov/osg` URLs; no content returned).
8. `google_web_search(query='site:justice.gov/osg "Quinones v. Rodriguez Vazquez" OR "Padula v. Cirrus Rojas" -site:fedcourts.ai')`
   - Returned filing date (Oct 28, 2026) and docket numbers (`26-568` and `26-572`) for both OSG cert petitions.
9. `google_web_search(query='site:supremecourt.gov/docket/docketfiles/html/public/ "Rodriguez Vazquez" OR "Cirrus Rojas" -site:fedcourts.ai')`
   - Returned docket status for No. 26-568 (distributed for 12/11/2026 Conference) and No. 26-572 (distributed for 12/4/2026 Conference; response requested due 12/24/2026).
10. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-568.html` and `26-572.html`
    - Returned full docket entries and counsel for Nos. 26-568 and 26-572.
11. `google_web_search(query='site:supremecourt.gov/docket/docketfiles/html/public/ "Hernandez Alvarez" OR "Santillan Quiroz" OR "Castañon-Nava" OR "Castanon-Nava" -site:fedcourts.ai')`
    - Confirmed *Rhoney v. Barbosa da Cunha* (No. 26-104), *Putra v. Lopez-Campos* (No. 25-1415), and *Buenrostro-Mendez v. Blanche* (No. 26-43) as the primary Supreme Court dockets on the split, with no separate granted vehicle from CA10 or CA11.
