# Retrieval Log — `scotus/9026000568` (`evt-petition-disposition`)

Mode in `record/context.json`: `forward` (`decided_before: null`, `cutoff: null`, `snapshot_date: 2026-12-01`). No outcome or third-party forecast for this case was sought or encountered.

## 1. `fedcourts` CLI Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000568" --event "evt-petition-disposition" --role predictor`
   - Returned case/corpus/event paths (`case_id: scotus/9026000568`).
2. `uv run fedcourts query --help` (read in full across three invocations)
   - Inspected supported query filters and flags.
3. `uv run fedcourts query --court scotus --docket-number 26-104`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned 1 row: *Philip L. Rhoney, Acting Director of the Buffalo Field Office of U.S. Immigration and Customs Enforcement v. Ricardo Aparecido Barbosa da Cunha*, `scotus/9026000104`, filed `2026-07-23`, distributed `2026-09-28` (`distribution_count: 1`), `disposition: granted` (`date_cert_granted: 2026-10-01`), originating from `ca2` (`25-3141`).
4. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 15`
   - `ranged corpus reads: 40 GET(s), 10485760 byte(s)`
   - Returned 15 recent SCOTUS GVR rows to inspect `distribution_count` and procedural structure on held/GVR petitions.
5. `uv run fedcourts query --court scotus --judge "Bress" --era 2020s --limit 10`
   - `ranged corpus reads: 746 GET(s), 195559424 byte(s)`
   - Returned 0 matching SCOTUS rows with `Bress` in the panel index.
6. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 10`
   - `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Returned 10 recent SCOTUS denial rows.
7. `uv run fedcourts query --court scotus --docket-number 25-1415`
   - `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Returned 1 open companion row: *Matthew Putra, Director of the Detroit Field Office of U.S. Immigration and Customs Enforcement v. Juan Manuel Lopez-Campos*, `scotus/73529868`, filed `2026-06-24`, `distributed_for_conference: 2026-09-28`, `distribution_count: 1`, `disposition: null` (held since the September 28, 2026 Long Conference).
8. `uv run fedcourts query --court scotus --docket-number 26-43`
   - Returned 1 open companion row: *Buenrostro-Mendez v. Blanche*, `distributed_for_conference: 2026-09-28`, `distribution_count: 1`, `disposition: null` (held since the September 28, 2026 Long Conference).
9. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 25`
   - `ranged corpus reads: 25 GET(s), 6553600 byte(s)`
   - Summarized `docket_number`, `date_filed`, `date_cert_granted`, `distribution_count`, and `response_requested` across 25 recent GVRs (including June 30, 2026 cleanup-conference GVRs `25-1042` and `25-484`).
10. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 40`
    - `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from local cache)
    - Filtered recent denied SCOTUS petitions with `distribution_count >= 2`.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Barbosa da Cunha", num_results=10)`
   - Returned 2 CA2 cluster results for No. `25-3141`: *Ricardo Aparecido Barbosa Da Cunha v. Joseph E. Freden*, `175 F.4th 61` (filed `2026-04-28`, cluster `11075723`, opinion `11551050`) and en banc order *Barbosa Da Cunha v. Freden* (filed `2026-09-25`, cluster `10983473`, opinion `11451136`).
2. `mcp_courtlistener_read_document(opinion_id=11451136, chunk_index=0)`
   - Returned error: `"No text is available for this document."`
3. `mcp_courtlistener_read_document(opinion_id=11551050, chunk_index=0)`
   - Returned error: `"No text is available for this document."`
4. `mcp_courtlistener_search(type="d", case_name="Buenrostro-Mendez", num_results=5)`
   - Returned 4 dockets including `ca5` No. `25-20496` (*Buenrostro-Mendez v. Blanche*, filed `2025-11-03`).
5. `mcp_courtlistener_search(type="o", court="scotus", case_name="Al Otro Lado", num_results=5)`
   - Returned 2 results including *Mullin v. Al Otro Lado*, `146 S. Ct. 2079`, No. `25-5` (decided `2026-06-25`, cluster `10880243`, majority by Justice Alito, concurrences/dissents including `11547575` [Thomas, J.] and `11547577` [Jackson, J.]).
6. `mcp_courtlistener_read_document(opinion_id=11547574, chunk_index=[0, 1, 2])`
   - Returned error: `"No text is available for this document."`
7. `mcp_courtlistener_read_document(opinion_id=11547575, chunk_index=0)`
   - Returned error: `"No text is available for this document."`

## 3. Web Search and `supremecourt.gov` Fetches

1. `web_fetch` — `https://www.supremecourt.gov/docket/docketfiles/html/public/26-104.html`
   - Retrieved official Supreme Court docket for lead case *Rhoney v. Barbosa da Cunha*, No. 26-104: cert granted Oct. 1, 2026; petitioner's merits brief due Nov. 30, 2026; respondent's merits brief due Jan. 13, 2027; oral argument not yet scheduled.
2. `google_web_search` — `site:supremecourt.gov "Barbosa da Cunha" OR "Buenrostro-Mendez" OR "Lopez-Campos" OR "Hernandez Alvarez"`
   - Identified companion Supreme Court docket numbers `25-1415` (*Putra v. Lopez-Campos*) and `26-43` (*Buenrostro-Mendez v. Blanche*) in the § 1225(b)(2)(A) split.
3. `web_fetch` — `https://www.supremecourt.gov/docket/docketfiles/html/public/25-1042.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/25-484.html`
   - Verified exact `DISTRIBUTED for Conference` entry sequences on held petitions resolved by GVR on June 30, 2026, including `25-484` (*Wells v. Texas*), which followed `DISTRIBUTED` -> `Response Requested` -> `DISTRIBUTED` (held) -> `DISTRIBUTED` (cleanup conference) -> `GVR` (`distribution_count = 3`).
4. `web_fetch` — `https://www.supremecourt.gov/about/biographies.aspx`
   - Verified the nine sitting Justices as of December 1, 2026 (`Roberts`, `Thomas`, `Alito`, `Sotomayor`, `Kagan`, `Gorsuch`, `Kavanaugh`, `Barrett`, `Jackson`).
