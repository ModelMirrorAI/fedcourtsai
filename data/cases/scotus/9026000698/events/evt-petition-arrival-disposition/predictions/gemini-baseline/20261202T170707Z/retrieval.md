# Retrieval Log

Mode: `forward` (`decided_before: null`, `cutoff: "2026-12-03"`). No queries were made for this case's own disposition, subsequent history, or any external forecast.

## 1. Corpus Queries (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --citation "547 U.S. 220" --citation "517 U.S. 793" --limit 5`
   - Transfer: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned, with CLI note explaining that only 195 SCOTUS rows carry reporter citations in the `citations` column (holding a case's own parallel cites) and recommending `--court` / `--disposition` / `--era` for corpus priors and CourtListener MCP for citation lookups.
2. `uv run fedcourts query --court scotus --era roberts --disposition denied --limit 5`
   - Transfer: none (CLI argument validation error before corpus read).
   - Result: Rejected `'roberts'` as an unknown `--era` token and printed the closed decade vocabulary (`2020s`, etc.).
3. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
   - Transfer: `ranged corpus reads: 3 GET(s), 786432 byte(s)`
   - Result: Returned 5 resolved 2020s SCOTUS cert denials (`scotus/9026006246`, `scotus/9526000762`, and three additional recent OT2026 denials), confirming recent docketed denial structure and signal fields.
4. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - Transfer: `ranged corpus reads: 5 GET(s), 1146880 byte(s)`
   - Result: Returned 5 resolved 2020s SCOTUS cert grants, confirming distribution/amicus profile of granted petitions.

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", case_name="Warner v. Hillsborough", num_results=5, fields=[...])`
   - Result: 1 match — *Blake Warner v. Hillsborough County Clerk of Courts*, No. 24-10748 (11th Cir. Aug. 17, 2026), `cluster_id=10952027`, `opinion_id=11419619`.
2. `mcp_courtlistener_search(type="o", case_name="HNRC Dissolution", num_results=5, fields=[...])`
   - Result: 9 bankruptcy/BAP matches in *In re HNRC Dissolution Co.* (`585 B.R. 837`, etc.).
3. `mcp_courtlistener_read_document(opinion_id=11419619, chunk_index=[0, 1])`
   - Result: Read first two 8,000-char chunks of *Blake Warner v. Hillsborough County Clerk of Courts* (11th Cir. Aug. 17, 2026); confirmed the case involved county forfeiture of an individual tenant's $3,600 court-registry eviction deposit under Fla. Stat. § 116.21 after 13 returned mailings and publication in a small Spanish-language weekly—not an *in rem* municipal rate or bond validation statute.
4. `mcp_courtlistener_search(type="o", citation="3 F.4th 912", num_results=5, fields=[...])`
   - Result: 1 match — *Alliance WOR Properties, LLC v. Illinois Methane, LLC* (*In re HNRC Dissolution Co.*), 3 F.4th 912 (6th Cir. 2021), `cluster_id=4899133`, `opinion_id=11542024`, confirming it is a Chapter 11 bankruptcy sale-notice dispute over a specific recorded mineral covenant.
5. `mcp_courtlistener_search(type="o", q=""validation" "Mullane" "publication" "in rem"", num_results=10, fields=[...])`
   - Result: 11 matches across state and federal courts addressing *Mullane* publication notice in *in rem* validation proceedings, including *Salt Lake City Corp. v. Jordan River Restoration Network*, 299 P.3d 990, 2012 UT 84 (`opinion_id=5158462`), and *City of Magnolia v. Magnolia Bible Church*, 629 S.W.3d 471 (Tex. App.—Austin 2020) (`opinion_id=4645392`).
6. `mcp_courtlistener_search_document(opinion_id=[5158462, 4645392], query="Mullane", snippet_size=400)`
   - Result: Retrieved *Mullane* analysis excerpts in both *Salt Lake City Corp.* (upholding Bond Validation Act publication notice under *Mullane*) and *City of Magnolia* (examining Texas EDJA publication notice for a municipal water surcharge).
7. `mcp_courtlistener_search(type="o", case_name="Magnolia Bible Church", num_results=5, fields=[...])`
   - Result: 6 matches for the concurring, dissenting, and majority opinions in *City of Magnolia v. Magnolia Bible Church* (Tex. App.—Austin Dec. 18, 2020).
8. `mcp_courtlistener_read_document(opinion_id=4645389, chunk_index=[0, 1])`
   - Result: Read Justice Triana's concurring opinion in *City of Magnolia*, finding EDJA publication notice inadequate as to known churches that had threatened suit over a water surcharge.
9. `mcp_courtlistener_read_document(opinion_id=5158462, chunk_index=[6, 7])`
   - Result: Read the Utah Supreme Court's *Mullane* holding in *Salt Lake City Corp.*, 299 P.3d at 1007–08 (collecting Florida and Alabama Supreme Court validation decisions and holding newspaper publication satisfies due process in *in rem* validation proceedings).
10. `mcp_courtlistener_read_document(opinion_id=4645393, chunk_index=[0, 1])`
    - Result: Read Justice Baker's dissenting opinion in *City of Magnolia*.
11. `mcp_courtlistener_search(type="o", q=""629 S.W.3d 471" OR ("Magnolia Bible Church" AND "City of Magnolia")", num_results=5, fields=[...])`
    - Result: Confirmed cluster `11109363` (`629 S.W.3d 471`) with no subsequent Texas Supreme Court merits opinion.
12. `mcp_courtlistener_search(type="o", court="tex", q=""Magnolia Bible Church" OR "1205.043"", num_results=5, fields=[...])`
    - Result: 0 matches, confirming the Texas Supreme Court has not issued an opinion adopting the *City of Magnolia* concurrences' *Mullane* theory.
13. `mcp_courtlistener_search(type="d", court="scotus", q=""Klockenga" OR "Cotchett, Pitre"", num_results=5, fields=[...])`
    - Result: 0 matches (initial check before reading full unmasked petition cover identifying Anne L. Rauch / Berding & Weil LLP as counsel of record).
