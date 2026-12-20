# Retrieval Log

Mode: `forward` (`scotus/9526000841`, `evt-motion-disposition`, snapshot `2026-12-10.json`).

## 1. Corpus CLI (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9526000841" --event "evt-motion-disposition" --role predictor`
   - Returned `case_id: scotus/9526000841`, `corpus: corpus/corpus.db`, and `event: data/cases/scotus/9526000841/events/evt-motion-disposition/event.yaml`.
2. `uv run fedcourts query --help`
   - Returned CLI flag documentation for `fedcourts query`.
3. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer: `ranged corpus reads: 40 GET(s), 10485760 byte(s)`
   - Returned 10 recent OT2026/2020s SCOTUS granted dockets (including `25-1236`, *Abrams v. United States*, granted 2026-12-04).
4. `uv run fedcourts query --court scotus --docket-number 26-48`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned `scotus/9026000048`, *Markwayne Mullin, Secretary, Department of Homeland Security, et al. v. National TPS Alliance, et al.* (`26-48`), filed 2026-07-13, `disposition: "gvr"` on 2026-10-05 (with one amicus filer).
5. `uv run fedcourts query --court scotus --docket-number 24A1059`
   - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Returned `scotus/72415675`, *Kristi Noem, Secretary, Department of Homeland Security, et al. v. National TPS Alliance, et al.* (`24A1059`), filed 2025-05-01, decided 2025-05-19, `application_kind: "substantive"`, `disposition: "granted"`, `interim_reading: "granted"`, `response_requested: true` (`2025-05-01`), `referred_to_court: true`, `amicus_briefs: 4`.
6. `uv run fedcourts query --court scotus --docket-number 25A326`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached in local ranged page cache)
   - Returned `scotus/71543224`, *Kristi Noem, Secretary, Department of Homeland Security, et al. v. National TPS Alliance, et al.* (`25A326`), filed 2025-09-19, decided 2025-10-03, `application_kind: "substantive"`, `disposition: "granted"`, `interim_reading: "granted"`, `amicus_briefs: 4`.
7. `uv run fedcourts query --court scotus --docket-number 25-1083`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned `scotus/73265897`, *Markwayne Mullin, Secretary, Department of Homeland Security, et al. v. Dahlia Doe, et al.* (`25-1083`), argued and decided in OT2025.
8. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 15 recent December 2026 SCOTUS denied petitions and substantive capital/private stay applications.

## 2. CourtListener MCP (`courtlistener`)

1. `search(type="o", court="scotus", case_name="Mullin v. Doe", fields=["caseName", "citation", "cluster_id", "dateFiled", "docketNumber", "judge", "opinions"], num_results=10)`
   - Returned 1 result: *Mullin v. Doe*, `146 S. Ct. 2121`, `cluster_id: 10880242`, `dateFiled: "2026-06-25"`, `docketNumber: "25-1083"`, with opinion snippets showing Justice Alito delivering the opinion of the Court (6–3) for all but Part III-A (plurality of Alito, Roberts, Thomas, Kavanaugh), Justice Thomas concurring (`id: 11549206`), and a dissent (`id: 11549207`).
2. `search(type="o", court=["scotus", "ca9"], case_name="National TPS Alliance", order_by="dateFiled desc", fields=["caseName", "citation", "cluster_id", "court_id", "dateFiled", "docketNumber", "judge", "opinions"], num_results=20)`
   - Returned 8 results, led by *National TPS Alliance v. Mullin*, CA9 Nos. 25-5724 & 26-187 (`cluster_id: 11397682`, `opinion_id: 12075715`, `dateFiled: "2026-12-08"`), plus the November 3, 2026 CA9 order (`cluster_id: 11052694`) and earlier CA9/SCOTUS rulings.
3. `read_document(opinion_id=12075715, chunk_index=[0, 1, 2], chunk_size=8000)`
   - Returned chunks 0–2 (of 6, 43,546 chars total) of the Ninth Circuit's published December 8, 2026 remand opinion by Judge Wardlaw (joined by Judges Mendoza and Johnstone).
4. `search(type="o", court="scotus", q=""National TPS Alliance"", fields=["caseName", "citation", "cluster_id", "dateFiled", "docketNumber", "judge", "opinions"], num_results=10)`
   - Returned 2 results: *Kristi Noem v. National TPS Alliance*, `145 S. Ct. 2728` (`cluster_id: 11188447`, `opinion_id: 11753769`, `2025-05-19`, `24A1059`), and *Mullin v. Doe*, `146 S. Ct. 2121`.
5. `read_document(opinion_id=12075715, chunk_index=[3, 4, 5], chunk_size=8000)`
   - Returned chunks 3–5 (completing the full text) of the Ninth Circuit's December 8, 2026 opinion on remand, detailing footnote 6 and footnote 8's treatment of *Mullin v. Doe*, 609 U.S. at 344–345, the vacatur-authority holding, and the conclusion that invalidating the vacatur barred the termination from taking effect.
6. `read_document(opinion_id=11753769)`
   - Returned `"error": "No text is available for this document."` (text was already visible in the search snippet for `145 S. Ct. 2728`).
7. `get_endpoint_item(endpoint_id="clusters", item_id=10690430, fields=["case_name", "citations", "date_filed", "docket_id", "judges", "sub_opinions"])`
   - Returned *Noem v. National TPS Alliance*, `146 S. Ct. 23`, `date_filed: "2025-10-03"`, `docket_id: 71543224`, `judges: "Ketanji Brown Jackson"`, `sub_opinions: [11549239, 11549240, 11157017]`.
8. `read_document(opinion_id=11549205, chunk_index=[0, 1, 2], chunk_size=8000)`
   - Returned `"error": "No text is available for this document."`
9. `get_endpoint_item(endpoint_id="dockets", item_id=71543224, fields=["id", "case_name", "docket_number", "date_filed"])`
   - Returned `docket_number: "25A326"`, `date_filed: "2025-09-19"`, *Kristi Noem, Secretary, Department of Homeland Security, et al., Applicants v. National TPS Alliance, et al.*
10. `read_document(opinion_id=11157017)`
    - Returned `"error": "No text is available for this document."`
11. `search(type="o", court="scotus", docket_number="25-1083", fields=["caseName", "citation", "cluster_id", "dateFiled", "docketNumber", "opinions"], num_results=10)`
    - Confirmed `cluster_id: 10880242` is the sole cluster for `25-1083` (*Mullin v. Doe*).
12. `get_endpoint_item(endpoint_id="opinions", item_id=11549239, fields=["id", "author_str", "per_curiam", "type"])`
    - Returned `type: "020lead"`, `author_str: ""` for the October 3, 2025 stay grant order in `25A326`.
13. `get_endpoint_item(endpoint_id="opinions", item_id=11549240, fields=["id", "author_str", "per_curiam", "type"])`
    - Returned `type: "040dissent"`, `author_str: "Jackson, From, Grant, Application, Stay"` for Justice Jackson's written dissent in `25A326`.

## 3. Official Web Fetches (`web_fetch`)

1. `web_fetch` on `https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26a841.html`
   - Verified the live official Supreme Court docket for `26A841`: confirmed only the single December 10, 2026 entry (`Application (26A841) for a stay, submitted to Justice Kagan.`) was posted and the application remains undecided.
2. `web_fetch` on `https://www.supremecourt.gov/opinions/relatingtoorders/25` and `https://www.supremecourt.gov/opinions/relatingtoorders/26`
   - Retrieved the official Supreme Court *Opinions Relating to Orders* tables for OT2025 and OT2026 to check recent order-writing patterns on emergency applications (`25A...` and `26A...`).
3. `web_fetch` on `https://www.supremecourt.gov/opinions/relatingtoorders/24` and `https://www.supremecourt.gov/opinions/slipopinion/25`
   - Confirmed the official Supreme Court index entries for `25A326` (*Noem v. National TPS Alliance*, `10/03/25`, Justice code `KJ`, `606 U.S. 1163`) and `25-1083` (*Mullin v. Doe*, `6/25/26`, Justice code `A`, `609 U.S. 324`).
4. `web_fetch` on `https://www.supremecourt.gov/opinions/24pdf/25a326_kj.pdf` and `https://www.supremecourt.gov/opinions/25pdf/25-1083_a.pdf`
   - Failed with HTTP `404 Not Found` on both URLs (Supreme Court slip PDF URLs carry an opaque hash suffix rather than author initials). No further fetch was needed because `application.txt` and the Ninth Circuit's December 8, 2026 opinion (`opinion_id=12075715`) quote the operative holdings of both rulings extensively.
