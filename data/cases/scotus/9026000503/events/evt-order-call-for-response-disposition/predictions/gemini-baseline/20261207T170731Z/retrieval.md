# Retrieval Log

All lookups attempted beyond the provisioned inputs (`data/cases/scotus/9026000503/record/` and `metrics/statpack.md`):

## 1. Corpus Lookups (`fedcourts query`)

1. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Telemetry: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: Returned 10 resolved 2020s SCOTUS cert dockets (including Ninth Circuit cert denials and salience-scored rows) for structural comparison of distribution counts, CVSG patterns, and `sal-v10` scores.
2. `uv run fedcourts query --court scotus --citation "597 U.S. 507" --limit 5`
   - Telemetry: `ranged corpus reads: 9 GET(s), 2359296 byte(s)`
   - Result: Returned 0 rows with a `note:` line reporting that only 195 SCOTUS rows carry parallel reporter citations (`citations` holds a row's own parallel cites rather than a citation graph).
3. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10`
   - Telemetry: `ranged corpus reads: 32 GET(s), 8323072 byte(s)`
   - Result: Returned 10 granted 2020s SCOTUS dockets (OT2026 cert grants and interim applications) to compare distribution trajectories and counsel/amicus profiles of recent grants.
4. `uv run fedcourts query --court scotus --party "Lathus" --limit 5`
   - Telemetry: Failed CLI option check (exit code 2, 0 ranged reads; `--party` is not a supported flag on `fedcourts query`).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", citation="56 F.4th 1238", fields=["caseName", "citation", "dateFiled", "court_id", "cluster_id", "opinions", "citeCount"])`
   - Result: 1 hit — *Shayna Lathus v. City of Huntington Beach*, 56 F.4th 1238 (9th Cir. Jan. 5, 2023) (`cluster_id: 9368384`, `opinion_id: 11866002`, `citeCount: 93`), with lead-opinion snippet by Judge Hurwitz holding that an appointed municipal advisory board member is the "public face" of the appointing official and can be dismissed for political reasons under *Branti*/*Hobler*.
2. `mcp_courtlistener_search(type="o", q='"Lathus" "Huntington Beach"', fields=["caseName", "citation", "dateFiled", "court_id", "docketNumber"])`
   - Result: 4 Ninth Circuit opinions citing *Lathus* (2023–2025).
3. `mcp_courtlistener_read_document(opinion_id=11866002)`
   - Result: Returned `"No text is available for this document."`
4. `mcp_courtlistener_search(type="o", q='"Elrod" "Branti" "Pickering" "policymaker"', filed_after="2022-06-01", fields=["caseName", "citation", "dateFiled", "court_id", "docketNumber"])`
   - Result: 5 post-June-2022 federal decisions discussing the *Elrod*-*Branti* / *Pickering* policymaker interaction, including *Lathus* (9th Cir. 2023), *Andrew H. Warren v. Ron DeSantis*, 90 F.4th 1115 (11th Cir. 2024), *McAdams v. Ladner*, 608 F. Supp. 3d 416 (S.D. Miss. 2022), and *Fowler v. Stolle*, 760 F. Supp. 3d 416 (E.D. Va. 2024).
5. `mcp_courtlistener_search(type="o", court="scotus", q='"Lathus" OR ("Elrod" "Branti" "Pickering")', fields=["caseName", "citation", "dateFiled", "docketNumber"])`
   - Result: 7 Supreme Court opinions (*Heffernan* (2016), *Janus* (2018), *O'Hare Truck Service* (1996), *Umbehr* (1996), *Rutan* (1990), *Knight* (1984), *Connick* (1983)), confirming no intervening Supreme Court merits opinion since *Kennedy v. Bremerton* (2022) has resolved the *Elrod*-*Branti* / *Pickering* policymaker-speech split.
6. `mcp_courtlistener_search(type="d", court="scotus", case_name="Lathus v. City of Huntington Beach", fields=["caseName", "docketNumber", "dateFiled"])`
   - Result: 0 dockets returned.

## 3. Web Searches (`websearch` MCP)

1. `mcp_websearch_web_search(query='"Lathus v. City of Huntington Beach" certiorari OR Supreme Court', max_results=5)`
   - Result: 5 results regarding an unrelated municipal housing-law petition (*City of Huntington Beach v. Newsom*, No. 25-337, cert. denied Feb. 23, 2026), confirming that no certiorari petition was filed or granted in *Shayna Lathus v. City of Huntington Beach*.
