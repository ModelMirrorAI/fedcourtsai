# Retrieval Log — `scotus/9026000519` (`evt-order-call-for-response-disposition`)

Mode: `forward` (`cutoff: 2026-11-18`, `decided_before: null`). No external forecasts or prediction markets were queried or encountered.

## 1. Corpus CLI (`uv run fedcourts query`)

1. `uv run fedcourts query --court scotus --citation "582 U.S. 98" --limit 5`
   - Stderr transfer: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (printed coverage note that only 195 SCOTUS rows carry populated parallel reporter citations).
2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr transfer: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`
   - Result: Returned 10 recent 2020s SCOTUS granted cert priors (including distribution counts, counsel structures, and originating courts).
3. `uv run fedcourts query --court scotus --attorney "Stuart Banner" --limit 20` (chained with `--party`)
   - Result: CLI usage error (`No such option: --attorney`; `fedcourts query` accepts structured flags `--court`, `--docket-number`, `--topic`, `--judge`, `--citation`, `--disposition`, `--era`, `--decided-before`, etc.). Re-issued with supported flags below.
4. `uv run fedcourts query --court scotus --docket-number 26-519 --include-open`
   - Stderr transfer: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned the open corpus row for `scotus/9026000519` (`last_live_polled: "2026-12-07"`, `disposition: null`, counsel Stuart Banner and Nicholas Scott Brod, no amicus counsel listed).
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Stderr transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm local corpus service cache)
   - Result: Returned 15 recent 2020s SCOTUS cert denials for comparison on distribution counts and counsel profiles.
6. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 10`
   - Stderr transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm local corpus service cache)
   - Result: Returned 10 recent 2020s SCOTUS GVR priors showing typical single-distribution intervening-precedent GVR patterns.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca6", case_name="Doe v. Burlew", num_results=5, fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions", "snippet"])`
   - Result: Returned 1 hit — *John Doe v. John Burlew*, 165 F.4th 525 (6th Cir. Jan. 26, 2026), No. 24-5743 (`cluster_id: 10779559`, `opinion_id: 11571510`), Judge Murphy lead opinion applying *Moody v. NetChoice, LLC*, 603 U.S. 707 (2024), to a facial First Amendment challenge to Kentucky's sex-offender social-media real-name statute.
2. `mcp_courtlistener_search(type="o", court="ca6", case_name="Whitmer", docket_number="25-1414", num_results=5, fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions", "snippet"])`
   - Result: Returned 1 hit — *John Doe A v. Gretchen Whitmer*, Nos. 25-1413/1414 (6th Cir. Nov. 13, 2026) (`cluster_id: 11061127`, `opinion_id: 11528927`), published Sixth Circuit opinion (`26a0303p.06`) resolving the appeal cited as pending at Pet. 17.
3. `mcp_courtlistener_search(type="o", court="ca2", case_name="Cornelio v. Connecticut", num_results=5, fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "opinions", "snippet"])`
   - Result: Returned 1 hit — *Cornelio v. Connecticut*, 32 F.4th 160 (2d Cir. Apr. 26, 2022), No. 20-4106-cv (`cluster_id: 6462793`, `opinion_id: 11566890`).
4. `mcp_courtlistener_search_document(opinion_id=[11528927, 11571510], query="internet identifier")`
   - Result: 4 matches in *Doe v. Whitmer* (`11528927`) describing Michigan SORA 2021's internet-identifier reporting provisions and noting what remained at issue on appeal; `"No text is available for this document."` on *Doe v. Burlew* (`11571510`).
5. `mcp_courtlistener_search_document(opinion_id=[11528927, 11571510], query="First Amendment")`
   - Result: 0 matches in *Doe v. Whitmer* (`11528927`); `"No text is available for this document."` on `11571510`.
6. `mcp_courtlistener_read_document(opinion_id=11528927, chunk_index=[0, 1], chunk_size=8000)`
   - Result: Read opening 16,000 characters of *Doe v. Whitmer* (`11528927`), confirming the Sixth Circuit appeal decided November 13, 2026 addressed Ex Post Facto and due-process/equal-protection/vagueness issues rather than the unappealed district-court First Amendment ruling.
7. `mcp_courtlistener_read_document(opinion_id=11571510, chunk_index=[0, 1], chunk_size=8000)`
   - Result: Returned `"No text is available for this document."`
8. `mcp_courtlistener_search_document(opinion_id=11528927, query="speech")`
   - Result: 0 matches in *Doe v. Whitmer* (`11528927`), confirming no First Amendment speech holding in the Sixth Circuit's November 13, 2026 decision.

## 3. Web Search & Live Docket Fetches (`forward` mode)

1. `mcp_websearch_web_search(query='site:supremecourt.gov "26-519" "Smathers"', max_results=5)`
   - Result: Returned general supremecourt.gov docket search index snippets confirming docket 26-519's filing, waiver, and response-requested status.
2. `mcp_websearch_web_search(query='"Doe v. Burlew" "165 F.4th 525"', max_results=5)`
   - Result: Returned snippets from the W.D. Ky. October 8, 2026 remand opinion (*Doe v. Burlew*, No. 4:24-cv-00045-GNS) summarizing the Sixth Circuit's holding in *Doe v. Burlew*, 165 F.4th 525, 529, 532–35 (6th Cir. 2026), which vacated the preliminary injunction because the plaintiff pursued only a facial First Amendment overbreadth challenge without satisfying *Moody v. NetChoice*'s comprehensive facial-comparison standard.
3. `web_fetch` on `https://www.supremecourt.gov/docket/docketfiles/html/public/26-519.html`
   - Result: Returned static HTML shell metadata for No. 26-519 (dynamic docket rows load from the Court's JSON feed below).
4. `web_fetch` on `https://www.supremecourt.gov/RSS/Cases/JSON/26-519.json`
   - Result: Returned the complete live Supreme Court docket JSON for No. 26-519 through December 7, 2026, showing two post-snapshot entries — December 1, 2026 motion by respondent North Carolina to extend the response deadline from December 17, 2026 to January 19, 2027, and December 2, 2026 Clerk order granting that extension to January 19, 2027 — with zero amicus briefs filed and the petition still pending.
