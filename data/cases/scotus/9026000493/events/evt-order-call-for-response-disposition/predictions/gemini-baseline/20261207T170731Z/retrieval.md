# Retrieval Log

Cell mode: `forward` (`cutoff: "2026-11-20"`, `cut_kind: "date"`). All queries respected the no-forecast-exposure rule; no forecasts or predictions of this case were sought or encountered.

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - Stderr: `ranged corpus reads: 39 GET(s), 10158080 byte(s)`
   - Returned: 5 recent 2020s SCOTUS granted cert petitions (including OT2026 grants with salience scores, distribution counts, and counsel structure) for prior comparison.
2. `uv run fedcourts query --court scotus --citation "472 U.S. 511" --limit 3` (and repeated once with `--limit 2` to capture exact stderr transfer stats cleanly)
   - Stderr (initial call, masked in combined command output, verified on repeat): `ranged corpus reads: 5 GET(s), 1310720 byte(s)`
   - Returned: 0 rows (CLI note explaining reporter citations are sparsely populated on pre-modern SCOTUS rows and recommending CourtListener MCP for specific reporter-citation lookup).
3. `uv run fedcourts query --court scotus --originating-court ca5 --era 2020s --disposition granted --limit 5`
   - Failed (CLI usage error: `No such option: --originating-court`); printed valid `fedcourts query` flags.
4. `uv run fedcourts query --court scotus --era 2020s --disposition summary-reversal --limit 5`
   - Stderr: `ranged corpus reads: 1112 GET(s), 291438592 byte(s)`
   - Returned: 0 rows matching `summary-reversal` in that slice (or empty stdout before next command).
5. `uv run fedcourts query --court scotus --docket-number "26-644" --include-open --limit 2`
   - Stderr: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Returned: 1 open corpus row (`scotus/9026000644`, *Marin Lopez, et al. v. Eduardo Ramirez, et al.*, docketed 2026-11-17, counsel Paul Whitfield Hughes III, `distribution_count: 0`, `salience_score: 0.0337`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="r"`, `court="txsd"`, `docket_number="7:20-cv-00033"`)
   - Returned: 1 RECAP docket (`docket_id: 16802039`, *Lopez v. Rio Grande City Consolidated Independent School District*, filed 2020-02-04, `dateTerminated: null`).
2. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Geo Group v. Menocal"`)
   - Returned: 4 clusters, including merits decision `cluster_id: 11075703` (`146 S. Ct. 774`, filed 2026-02-25) and `cluster_id: 10800194` (filed 2026-02-25).
3. `mcp_courtlistener_search` (`type="o"`, `court="ca5"`, `case_name="Wertenbroch v. Hardeman"`)
   - Returned: 1 cluster (`cluster_id: 10869840`, `178 F.4th 186`, filed 2026-06-03).
4. `mcp_courtlistener_get_endpoint_schema` (`endpoint_id="docket-entries"`)
   - Returned: schema and field choices for `docket-entries`.
5. `mcp_courtlistener_get_endpoint_schema` (`endpoint_id="opinions"`)
   - Returned: schema and field choices for `opinions`.
6. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `docket=16802039`, `order_by="-entry_number"`, `num_results=25`)
   - Returned: 25 entries (sorted with null entry numbers first from 2020–2025).
7. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `docket=73128952`, `order_by="-date_filed"`, `num_results=25`)
   - Returned: 0 entries (Fifth Circuit docket entries not populated in RECAP).
8. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `cluster=11075703`)
   - Returned: 3 opinion records (`11550979` lead by Kagan, `11550980` concurrence by Thomas, `11550981` concurrence by Alito).
9. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `cluster=10869840`)
   - Returned: 2 opinion records (`11565321` lead by Clement, `11337297` combined).
10. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `docket=16802039`, `order_by="-date_filed"`, `num_results=20`)
    - Returned: 20 most recent SDTX docket entries through `2026-11-20` (Entries 153–157 and unnumbered minute/oral orders).
11. `mcp_courtlistener_read_document` (`opinion_id=11550979`, `chunk_index=0`)
    - Returned: `"No text is available for this document."` (text lived on sibling combined opinion in cluster `10800194`, read below).
12. `mcp_courtlistener_read_document` (`opinion_id=11565321`, `chunk_index=0`)
    - Returned: `"No text is available for this document."`
13. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `docket=16802039`, `order_by="-date_filed"`, `fields=["id","date_filed","entry_number","description","recap_documents"]`, `num_results=10`)
    - Returned: RECAP document descriptions for latest SDTX entries (`2026-08-04` Notice of Reassignment, `2026-08-13` USCA Order/mandate and Set/Reset Deadlines, `2026-09-29` Status Report, `2026-11-20` Oral Order).
14. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `cluster=10800194`)
    - Returned: combined slip opinion `id: 11266870` for *Geo Group, Inc. v. Menocal*.
15. `mcp_courtlistener_read_document` (`opinion_id=11337297`, `chunk_index=0`)
    - Returned: `"No text is available for this document."`
16. `mcp_courtlistener_read_document` (`opinion_id=11266870`, `chunk_index=0` and `chunk_index=[9, 10, 11]`)
    - Returned: Syllabus and concurring opinions of Justices Thomas and Alito in *Geo Group, Inc. v. Menocal*, 607 U.S. 438 (Feb. 25, 2026), unanimously affirming the Tenth Circuit and emphasizing narrow collateral-order boundaries under *Cohen* and *Will v. Hallock*.
17. `mcp_courtlistener_search` (`type="o"`, `q=""qualified immunity" "mediation" "collateral order""`, `num_results=10`)
    - Returned: 22 results, including *Lopez v. Ramirez* (`181 F.4th 593`), *Ellis v. Salt Lake City Corp.* (`147 F.4th 1206`, 10th Cir. 2025), and *Pearson v. MDOC* (`170 F.4th 1027`, 6th Cir. 2026).
18. `mcp_courtlistener_call_endpoint` (`endpoint_id="opinions"`, `cluster=10647959`) and (`cluster=10816966`)
    - Returned: opinion IDs `11856571`/`11114546` (*Ellis*) and `11855336`/`11855335`/`11283737` (*Pearson*).
19. `mcp_courtlistener_search_document` (`opinion_id=[11114546, 11283737]`, `query="mediation"`) and (`opinion_id=[11856571, 11855335]`, `query="mediation"`)
    - Returned: `"No text is available for this document."` on those recent opinion records.
20. `mcp_courtlistener_search` (`type="o"`, `citation="91 F.3d 1445"`)
    - Returned: *In re Bouchard Transportation Co. v. Florida Department of Environmental Protection*, 91 F.3d 1445 (11th Cir. 1996) (`opinion_id: 71172`).
21. `mcp_courtlistener_read_document` (`opinion_id=71172`, `chunk_index=0` and `chunk_index=1`)
    - Returned: Full Eleventh Circuit jurisdictional analysis in *Bouchard* (Eleventh Amendment objection overruled in district court while active two-month mediation remained compulsory; court of appeals exercised collateral-order jurisdiction over mediation directive while remanding immunity merits to district court).

## 3. Web Searches and Official Docket Fetches (`mcp_websearch_web_search` and `web_fetch`)

1. `mcp_websearch_web_search` (`query="site:supremecourt.gov "26-644" "Lopez""`, `max_results=5`)
   - Returned: older unrelated *Lopez* PDFs on `supremecourt.gov` (new Nov. 2026 docket not yet indexed in search engine).
2. `mcp_websearch_web_search` (`query="site:supremecourt.gov "26-493" "Ramirez""`, `max_results=5`)
   - Returned: older unrelated *Ramirez* PDFs on `supremecourt.gov`.
3. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-493.html` and `https://www.supremecourt.gov/docket/docketfiles/html/public/26-644.html`
   - Returned: Official SCOTUS public docket HTML metadata and counsel blocks for No. 26-493 and *Vide* related case No. 26-644.
4. `web_fetch` on `https://www.supremecourt.gov/RSS/Cases/JSON/26-644.json`, `https://www.supremecourt.gov/RSS/Cases/JSON/26-493.json`, and `https://www.supremecourt.gov/qp/26-00644qp.pdf`
   - Returned: Official SCOTUS JSON docket entries and filing links for No. 26-644 (revealing filename `26-xx Conditional Cross-Petition.pdf` at `https://www.supremecourt.gov/DocketPDF/26/26-644/432633/20261113163242058_26-xx%20Conditional%20Cross-Petition.pdf`; `26-00644qp.pdf` was not published because No. 26-644 has not been granted).
5. `web_fetch` on `https://www.supremecourt.gov/DocketPDF/26/26-644/432633/20261113163242058_26-xx%20Conditional%20Cross-Petition.pdf`
   - Returned: Summary of Question Presented ("Whether the Court should overrule or recalibrate the doctrine of qualified immunity"), procedural history, and arguments in Respondents' November 13, 2026 Conditional Cross-Petition.
6. `web_fetch` on `https://www.supremecourt.gov/RSS/Cases/JSON/26-493.json`
   - Returned: Complete chronological `ProceedingsandOrder` list confirming no new docket entries or extensions have been docketed on No. 26-493 between the November 19, 2026 response-requested entry and December 7, 2026.
