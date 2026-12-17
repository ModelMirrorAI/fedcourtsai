# Retrieval Log (`scotus/9526000861` — `evt-motion-disposition`)

In keeping with the prompt rules, no lookup was attempted on the web, CourtListener, or the corpus for `26A861` (*Julie Russell v. Bruce Calder*) or its own post-arrival docket activity or disposition. Retrieval beyond the provisioned `record/` directory and committed `metrics/statpack.md` / `metrics/statpack.json` consisted solely of pre-cutoff corpus prior queries and CourtListener verification of citations appearing in the OCR-derived `application.txt` and related appellate doctrine:

## 1. Corpus CLI Lookups (`fedcourts query`)

1. **Command**:
   ```bash
   uv run fedcourts query --court scotus --era 2020s --decided-before 2026-12-01 --limit 15
   ```
   - **Transfer stderr line**: `ranged corpus reads: 37 GET(s), 9699328 byte(s)`
   - **Result**: Returned 15 resolved SCOTUS priors decided strictly before `2026-12-01`, including recent OT2026 private unmarked interim stay denials (`26A752`, *Armstrong v. Alter Trading Corp.*; `26A729`, *Buenaventura v. Buot*; `26A715`, *Odom v. Oklahoma*; `26A698`, *Simpkins v. Tennessee* — all denied without a requested response, full-Court referral, or amicus filings) and capital stay denials (`26A686`, `26A716`, both referred to the full Court and denied).

2. **Command**:
   ```bash
   uv run fedcourts query --court scotus --era 2020s --disposition granted --include-applications --decided-before 2026-12-01 --limit 15
   ```
   - **Transfer stderr line**: `ranged corpus reads: 0 GET(s), 0 byte(s)` (served from warm local corpus service cache)
   - **Result**: Returned 15 granted time-extension applications (`application_kind: "extension"`, e.g., `26A736`, `26A737`), confirming why `--include-applications` surfaces routine extension grants ahead of substantive stay rulings.

3. **Command**:
   ```bash
   uv run fedcourts query --court scotus --era 2020s --disposition granted --decided-before 2026-12-01 --limit 15
   ```
   - **Transfer stderr line**: `ranged corpus reads: 11 GET(s), 2883584 byte(s)`
   - **Result**: Returned 15 granted substantive SCOTUS priors decided strictly before `2026-12-01` (screening out extension applications), including four granted OT2026 substantive interim applications (`26A560`, *Mullin v. Friends of the Ruidosa Church*; `26A512`, *Scanlan v. Coalition for Open Democracy*; `26A476`, *FCC v. Brown*; `26A428`, *Nelsen v. Pike*), all involving federal or state government officials and full-Court referral.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_analyze_citations`**:
   - **Input**: `Nken v. Holder, 556 U.S. 418 (2009); Hollingsworth v. Perry, 558 U.S. 183 (2010); In re Marriage of Funk, 2012 MT 14, 363 Mont. 352, 270 P.3d 39; Albinger v. Harris, 2002 MT 118, 310 Mont. 27, 48 P.3d 711; Gross v. Gross, 239 Mont. 480, 781 P.2d 284 (1989); Kulstad v. Maniaci, 2010 MT 248, 358 Mont. 230, 244 P.3d 722; Hennon v. Weber, 2025 MT 260, 425 Mont. 14, 579 P.3d 151.`
   - **Result**: Succeeded (`Job ID: 54e55d0f`); verified 16 of 16 unique citation strings against CourtListener clusters (`145884`, `1747`, `890243`, `886147`, etc.), confirming the exact case names and citations where `application.txt` had minor OCR errors (`"Wken"` -> *Nken*; `"unk"` -> *Funk*).

2. **`mcp_courtlistener_search`**:
   - **Input**: `type="o"`, `citation="266 F.3d 1155"`, `fields=["caseName", "citation", "court", "dateFiled", "cluster_id"]`
   - **Result**: Failed with upstream CourtListener `HTTP 504` gateway timeout.

3. **`mcp_courtlistener_analyze_citations`**:
   - **Input**: `Hart v. Massanari, 266 F.3d 1155 (9th Cir. 2001); Anastasoff v. United States, 223 F.3d 898 (8th Cir. 2000).`
   - **Result**: Succeeded (`Job ID: 32bae218`); verified 2 of 2 citations (`Cluster ID: 775090` for *Hart v. Massanari*; `Cluster ID: 770050` for *Anastasoff v. United States*).

## 3. Web Searches

- None attempted.
