# Retrieval Log

Mode: `forward` (`snapshot_date: 2026-12-21`, `cutoff: null`, `decided_before: null`). No search was conducted for this case's own Supreme Court disposition or third-party forecasts.

## Corpus CLI (`uv run fedcourts`)

1. `uv run fedcourts paths --court scotus --docket 9026000583 --event evt-petition-disposition --role predictor` and `uv run fedcourts query --help`
   - Transfer line: none (path/help inspection).
   - Result: Confirmed case/event paths and structured `fedcourts query` flag vocabulary.

2. `uv run fedcourts query --court scotus --era modern --disposition denied --limit 5` (first command in a chained shell invocation; exited with usage error before subsequent chained commands ran)
   - Transfer line: none (rejected locally with `Unknown era 'modern'; an era is one decade token`).
   - Result: Usage message listing valid decade tokens (`2020s`, etc.). Re-issued immediately with `--era 2020s`.

3. Chained shell invocation of three `fedcourts query` lookups:
   - `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
     - Transfer line: `ranged corpus reads: 8 GET(s), 2097152 byte(s)`
     - Result: Returned recent 2020s SCOTUS `denied` rows (substantive *pro se* applications `26A857`, `26A861`, etc.).
   - `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
     - Transfer line: ran in the same compound shell output (re-verified cleanly in call #6 below with `ranged corpus reads: 0 GET(s), 0 byte(s)` from warm cache).
     - Result: Returned recent 2020s SCOTUS `gvr` petitions.
   - `uv run fedcourts query --court scotus --citation "503 U.S. 131" --limit 5`
     - Transfer line: ran in the same compound shell output (warm local corpus service cache).
     - Result: Checked corpus parallel-citation lookup for *Willy v. Coastal Corp.*, 503 U.S. 131 (1992).

4. `uv run fedcourts query --court scotus --era 2020s --judge Newsom --judge Brasher --judge Tjoflat --limit 10`
   - Transfer line: `ranged corpus reads: 747 GET(s), 195821568 byte(s)`
   - Result: Returned 0 rows (as documented in `predict.md`, live-channel SCOTUS rows carry no lower-court panel judge names in `judges`).

5. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 5`
   - Transfer line: `ranged corpus reads: 2 GET(s), 524288 byte(s)`
   - Result: Returned 5 recent OT2026 cert grants (`26-96`, `26-109`, `26-142`, `26-452`, `26-199`), illustrating the represented/government/amici/relist profile of granted OT2026 petitions.

6. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 3`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 3 recent OT2026 GVRs (`26-116` *Allen v. Caster* from `ca11` with `distribution_count: 5`; `26-5378` *Anthony v. United States*; `26-5401` *Hackney v. United States*).

## CourtListener MCP (`mcp_courtlistener_*`)

1. `mcp_courtlistener_search(type="o", court="ca11", case_name="Hyde v. Irish", num_results=5)`
   - Result: 1 match — *R. Reginald Hyde, II v. George Irish*, 962 F.3d 1306 (11th Cir. June 17, 2020) (`cluster_id: 4761575`, `opinion_id: 11687211`).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Willy v. Coastal Corp.", num_results=5)`
   - Result: 4 matches, including *Willy v. Coastal Corp.*, 503 U.S. 131 (March 3, 1992) (`cluster_id: 112700`, `opinion_id: 112700`).
3. `mcp_courtlistener_search(type="o", court="ca11", case_name="University of South Alabama v. American Tobacco", num_results=5)`
   - Result: 1 match — *University of South Alabama v. American Tobacco Co.*, 168 F.3d 405 (11th Cir. Feb. 22, 1999) (`cluster_id: 73457`, `opinion_id: 73457`).
4. `mcp_courtlistener_read_document(opinion_id=11687211, chunk_index=0, chunk_size=8000)`
   - Result: Read opening chunk of *Hyde v. Irish*, 962 F.3d 1306 (11th Cir. 2020) (Thapar, J.), holding that a district court retains power to grant or deny inherent-authority and § 1927 sanctions when it lacks subject-matter jurisdiction over the underlying case.
5. `mcp_courtlistener_read_document(opinion_id=112700, chunk_index=0, chunk_size=8000)`
   - Result: Read opening chunk of *Willy v. Coastal Corp.*, 503 U.S. 131 (1992) (Rehnquist, C.J.), holding that a federal district court may impose Rule 11 sanctions even when later determined to lack subject-matter jurisdiction.
6. `mcp_courtlistener_search(type="o", court="ca11", case_name="Ahmed Shaikh", num_results=10)`
   - Result: 1 published opinion match — the decision below (*Ahmed Shaikh v. Fox News Network, LLC*, No. 25-12004, `cluster_id: 10870293`, filed `2026-06-04`).
7. `mcp_courtlistener_read_document(opinion_id=11687211, chunk_index=1, chunk_size=8000)`
   - Result: Read second chunk of *Hyde v. Irish*, 962 F.3d at 1309–10, confirming that Eleventh Circuit precedent already explicitly adopts *Willy* and aligns with sister circuits on collateral sanctions jurisdiction.
8. `mcp_courtlistener_search(type="o", court="ca6", case_name="Luis v. Zang", num_results=3)`
   - Result: 1 match — *Javier Luis v. Joseph Zang*, 833 F.3d 619 (6th Cir. Aug. 16, 2016) (`cluster_id: 4248169`, `opinion_id: 9835539`), confirming that *Luis* addressed Rule 12(b)(6) ECPA pleading of real-time spyware ("WebWatcher") in a domestic dispute rather than *Bell v. Hood* jurisdictional insubstantiality.

## Web Search

None attempted.
