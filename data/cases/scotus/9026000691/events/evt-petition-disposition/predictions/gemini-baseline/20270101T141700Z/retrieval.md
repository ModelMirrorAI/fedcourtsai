# Retrieval Log (`scotus/9026000691` / `evt-petition-disposition`)

Mode: `forward` (no replay cutoff; Conference of January 15, 2027 pending). No outcome or third-party forecast of this case exists or surfaced.

## 1. Corpus CLI (`uv run fedcourts`) Calls

1. `uv run fedcourts paths --court "scotus" --docket "9026000691" --event "evt-petition-disposition" --role predictor && uv run fedcourts query --help`
   - Result: Resolved predictor workspace paths and printed `fedcourts query` CLI documentation (no corpus reads).
2. `uv run fedcourts query --court scotus --merits-judgment any --limit 25`
   - Corpus stderr: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
   - Result: Returned 25 recent resolved SCOTUS merits rows to survey recent OT2025/OT2026 merits decisions.
3. `uv run fedcourts open-events --court scotus --stage merits`
   - Result: Failed/refused with CLI option error (`No such option: --stage`, exit code 2; no corpus reads).
4. `uv run fedcourts open-events --help && uv run fedcourts query --court scotus --disposition granted --limit 30`
   - Corpus stderr: `ranged corpus reads: 25 GET(s), 6553600 byte(s)`
   - Result: Printed `open-events` usage (confirming it takes a single `--docket` or `--docket-number`) and returned the 30 most recent granted SCOTUS petitions.
5. `uv run fedcourts query --court scotus --case-name "Gonzalez-Juarez" --limit 10` (chained with `&&` before three additional `--case-name` lookups for `"Baltazar"`, `"Martinez-Lara"`, and `"Santos Mendoza"`)
   - Result: Refused by CLI validation (`--case-name is served over the rows carrying a merits judgment only; add --merits-judgment any`, exit code 2; chained commands did not execute; no corpus reads).
6. `uv run fedcourts query --court scotus --attorney "Siovhan Sheridan Ayala" --limit 20` (chained with `&&` before `--originating-court ca9 --party "Blanche"`)
   - Result: Failed/refused with CLI option error (`No such option: --attorney`, exit code 2; chained command did not execute; no corpus reads).
7. `uv run fedcourts query --court scotus --disposition granted --limit 50 | jq -c '{docket_number, case_name, date_cert_granted, merits_decided}'`
   - Corpus stderr: `ranged corpus reads: 25 GET(s), 6553600 byte(s)`
   - Result: Returned the 50 most recent SCOTUS cert grants (June–December 2026), confirming no pending merits case involves 8 U.S.C. § 1229b(b)(1)(D) cancellation-of-removal hardship or its post-*Wilkinson* standard of review, and identifying the pending OT2026 immigration grants (*Wassily v. Blanche*, No. 25-842; *Blanche v. Ozurumba*, No. 25-1343) for subject-matter verification.
8. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 25 | jq -c 'select(.originating_court=="ca9") | {docket_number, case_name, disposition, distribution_count, salience_score}'`
   - Corpus stderr: `ranged corpus reads: 4 GET(s), 851968 byte(s)`
   - Result: Returned 3 Ninth Circuit denied applications (`26A886`, `26A891`, `26A458`) within the top 25 rows.
9. `uv run fedcourts query --court scotus --era 2020s --include-open --limit 80 | jq -c 'select(.application_kind == null and (.case_name | test("Blanche|Bondi|Garland"))) | {docket_number, case_name, disposition, distribution_count, distributed_for_conference, salience_score}'`
   - Corpus stderr: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: Returned 2 recent once-distributed December 2026 immigration cert petitions against `Todd Blanche, Attorney General` (`26-5971`, *Lopez-Cruz v. Blanche*; `26-6010`, *Lopez Jaime v. Blanche*), both denied.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Gonzalez-Juarez v. Bondi", num_results=10, fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions", "docketNumber"])`
   - Result: `count: 1` — *Gonzalez-Juarez v. Bondi*, 137 F.4th 996 (9th Cir. May 20, 2025) (`cluster_id: 10587359`, `opinion_id: 11853159`), the precedent cited in the Ninth Circuit's decision below.
2. `mcp_courtlistener_search(type="o", q=""Gonzalez-Juarez" OR ("exceptional and extremely unusual hardship" "substantial evidence" Wilkinson)", num_results=15, fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions", "docketNumber"])`
   - Result: `count: 71` — returned circuit opinions addressing post-*Wilkinson* cancellation-of-removal hardship review, including *Gonzalez-Juarez v. Bondi*, 137 F.4th 996 (9th Cir. 2025), *Fidel Santos Mendoza v. Pamela J. Bondi*, 151 F.4th 900 (7th Cir. 2025) (`opinion_id: 11589703`), and *Jose Baltazar Us v. Todd Blanche*, 174 F.4th 509 (6th Cir. Apr. 29, 2026) (`opinion_id: 11594649`).
3. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2024-03-20", q=""Wilkinson" OR "exceptional and extremely unusual hardship" OR "cancellation of removal" OR "substantial evidence" 1252", num_results=20, fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions", "docketNumber"])`
   - Result: `count: 33` — surfaced *Urias-Orellana v. Bondi*, 607 U.S. 537, 146 S. Ct. 845 (Mar. 4, 2026) (`cluster_id: 10803603`, `opinion_id: 11545394`), holding that 8 U.S.C. § 1252(b)(4)(B) requires substantial-evidence review of mixed INA persecution determinations, plus unrelated cert-denial orders matching docket number `1252`.
4. `mcp_courtlistener_read_document(opinion_id=11589703, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 of *Santos Mendoza v. Bondi*, 151 F.4th 900 (7th Cir. 2025) (noting the post-*Wilkinson* standard-of-review question).
5. `mcp_courtlistener_read_document(opinion_id=11594649, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 of *Baltazar Us v. Blanche*, 174 F.4th 509 (6th Cir. Apr. 29, 2026).
6. `mcp_courtlistener_read_document(opinion_id=11594649, chunk_index=1, chunk_size=8000)`
   - Result: Read chunk 1 of *Baltazar Us v. Blanche*, 174 F.4th at 512–13, explaining that *Urias-Orellana v. Bondi*, 146 S. Ct. at 851–54 (2026), extends substantial-evidence review across INA § 242 mixed determinations including § 1229b(b)(1)(D) hardship, and cataloging the 5–1 circuit split (3d, 6th, 8th, 9th, and 11th Circuits applying substantial evidence vs. 2d Circuit in *Toalombo Yanez v. Bondi*, 140 F.4th 35 (2025), applying clear error).
7. `mcp_courtlistener_read_document(opinion_id=11545394, chunk_index=0, chunk_size=8000)`
   - Result: Read chunk 0 of *Urias-Orellana v. Bondi*, 146 S. Ct. 845 (Mar. 4, 2026).
8. `mcp_courtlistener_read_document(opinion_id=11853159, chunk_index=1, chunk_size=8000)`
   - Result: Failed with HTTP 429 rate-limit error (`Request was throttled. Rate limit exceeded: 25/min`).
9. `mcp_courtlistener_read_document(opinion_id=11401406, chunk_index=0, chunk_size=8000)`
   - Result: Failed with HTTP 429 rate-limit error (`Request was throttled. Rate limit exceeded: 25/min`).
10. `mcp_courtlistener_read_document(opinion_id=11545394, chunk_index=[2, 3, 4, 5], chunk_size=8000)`
    - Result: Read chunks 2–5 of *Urias-Orellana v. Bondi*, 146 S. Ct. 845 (2026) (from cache), verifying the unanimous holding on 8 U.S.C. § 1252(b)(4)(B) and its explicit distinction of *Wilkinson v. Garland* and *Guerrero-Lasprilla* at 146 S. Ct. at 853–54.
11. `mcp_courtlistener_search(type="o", court="scotus", filed_after="2025-05-01", q=""Gonzalez-Juarez" OR "Toalombo" OR "Martinez-Lara" OR "Lopez-Martinez" OR "Baltazar Us" OR "Alonso-Juarez"", num_results=20, fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "docketNumber"])`
    - Result: `count: 4` — returned *Martinez-Lara v. United States* (No. 25-5178, cert denied Oct. 6, 2025) and *Riley v. Bondi*, 606 U.S. 259 (2025); confirmed no SCOTUS grant or opinion in any of the post-*Wilkinson* cancellation-of-removal standard-of-review cases.
12. `mcp_courtlistener_read_document(opinion_id=11853159, chunk_index=0, chunk_size=8000)`
    - Result: Read chunk 0 of *Gonzalez-Juarez v. Bondi*, 137 F.4th 996 (9th Cir. 2025), confirming its two-step framework for non-LPR cancellation of removal under 8 U.S.C. § 1229b(b)(1) and substantial-evidence review of hardship determinations.

## 3. Web Searches (`mcp_websearch_web_search`)

1. `mcp_websearch_web_search(query=""Martinez-Quihuis" OR ("Siovhan Sheridan Ayala" certiorari)", max_results=5)`
   - Result: Returned CourtListener's Ninth Circuit page for *Martinez-Quihuis v. Blanche* (No. 24-5510), another Ninth Circuit immigration docket listing counsel Siovhan Sheridan Ayala (*Cortez Santamaria v. Garland*, No. 24-7009), and an unrelated 2018 cert petition citing *United States v. Ayala*. Confirmed no press coverage, public commentary, or external forecast on No. 26-691.
2. `mcp_websearch_web_search(query=""Gonzalez-Juarez" "Toalombo Yanez" certiorari "Supreme Court"", max_results=5)`
   - Result: Returned the Second Circuit's opinion in *Toalombo Yanez v. Bondi*, 140 F.4th 35 (2d Cir. June 13, 2025), and older pre-*Wilkinson* certiorari PDFs; confirmed no Supreme Court grant on that split.
3. `mcp_websearch_web_search(query=""Wassily v. Blanche" OR "Wassily" "25-842" certiorari", max_results=5)`
   - Result: Returned merits briefing snippets in *Wassily v. Blanche*, No. 25-842, confirming it addresses asylum provisions (8 U.S.C. §§ 1101(a)(42)(A), 1157(c), 1158) rather than cancellation of removal.
4. `mcp_websearch_web_search(query=""Blanche v. Ozurumba" OR "Ozurumba" "25-1343" certiorari", max_results=5)`
   - Result: Returned the Supreme Court docket and a case overview for *Blanche v. Ozurumba*, No. 25-1343 (cert granted Oct. 13, 2026), confirming it concerns the INA terrorism bar rather than cancellation of removal.
5. `mcp_websearch_web_search(query=""Toalombo Yanez" "Urias-Orellana" OR ("137 F.4th 996" certiorari)", max_results=5)`
   - Result: Returned a late-2026 Second Circuit opinion (No. 25-2880) discussing whether *Urias-Orellana v. Bondi*, 607 U.S. 537 (2026), and *Al Saidi*, 185 F.4th at 297 & n.2, abrogated *Toalombo Yanez*'s clear-error rule for § 1229b(b)(1)(D) hardship determinations.
