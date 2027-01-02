# Retrieval Log

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Zorn" --limit 5`
   - Stderr: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
   - Result: Returned 1 row — `scotus/72528904` (*Jacob P. Zorn v. Shela M. Linton*, No. 25-297, filed 2025-09-15, distributed 10 times, `disposition: "granted"`, `merits_judgment: "reversed"` on 2026-03-23, `cvsg_date: null`).
2. `uv run fedcourts query --court scotus --case-name "Benton" --merits-judgment any --limit 5`
   - Stderr: `ranged corpus reads: 117 GET(s), 30670848 byte(s)`
   - Result: 0 rows matched under `--merits-judgment any` (`note: merits-judgment filter: no judged row matched in scope (scotus)`).
3. `uv run fedcourts query --court scotus --disposition granted --limit 15`
   - Stderr: `ranged corpus reads: 74 GET(s), 19398656 byte(s)`
   - Result: Returned 15 recent SCOTUS granted cert petitions for general grant-cohort context.
4. `uv run fedcourts query --court scotus --docket-number "21-789"`
   - Stderr: `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
   - Result: Returned 1 row — `scotus/72474542` (*Casey Benton v. Mary Bradley, as Administrator of the Estate of Troy Robinson, et al.*, No. 21-789, originating from CA11 No. 20-11509, *Bradley v. Benton*, 10 F.4th 1232; filed 2021-11-29, distributed once on 2022-02-18, `distribution_count: 1`, `cvsg_date: null`, `disposition: "denied"` on 2022-02-22).
5. `uv run fedcourts query --court scotus --judge "Misha Tseytlin" --limit 5`
   - Stderr: `ranged corpus reads: 750 GET(s), 196411392 byte(s)`
   - Result: 0 rows returned (`--judge` indexes judicial authors rather than counsel).

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Zorn v. Linton"`, `num_results=5`)
   - Result: Returned 3 matches including *Zorn v. Linton*, 607 U.S. 568 (filed 2026-03-23, `cluster_id: 11454503`, `opinion_id: 12141086`).
2. `mcp_courtlistener_search` (`type="o"`, `case_name="Stewart v. Garcia"`, `num_results=5`)
   - Result: Returned 7 matches; top match *Clayton Stewart v. Victor Garcia*, 139 F.4th 698 (8th Cir. June 5, 2025, `cluster_id: 10599045`, `opinion_id: 11610891`).
3. `mcp_courtlistener_search` (`type="o"`, `case_name="Root v. Comstock"`, `num_results=5`)
   - Result: Returned 0 matches in CourtListener opinion search index.
4. `mcp_courtlistener_read_document` (`opinion_id=12141086`, full read and chunks `[1, 2]`)
   - Result: Read full per curiam opinion in *Zorn v. Linton*, 607 U.S. 568 (2026) (`17,320` chars), reversing the Second Circuit on Fourth Amendment qualified-immunity specificity grounds.
5. `mcp_courtlistener_read_document` (`opinion_id=11610891`, full initial response and `chunk_index=3`) and `mcp_courtlistener_search_document` (`opinion_id=11610891`, `query="Bradley"`)
   - Result: Read the Eighth Circuit's qualified-immunity analysis in *Stewart v. Garcia*, 139 F.4th 698 (8th Cir. 2025), including its discussion of *Bradley v. Benton*, 10 F.4th 1232 (11th Cir. 2021), and *Tennessee v. Garner* as applied to April 2018 tasing of a fleeing suspect on an 8.5-to-9-foot fence.
6. `mcp_courtlistener_search` (`type="o"`, `court="ca11"`, `case_name="Edwards v. Grubbs"`, `num_results=5`)
   - Result: Returned 2 clusters for the decision below: the original March 13, 2026 panel decision (`169 F.4th 1261`, `cluster_id: 10845066`) and the June 30, 2026 substituted panel decision (`179 F.4th 909`, `cluster_id: 10914202`).
7. `mcp_courtlistener_read_document` (`opinion_id=11853468`)
   - Result: Read Judge Newsom's complete June 30, 2026 partial dissent in *Edwards v. Grubbs*, 179 F.4th 909, 938–40 (`11,241` chars), supplying the final pages omitted by the 150,000-character pipeline cap in `decision-below.txt` and `petition.txt`.
8. `mcp_courtlistener_read_document` (`opinion_id=11864824`)
   - Result: Read Judge Newsom's complete March 13, 2026 partial dissent (`169 F.4th 1261`, `11,036` chars), confirming why the panel issued its June 30, 2026 substituted opinion abandoning "obvious clarity."
9. `mcp_courtlistener_get_endpoint_item` (`endpoint_id="clusters"`, `item_id=11454503`)
   - Result: Confirmed *Zorn v. Linton* (`607 U.S. 568`) carries two sub-opinions: `12141086` (per curiam) and `12145183` (dissent).
10. `mcp_courtlistener_read_document` (`opinion_id=12145183`)
    - Result: Read Justice Sotomayor's dissent (joined by Justices Kagan and Jackson) from summary reversal in *Zorn v. Linton*, 607 U.S. at 575–82 (`30,303` chars).

## 3. Web Search MCP Calls (`websearch`)

1. `mcp_websearch_web_search` (`query=""Bradley v. Benton" certiorari OR "Stewart v. Garcia" certiorari"`, `max_results=5`)
   - Result: Identified the Supreme Court certiorari petition in *Bradley v. Benton* under docket number No. 21-789 (*Casey Benton v. Mary Jo Bradley*). (`19` searches remaining.)
2. `mcp_websearch_web_search` (`query=""21-789" "Benton" "Bradley" certiorari"`, `max_results=5`)
   - Result: Returned snippets from the brief in opposition and reply brief in *Benton v. Bradley*, No. 21-789, confirming the petition directly challenged *Bradley v. Benton*, 10 F.4th 1232 (11th Cir. 2021). (`18` searches remaining.)
3. `mcp_websearch_web_search` (`query=""Stewart v. Garcia" "139 F.4th 698" "certiorari" OR "petition""`, `max_results=5`)
   - Result: Returned the June 5, 2025 Eighth Circuit opinion metadata and unrelated habeas references; no Supreme Court cert petition from *Stewart v. Garcia*, 139 F.4th 698 (8th Cir. 2025), appeared. (`17` searches remaining.)
