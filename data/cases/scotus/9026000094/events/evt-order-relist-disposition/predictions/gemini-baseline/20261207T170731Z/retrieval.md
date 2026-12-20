# Retrieval Log (`scotus/9026000094`, `evt-order-relist-disposition`)

All lookups conducted beyond the provisioned files in `data/cases/scotus/9026000094/record/` and `metrics/` are listed below. No search was run for this case's own outcome, post-snapshot docket state, or any external forecast.

## 1. Corpus Lookups (`fedcourts query`)

1. **`uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10`**
   - Stderr: `ranged corpus reads: 44 GET(s), 11468800 byte(s)`
   - Returned: 10 recent 2020s SCOTUS GVR priors (including `25-1421` *Casarez v. Irigoyen Farms*, `25-442` *Roybal v. Griffith*, `25-1348` *Harrington v. Martin*, `25-1269` *Burford German Funding v. financialright claims GmbH*, `25-1367` *Roofing Designs v. Royal American Construction*, and five criminal GVRs) showing typical `distribution_count` values (`1`–`3`) on OT2026 GVRs.
2. **`uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`**
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from cached ranged blocks in the same shell invocation)
   - Returned: 10 recent 2020s SCOTUS granted cert petitions and applications (including `25-1236` *Abrams v. United States*, `25-944` *Robinhood Markets v. Sodha*, `26-239` *Mullin v. RAICES*, `25-1408` *Goldman Sachs Bank USA v. Brown*, `26-12` *Association for Education Fairness v. Montgomery County Board of Education*, `26-204` *DOJ v. McNutt*, `25-1103` *U.S. DOGE Service v. U.S. District Court*).
3. **`uv run fedcourts query --court scotus --citation "607 U.S. 7" --citation "608 U.S. 339" --citation "607 U.S. 552" --limit 10`**
   - Stderr: `ranged corpus reads: 7 GET(s), 1835008 byte(s)` (plus CLI note explaining that only 195 `scotus` rows carry parallel reporter cites in the `citations` column and recommending CourtListener MCP for known case lookup by citation)
   - Returned: 0 rows.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search`** (`type="o"`, `court="ca9"`, `case_name="King v. Villegas"`, `num_results=5`, `fields=["caseName","dateFiled","docketNumber","citation","cluster_id","opinions","judge","status"]`)
   - Returned: 3 Ninth Circuit clusters in *King v. Villegas*, No. 23-1713:
     - `cluster_id: 11070898` (`opinion_id: 11538855`, filed `2026-11-24`, published en banc opinion);
     - `cluster_id: 10833774` (`171 F.4th 1163`, filed `2026-04-03`, order granting rehearing en banc and vacating panel opinion);
     - `cluster_id: 10707284` (`156 F.4th 979`, filed `2025-10-20`, vacated panel opinion by Judge W. Fletcher with dissent by Judge Callahan).
2. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `case_name="Margolin v. National Association of Immigration Judges"`, `num_results=5`, `fields=["caseName","dateFiled","docketNumber","citation","cluster_id","opinions"]`)
   - Returned: 2 SCOTUS clusters, including `cluster_id: 11074624` (`opinion_id: 11547571`, `146 S. Ct. 1285`, No. `25-767`, filed `2026-05-26`, per curiam summary vacatur/reversal of the Fourth Circuit).
3. **`mcp_courtlistener_read_document`** (`opinion_id=11547571`, *Margolin v. National Association of Immigration Judges*)
   - Returned: `{"doc_type": "opinion", "doc_id": 11547571, "error": "No text is available for this document."}`
4. **`mcp_courtlistener_read_document`** (`opinion_id=11538855`, `chunk_index=[0,1,2,3]`, `chunk_size=8000`, *King v. Villegas* en banc)
   - Returned: `{"doc_type": "opinion", "doc_id": 11538855, "error": "No text is available for this document."}`
5. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `case_name="Clark v. Sweeney"`, `num_results=5`, `fields=["caseName","dateFiled","docketNumber","citation","cluster_id","opinions"]`)
   - Returned: 1 SCOTUS cluster (`cluster_id: 10741339`, `opinion_id: 11549235`, `146 S. Ct. 410`, No. `25-52`, filed `2025-11-24`, per curiam reversal of the Fourth Circuit on party-presentation grounds, with opening snippet).
6. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `case_name="Olivier v. City of Brandon"`, `num_results=5`, `fields=["caseName","dateFiled","docketNumber","citation","cluster_id","opinions"]`)
   - Returned: 1 SCOTUS cluster (`cluster_id: 10811625`, `opinion_id: 11545405`, `146 S. Ct. 916`, No. `24-993`, filed `2026-03-20`, opinion by Justice Kagan on *Heck v. Humphrey* and prospective relief, with opening snippet).

## 3. Web Searches (`websearch` MCP server)

1. **`mcp_websearch_web_search`** (`query=""King v. Villegas" "en banc" "410" "Heck""`, `max_results=5`)
   - Returned 5 results (`searches_remaining: 19`):
     1. `https://www.supremecourt.gov/DocketPDF/26/26-94/407761/20260501125940307_2026-05-01%20City%20of%20Santa%20Maria%20v%20Cardenas%20SCT%20Application%20for%20EOT%20for%20Cert%20Pet.pdf` — snippet from petitioners' May 1, 2026 extension application (the first entry on the provisioned `2026-12-07.json` docket) summarizing the *King* panel decision (`156 F.4th 979`).
     2. `https://law.justia.com/cases/federal/appellate-courts/ca9/23-1713/23-1713-2026-11-24.html` (`published_date: 2026-11-25`) — Justia summary of *King v. Villegas*, No. 23-1713 (9th Cir. Nov. 24, 2026) (en banc), confirming that the en banc Ninth Circuit reversed the district court's *Heck* dismissal and held that a plaintiff who pleads *nolo contendere* is not bound to an unproven factual narrative whose truth was never admitted.
     3. `https://cdn.ca9.uscourts.gov/datastore/opinions/2025/10/20/23-1713.pdf` (`published_date: 2025-10-20`) — snippet of the vacated October 20, 2025 Ninth Circuit panel opinion in *King v. Villegas*.
     4. `https://linkedin.com/in/cj-heck-b7631217` — unrelated LinkedIn profile.
     5. `https://linkedin.com/in/rg-heck-11063612b` — unrelated LinkedIn profile.
