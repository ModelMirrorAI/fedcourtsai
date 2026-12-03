# Retrieval Log (`scotus/9026000698` — `evt-petition-arrival-disposition`)

Mode: `forward` (`DECIDED_BEFORE` unset; `context.cutoff = "2026-12-03"`). No query sought this case's own disposition or any external forecast.

## 1. `fedcourts` CLI Lookups

1. **Path resolution and CLI help check:**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9026000698" --event "evt-petition-arrival-disposition" --role predictor` and `uv run fedcourts query --help`
   - Stderr ranged reads: none (`0` corpus reads; resolved paths and printed flag schema).

2. **Initial corpus query attempt (failed flag syntax):**
   - Command: `uv run fedcourts query --court scotus --kind petition --text "Mullane publication notice in rem" --limit 15 && echo "---" && uv run fedcourts query --court scotus --kind petition --text "validation action California notice due process" --limit 10`
   - Result: Refused by CLI (`Error: No such option: --kind`; `fedcourts query` accepts structured flags only, no `--kind` or `--text`). No corpus reads executed.

3. **2020s SCOTUS granted and denied priors:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10` and `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Stderr ranged reads: `ranged corpus reads: 41 GET(s), 10747904 byte(s)` (first call); `ranged corpus reads: 0 GET(s), 0 byte(s)` (second call, cached).
   - Result: Returned 10 recent 2020s SCOTUS granted rows (e.g., `25-944` *Robinhood Markets, Inc. v. Sodha*, `26-239` *Mullin v. RAICES*, `25-1408` *Goldman Sachs Bank USA v. Brown*) and 10 recent 2020s SCOTUS denied rows.

4. **Re-query with field extraction (initial Python `KeyError` on `salience_band`, then succeeded with `.get()`):**
   - Command (attempt 1): `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5 | python3 -c ...`
   - Stderr ranged reads: `ranged corpus reads: 0 GET(s), 0 byte(s)` (Python one-liner failed with `KeyError: 'salience_band'`).
   - Command (attempt 2): `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5 | python3 -c ...` and `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10 | python3 -c ...`
   - Stderr ranged reads: `ranged corpus reads: 0 GET(s), 0 byte(s)` on both calls.
   - Result: Extracted originating courts, distribution counts, and CVSG dates on recent granted and denied SCOTUS rows.

5. **2020s SCOTUS cert grants originating from California state courts:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 100 | python3 -c ...`
   - Stderr ranged reads: `ranged corpus reads: 50 GET(s), 13107200 byte(s)`.
   - Result: Returned 100 recent 2020s SCOTUS granted rows; `0` of `100` originated from any California state court.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_search`** (`type="o"`, `q='"San Antonio Independent School District" "Mullane" OR "Mennonite" validation'`, `num_results=10`):
   - Returned `count=707` (`query_id="45326072"`), surveying Texas validation precedent including *State of Texas v. San Antonio Independent School District*, 677 S.W.3d 915 (Tex. 2023).
2. **`mcp_courtlistener_search`** (`type="o"`, `q='"Code Civ. Proc." "860" "Mullane" OR "Mennonite" "validation"'`, `num_results=10`):
   - Returned `count=141` (`query_id="2181c0dc"`), surveying California Code Civ. Proc. § 860 validation opinions including *Coachella Valley Water Dist. v. Super. Ct.* (2021), *Davis v. Fresno Unified School Dist.* (2023), and *Colonies Partners, L.P. v. Superior Court*, 239 Cal. App. 4th 689 (2015).
3. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `filed_after="2005-01-01"`, `q='"Mennonite Board of Missions" OR ("Mullane" "publication" "in rem")'`, `num_results=10`):
   - Returned `count=0` (`query_id="62847122"`).
4. **`mcp_courtlistener_search`** (`type="o"`, `q='"DeKalb County v. City of Decatur" OR "677 S.E.2d 391" OR "682 S.W.3d 191" OR "918 S.E.2d 698"'`, `num_results=10`):
   - Returned `count=17` (`query_id="8459591c"`), including *DeKalb County v. City of Decatur*, 677 S.E.2d 391 (Ga. Ct. App. 2009) and *City of Decatur v. DeKalb County*, 713 S.E.2d 846 (Ga. 2011).
5. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `filed_after="2005-01-01"`, `q='"Mullane" "Jones v. Flowers"'`, `num_results=10`):
   - Returned `count=2` (`query_id="916325fd"`): *Jones v. Flowers*, 547 U.S. 220 (2006), and *United Student Aid Funds, Inc. v. Espinosa*, 559 U.S. 260 (2010).
6. **`mcp_courtlistener_analyze_citations`** (`Job ID: ffd44eae`):
   - Exploratory verification of 7 validation/due-process citations (*DeKalb County*, *Golden Gate Hill Development Co. v. County of Alameda*, 242 Cal. App. 4th 760 (2015), *Mennonite Board of Missions v. Adams*, 462 U.S. 791 (1983), *Jones v. Flowers*, 547 U.S. 220 (2006), etc.).
7. **`mcp_courtlistener_search`** (`type="o"`, `q='"Warner v. Hillsborough" OR "187 F.4th 1318" OR "HNRC Dissolution"'`, `num_results=5`):
   - Returned `count=45` (`query_id="103add60"`), *In re HNRC Dissolution Co.* bankruptcy decisions.
8. **`mcp_courtlistener_analyze_citations`** (`Job ID: 2944d3bd`):
   - Verified 9 key authorities from `petition.txt`'s Table of Authorities: *Mullane* (339 U.S. 306), *Tulsa Professional Collection Services* (485 U.S. 478), *Richards v. Jefferson County* (517 U.S. 793), *Peralta* (485 U.S. 80), *City of West Covina v. Perkins* (525 U.S. 234), *McKesson* (496 U.S. 18), *Reich v. Collins* (513 U.S. 106), and `3 F.4th 912` (*Alliance WOR Properties, LLC v. Illinois Methane, LLC* / *In re HNRC Dissolution Co.*, cluster `4899133`); `187 F.4th 1318` was too recent to resolve by reporter string.
9. **`mcp_courtlistener_search`** (`type="o"`, `q='"Hillsborough County Clerk" "Mullane"'`, `num_results=5`):
   - Returned `count=3` (`query_id="d8cbeabc"`), locating *Blake Warner v. Hillsborough County Clerk of Courts*, cluster `10952027` (11th Cir. Aug. 17, 2026).
10. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="opinions"`, `query={"cluster": 10952027, "fields": ["id", "type"]}`):
    - Returned opinion `11419619` (`query_id="2828277e"`).
11. **`mcp_courtlistener_call_endpoint`** (`endpoint_id="opinions"`, `query={"cluster": 4899133, "fields": ["id", "type"]}`):
    - Returned opinions `11542024` and `4702912` (`query_id="38e92127"`).
12. **`mcp_courtlistener_search_document`** (`opinion_id=[11419619, 4702912]`, `query="Mullane"`):
    - Returned 31 snippets in `11419619` (*Warner*, confirming it concerned forfeiture of an individual litigant's own funds deposited in a county court registry under Fla. Stat. § 116.21) and snippets in `4702912`.
13. **`mcp_courtlistener_search`** (`type="d"`, `court="scotus"`, `filed_before="2026-11-01"`, `q='"Mullane" "publication"'`, `num_results=10`):
    - Returned `count=0` (`query_id="a1e019cb"`).
14. **`mcp_courtlistener_search_document`** (`opinion_id=11542024`, `query="Mullane"`):
    - Returned 35 snippets in `11542024` (*Alliance WOR Properties / In re HNRC Dissolution Co.*, 3 F.4th 912 (6th Cir. 2021)), confirming it addressed bankruptcy notice to a known owner of recorded real-property interests.

## 3. Web Searches

None attempted.
