# Retrieval Log (`scotus/9026000589`, `evt-petition-disposition`)

Mode from `record/context.json`: `forward` (`cutoff: null`, `decided_before: null`). No search was conducted for this case's disposition or for any third-party or project forecast of this case.

## 1. Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000589" --event "evt-petition-disposition" --role predictor`
   - Transfer line: none (local path resolution).
   - Returned: `case_id scotus/9026000589`, `corpus corpus/corpus.db`, `event data/cases/scotus/9026000589/events/evt-petition-disposition/event.yaml`, `outcome (evaluator-only — never a predictor input)`.
2. `uv run fedcourts query --help && uv run fedcourts open-events --help`
   - Transfer line: none (CLI help output).
   - Returned: flag definitions for `fedcourts query` and `fedcourts open-events`.
3. `uv run fedcourts open-events --court scotus --docket 9026000589`
   - Transfer line: none printed (`0` remote reads or served alongside subsequent calls).
   - Returned: `evt-petition-arrival-disposition` and `evt-petition-disposition`.
4. `uv run fedcourts query --court scotus --docket-number 26-594`
   - Transfer line: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned: 1 open row (`scotus/9026000594`, *Citibank, N.A. v. Climate United Fund, et al.*, `Vide` companion docketed `2026-11-05`, `distribution_count: 1`, distributed for `2027-01-08`).
5. `uv run fedcourts query --court scotus --docket-number 26-210`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned: 1 resolved row (`scotus/9026000210`, *Donald J. Trump, President of the United States, et al. v. Neeta Thakur, et al.*, `disposition: "denied"` on `2026-11-16`, `distribution_count: 1`, `amicus_briefs: null`).
6. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 30`
   - Transfer line: `ranged corpus reads: 49 GET(s), 12845056 byte(s)`
   - Returned: 30 most recent SCOTUS `granted` petitions (through December 16, 2026, including OT2026 SG grants `26-96`, `26-142`, `26-201`, `26-304`, `26-348`, `26-239`, `26-204`, `25-1103`, `25-1343`), confirming that no other Tucker Act or OBBBA § 60002 grant-termination petition has yet been granted on the merits docket and showing typical `distribution_count: 2` on OT2026 SG grants.
7. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 30`
   - Transfer line: `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Returned: 30 recent SCOTUS `denied` rows from December 2026 (mix of applications and cert petitions).
8. `uv run fedcourts query --court scotus --originating-court cadc --era 2020s --limit 25`
   - Transfer line: none (failed CLI invocation, `Exit Code: 2`).
   - Returned: `Error: No such option: --originating-court` with CLI flag reference.
9. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 15`
   - Transfer line: `ranged corpus reads: 17 GET(s), 4456448 byte(s)`
   - Returned: 15 most recent SCOTUS `gvr` dispositions in the 2020s era (e.g., `26-116`, `26-5378`), showing hold/intervening-decision GVR patterns.
10. `uv run fedcourts query --court scotus --include-open --era 2020s --limit 40`
    - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
    - Returned: 40 recent 2020s SCOTUS rows (ordered newest decided first).

## 2. CourtListener MCP (`courtlistener`) Lookups

1. `mcp_courtlistener_search` (`type="o"`, `case_name="Solutions in Hometown Connections v. Noem"`, `num_results=5`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions","snippet"]`)
   - Returned: 1 result — *Solutions in Hometown Connections v. Kristi Noem*, 165 F.4th 835 (4th Cir. Jan. 23, 2026), cluster `10786716`, opinion `11588628`.
2. `mcp_courtlistener_search` (`type="o"`, `case_name="Fairfax County School Board v. McMahon"`, `num_results=5`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions","snippet"]`)
   - Returned: 2 results — *Fairfax County School Board v. Linda McMahon* (4th Cir. Oct. 15, 2026), cluster `11037105`, opinion `11504800`; plus E.D. Va. decision (`10655712`).
3. `mcp_courtlistener_search` (`type="o"`, `case_name="Thakur v. Trump"`, `num_results=5`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions","snippet"]`)
   - Returned: 7 total matches (5 shown), including *Thakur v. Trump*, 176 F.4th 1187 (9th Cir. May 26, 2026), cluster `10955153`, opinion `12135241`, and earlier stay opinion `148 F.4th 1096`.
4. `mcp_courtlistener_search` (`type="o"`, `case_name="National Institutes of Health v. American Public Health"`, `num_results=5`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions","snippet"]`)
   - Returned: 3 results from D. Mass. / 1st Cir. (*American Public Health Ass'n v. NIH*, 791 F. Supp. 3d 259; 145 F.4th 39).
5. `mcp_courtlistener_search` (`type="o"`, `case_name="Pacito v. Trump"`, `num_results=5`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions","snippet"]`)
   - Returned: 7 total matches (5 shown), including *Pacito v. Trump*, 169 F.4th 895 (9th Cir. Mar. 5, 2026), cluster `10831214`, opinion `11853020`.
6. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `citation="145 S. Ct. 2658"`, `num_results=5`, `fields=["caseName","citation","dateFiled","cluster_id","opinions"]`)
   - Returned: `0` results (citation string not indexed in that exact format in search).
7. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Department of Education v. California"`, `num_results=5`, `fields=["caseName","citation","dateFiled","cluster_id","opinions"]`)
   - Returned: 4 results, including *Department of Education v. California*, 604 U.S. 650 (Apr. 4, 2025), cluster `10373019`, per curiam opinion `11812489` and dissents.
8. `mcp_courtlistener_search_document` (`opinion_id=[11588628, 11504800, 12135241, 11853020]`, `query="Tucker Act"`, `snippet_size=400`)
   - Returned: 6 snippet matches in `11588628` (*Solutions in Hometown Connections*) and 17 snippet matches in `11504800` (*Fairfax County School Board*); `12135241` and `11853020` returned upstream `HTTP 429` rate-limit errors in that 4-document batch.
9. `mcp_courtlistener_search_document` (`opinion_id=[12135241, 11853020]`, `query="Tucker Act"`, `snippet_size=400`)
   - Returned: succeeded on retry — 12 snippet matches in `12135241` (*Thakur v. Trump*, 176 F.4th 1187) and 10 snippet matches in `11853020` (*Pacito v. Trump*, 169 F.4th 895).
10. `mcp_courtlistener_read_document` (`opinion_id=11812489`, `chunk_index=0`, `chunk_size=8000`)
    - Returned: full text (`7018` chars) of the *per curiam* stay opinion in *Department of Education v. California*, 604 U.S. 650 (2025).
11. `mcp_courtlistener_read_document` (`opinion_id=11810153`, `chunk_index=0`, `chunk_size=8000`)
    - Returned: full text (`3359` chars) of the lead stay order in *National Institutes of Health v. American Public Health Ass'n*, 145 S. Ct. 2658 (Aug. 21, 2025), showing the 5–4 vote alignments.
12. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="opinions"`, `item_id=11810153`, `fields=["id","cluster_id","type"]`)
    - Returned: `cluster_id: 10658242` (`type: "020lead"`).
13. `mcp_courtlistener_search` (`type="o"`, `case_name="Climate United Fund v. Citibank"`, `num_results=10`, `fields=["caseName","citation","court_id","dateFiled","cluster_id","opinions"]`)
    - Returned: 5 lower-court opinions in *Climate United Fund v. Citibank, N.A.* (D.C. Cir. panel opinion `154 F.4th 809`, D.C. Cir. Aug. 4, 2026 en banc judgment cluster `10939291`, and D.D.C. TRO/PI opinions), confirming no separate en banc concurrences or dissents were filed below.
14. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10658242`, `fields=["id","case_name","sub_opinions"]`)
    - Returned: sub-opinion URLs `11810153`–`11810158` and `11124829` for *National Institutes of Health v. American Public Health Assn.*.
15. `mcp_courtlistener_read_document` (`opinion_id=11810154`, `chunk_index=0`, `chunk_size=8000`)
    - Returned: chunk 0 (`8000` of `11416` chars) of Justice Barrett's concurring opinion in *NIH v. American Public Health Ass'n*.
16. `mcp_courtlistener_read_document` (`opinion_id=11810155`, `chunk_index=0`, `chunk_size=8000`)
    - Returned: full text (`2283` chars) of Chief Justice Roberts's opinion concurring in part and dissenting in part in *NIH v. American Public Health Ass'n*.
17. `mcp_courtlistener_read_document` (`opinion_id=11810156`, `chunk_index=0`, `chunk_size=8000`)
    - Returned: chunk 0 (`8000` of `13674` chars) of Justice Gorsuch's opinion (joined by Justice Kavanaugh) concurring in part and dissenting in part in *NIH v. American Public Health Ass'n*.

## 3. Open-Web Search (`websearch` MCP) Lookups

1. `mcp_websearch_web_search` (`query=""Pacito v. Trump" OR "Solutions in Hometown Connections" OR "Fairfax County School Board v. McMahon" certiorari"`, `max_results=5`)
   - Returned: 5 results covering Fourth and Ninth Circuit appellate pages (*Fairfax County School Board v. McMahon* oral argument/Clearinghouse/Justia and *Pacito v. Trump* Ninth Circuit pages); confirmed none of those circuit-split decisions had an active or granted Supreme Court cert petition competing with No. 26-589.
