# Retrieval Log — `scotus/9026000700` (`evt-petition-arrival-disposition`)

Mode: `forward` (`record/context.json` snapshot `2026-12-03`).

## 1. Local CLI & Corpus Queries (`fedcourts`)

1. Path resolution and CLI help check:
   - `uv run fedcourts paths --court "scotus" --docket "9026000700" --event "evt-petition-arrival-disposition" --role predictor && uv run fedcourts query --help`
   - Output: resolved `case_id scotus/9026000700`, `corpus corpus/corpus.db`, `event .../event.yaml`, and printed `fedcourts query` options. (No ranged corpus reads.)

2. Companion § 1225(b)(2)(A) cert petitions cited in the Third Circuit opinion below:
   - `uv run fedcourts query --court scotus --docket-number 25-1415`
     - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
     - Returned `scotus/73529868` (*Putra v. Lopez-Campos*, No. 25-1415, CA6): distributed once for `2026-09-28`, `disposition: null` (held).
   - `uv run fedcourts query --court scotus --docket-number 26-43`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached in local corpus blocks)
     - Returned `scotus/9026000043` (*Buenrostro-Mendez v. Blanche*, No. 26-43, CA5): distributed once for `2026-09-28`, `disposition: null` (held).
   - `uv run fedcourts query --court scotus --docket-number 26-104`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned `scotus/9026000104` (*Rhoney v. Barbosa da Cunha*, No. 26-104, CA2): distributed for `2026-09-28`, **`date_cert_granted: "2026-10-01"`, `disposition: "granted"`**.

3. Citation lookup attempt in corpus:
   - `uv run fedcourts query --court scotus --citation "583 U.S. 281" --citation "591 U.S. 103" --citation "594 U.S. 523" --limit 10`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows (CLI noted `citations` holds own parallel cites on 195 SCOTUS rows rather than a citation graph).

4. 2020s SCOTUS GVR and plenary grant priors:
   - `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10`
     - `ranged corpus reads: 34 GET(s), 8912896 byte(s)`
     - Returned 10 recent OT2026 GVR rows (`25-1421`, `26-5528`, `25-442`, `25-1348`, `26-5123`, `25-1269`, `25-1367`, `25-7569`, `26-139`, `26-5216`).
   - `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned 10 recent OT2026 plenary grant rows (including `26-104` *Rhoney v. Barbosa da Cunha*).

5. Recent open/resolved 2020s SCOTUS rows scan:
   - `uv run fedcourts query --court scotus --era 2020s --include-open --limit 40`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 40 most recently filed OT2026 petitions/applications.

6. Additional § 1225(b)(2)(A) companion cert petitions:
   - `uv run fedcourts query --court scotus --docket-number 26-568`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned `scotus/9026000568` (*Quinones v. Rodriguez Vazquez*, No. 26-568, CA9): distributed for `2026-12-11`, `distribution_count: 1`, `disposition: null`.
   - `uv run fedcourts query --court scotus --docket-number 26-634`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned unrelated docket (`26-634` *In Re Grand Jury Subpoena*).
   - `uv run fedcourts query --court scotus --docket-number 26-572`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned `scotus/9026000572` (*Padula v. Cirrus Rojas*, No. 26-572, CA7): distributed for `2026-12-04`, `distribution_count: 1`, `disposition: null`.
   - `uv run fedcourts query --court scotus --docket-number 26-630`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned `scotus/9026000630` (*Mullin v. Guerrero Orellana*, No. 26-630, CA1): distributed for `2026-12-11`, `distribution_count: 1`, `disposition: null`.
   - `uv run fedcourts query --court scotus --docket-number 26-6019`
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned unrelated IFP criminal docket (`Leonard Earl Brown v. United States`).

7. Mop-up `distribution_count` verification on 2020s GVR and denied priors:
   - `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 30 | python3 -c ...` (first attempt failed with Python f-string backslash `SyntaxError` after corpus query completed):
     - `ranged corpus reads: 23 GET(s), 6029312 byte(s)`
   - Re-ran with clean Python formatting (`uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 30 | python3 -c ...`):
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned 30 GVR priors, confirming all 13 June 2026 mop-up GVRs (`2026-06-29` / `2026-06-30`) had `distribution_count >= 2` (`2` to `5`).
   - `uv run fedcourts query --court scotus --disposition denied --era 2020s --decided-before 2026-07-02 --limit 25 | python3 -c ...`:
     - `ranged corpus reads: 0 GET(s), 0 byte(s)`
     - Returned 25 June 29–July 1, 2026 denials, confirming all 17 cert petitions resolved at the June 29–30, 2026 mop-up conferences also had `distribution_count >= 2`.

---

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_read_document(opinion_id=11429049, chunk_index=[19, 20, 21, 22], chunk_size=8000)`
   - Attempted to read the truncated final pages of Judge Mascott's dissent in *Buele Morocho*; returned `{"error": "No text is available for this document."}`.
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Al Otro Lado", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", "judge"])`
   - Returned *Mullin v. Al Otro Lado*, 146 S. Ct. 2079 (decided June 25, 2026; opinion by Alito, J.; concurrences/dissents by Thomas, Sotomayor, Jackson) on 8 U.S.C. § 1225(a)(1).
3. `mcp_courtlistener_search(type="o", case_name="Barbosa da Cunha", fields=["caseName", "dateFiled", "citation", "cluster_id", "opinions", "court_id"])`
   - Returned CA2 panel opinion (175 F.4th 61, Apr. 28, 2026) and CA2 order denying rehearing en banc (Sept. 25, 2026).

---

## 3. Official Government Web Fetches & Searches (`supremecourt.gov` / `justice.gov`)

1. `web_fetch` on `https://www.supremecourt.gov/qp/26-00104qp.pdf`, `https://www.supremecourt.gov/docket/docketfiles/html/public/26-104.html`, and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-700.html`:
   - Extracted exact Question Presented, October 1, 2026 grant date, and January 13, 2027 respondent merits brief extension in *Rhoney v. Barbosa da Cunha* (No. 26-104), and confirmed paper-only status and January 4, 2027 response due date in *Mullin v. Buele Morocho* (No. 26-700).
2. `web_fetch` on `https://www.justice.gov/osg/supreme-court-briefs?type=30`:
   - Returned empty body.
3. `google_web_search` with `site:justice.gov "Buele Morocho" OR "Barbosa da Cunha" OR "Santillan Quiroz" OR "Hernandez Alvarez" OR "Guerrero Orellana"`:
   - Confirmed OSG companion petitions being held pending *Rhoney v. Barbosa da Cunha* (No. 26-104).
4. `google_web_search` with `site:supremecourt.gov "Santillan Quiroz" OR "Hernandez Alvarez" OR "Guerrero Orellana" OR "Cirrus Rojas" OR "Rodriguez Vazquez"`:
   - Identified companion Supreme Court dockets including *Quinones v. Rodriguez Vazquez* (No. 26-568).
5. `web_fetch` on guessed OSG brief slugs (`https://www.justice.gov/osg/brief/mullin-v-buele-morocho-petition`, `padula-v-cirrus-rojas-petition`, `quinones-v-rodriguez-vazquez-petition`, `rhoney-v-barbosa-da-cunha-petition`):
   - Failed with HTTP 404 Not Found on all four guessed slugs.
6. `google_web_search` with `site:justice.gov/osg "26-104" OR "Barbosa da Cunha" OR "Santillan Quiroz" OR "Cirrus Rojas" OR "Buele Morocho"`:
   - Identified *Padula v. Cirrus Rojas* (No. 26-572) and *Quinones v. Rodriguez Vazquez* (No. 26-568) as OSG petitions explicitly requesting holds pending *Rhoney v. Barbosa da Cunha* (No. 26-104).
7. `google_web_search` with `site:justice.gov "26-572" OR "Cirrus Rojas" "due process" OR "hold" "Barbosa da Cunha"`:
   - Confirmed OSG's explicit hold request in *Padula v. Cirrus Rojas* (No. 26-572) alongside *Buenrostro-Mendez* (No. 26-43) and *Putra v. Lopez-Campos* (No. 25-1415).
8. `google_web_search` with `site:justice.gov "Buele Morocho"`:
   - Confirmed no OSG brief page had yet been posted on `justice.gov` for *Buele Morocho* as of December 3, 2026, and summarized the Third Circuit's August 28, 2026 statutory and Fifth Amendment due process holdings.
9. `google_web_search` with `site:supremecourt.gov "Markwayne Mullin" "Santillan Quiroz" OR "Lopez Garcia" OR "Hernandez Alvarez"`:
   - Confirmed circuit split posture across CA4 (*Lopez Garcia*), CA10 (*Santillan Quiroz*), and CA11 (*Hernandez Alvarez*).
10. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/25-1415.html`, `https://www.supremecourt.gov/docket/docketfiles/html/public/26-572.html`, and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-630.html`:
    - Confirmed all three immigration habeas dockets carry Rule 34.6 paper-only notices; extracted docket entries showing `25-1415` distributed for `9/28/2026` and held, and `26-572` / `26-630` having responses requested after initial waivers.
