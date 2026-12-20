# Retrieval Log (`scotus/73500214`, `evt-brief-sg-disposition`)

All lookups attempted beyond the provisioned case files under `data/cases/scotus/73500214/` and committed repository base-rate/schema files (`metrics/statpack.md`, `schemas/*.json`):

## 1. CLI Path & Corpus Lookups (`fedcourts`)

1. **Path resolution and query help:**
   - Command: `uv run fedcourts paths --court "scotus" --docket "73500214" --event "evt-brief-sg-disposition" --role predictor && uv run fedcourts query --help`
   - Result: Confirmed `case_id` (`scotus/73500214`), `event` path, and `fedcourts query` option flags.

2. **Companion dockets and citation check:**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-1004 && uv run fedcourts query --court scotus --docket-number 25-1313 && uv run fedcourts query --court scotus --docket-number 25-1350 && uv run fedcourts query --court scotus --citation "602 U.S. 205" && uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5`
   - Stderr / corpus transport: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result:
     - `--docket-number 25-1004` returned resolved row `scotus/73281044` (*Citizens Bank, N.A. v. John Conti*, originating court `ca1` No. 22-1770, filed `2026-02-23`, cert denied `2026-04-20`, `distribution_count: 2` through `2026-06-04` rehearing distribution, `last_live_polled: 2026-08-03`).
     - `--docket-number 25-1313`, `--docket-number 25-1350`, and `--citation "602 U.S. 205"` returned no resolved matching rows (open rows omitted by default without `--include-open`; `--citation` column sparse).

3. **Attempted party-filter query (CLI option error):**
   - Command: `uv run fedcourts query --court scotus --party "Bank of America" --limit 10 && uv run fedcourts query --court scotus --party "Flagstar" --limit 5`
   - Result: Failed with exit code `2` (`No such option: --party`); printed full `fedcourts query` flag list.

4. **Prior SCOTUS escrow-preemption dockets (*Cantero I*, *Flagstar I*, *Lusnak*):**
   - Command: `uv run fedcourts query --court scotus --docket-number 22-529 && uv run fedcourts query --court scotus --docket-number 22-349 && uv run fedcourts query --court scotus --docket-number 18-212`
   - Stderr / corpus transport:
     - `22-529`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — returned `scotus/68305311` (*Alex Cantero, et al. v. Bank of America, N.A.*, `cvsg_date: 2023-03-27`, `date_cert_granted: 2023-10-13`, `distribution_count: 4`, `disposition: granted`, `merits_decided: 2024-05-30`, `merits_judgment: vacated`).
     - `22-349`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — returned `scotus/72475676` (*Flagstar Bank, N.A. v. William Kivett, et al.*, `cvsg_date: 2023-03-27`, `date_cert_granted: 2024-06-10`, `distribution_count: 7`, `disposition: gvr`).
     - `18-212`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — returned `scotus/66648809` (*Bank of America, N.A. v. Donald M. Lusnak*, `date_cert_denied: 2018-11-19`, `distribution_count: 1`, `disposition: denied`).

5. **Recent 2020s SCOTUS cert grants prior check:**
   - Command: `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5`
   - Stderr / corpus transport: `ranged corpus reads: 0 GET(s), 0 byte(s)` (cached)
   - Result: Returned 5 recent OT2025/OT2026 SCOTUS granted petitions (`26-199`, `26-201`, `26-304`, `26-348`, `25-1236`), confirming recent distribution-count and grant conventions.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_read_document(opinion_id=11816667, chunk_index=[0, 1, 2, 3], chunk_size=8000)`**
   - Result: Retrieved chunks 0–3 (of 10, `total_chars = 74456`) of the Second Circuit majority opinion below on remand, *Cantero v. Bank of America, N.A.*, 158 F.4th 205 (2d Cir. May 5, 2026) (Menashi, J.), filling in text omitted by the pipeline cap in `record/documents/appendix.txt`.
2. **`mcp_courtlistener_read_document(opinion_id=11816667, chunk_index=[4, 5, 6, 7, 8, 9], chunk_size=8000)`**
   - Result: Retrieved chunks 4–9 (of 10) of *Cantero v. Bank of America, N.A.*, 158 F.4th 205 (2d Cir. 2026), covering the Second Circuit's comparative `Barnett Bank` analysis, treatment of RESPA/TILA and the OCC's December 2025 proposed determination, and explicit disagreement with the First Circuit's decision in *Conti*.
3. **`mcp_courtlistener_read_document(opinion_id=11810684, chunk_index=[0], chunk_size=6000)`**
   - Result: Retrieved chunk 0 (of 21, `total_chars = 123973`) of *Conti v. Citizens Bank, N.A.*, 157 F.4th 10 (1st Cir. 2025) (Aframe, J.), confirming the First Circuit's Rule 12(b)(6) vacatur and no-preemption holding on Rhode Island's interest-on-escrow statute (at issue in companion No. 25-1004).
4. **`mcp_courtlistener_read_document(opinion_id=11839502, chunk_index=[0], chunk_size=6000)`**
   - Result: Retrieved chunk 0 (of 9, `total_chars = 53433`) of *Kivett v. Flagstar Bank, FSB*, 154 F.4th 640 (9th Cir. 2025) (Bybee, J.), confirming that the Ninth Circuit panel rested on *Miller v. Gammie* (335 F.3d 889) to adhere to *Lusnak* (883 F.3d 1185) without conducting an independent *Cantero I* preemption analysis (at issue in companion No. 25-1350).

## 3. Web Search (`websearch` MCP)

1. **`mcp_websearch_web_search(query=""Solicitor General" CVSG recommends grant Supreme Court follow rate percentage empirical", max_results=5)`**
   - Result: Returned 5 general academic/empirical articles on historical Supreme Court CVSG follow rates (including Lawfare summary of OT1998–OT2004 and OT2005–OT2013 data and Thompson & Wachtell 2009, 16 Geo. Mason L. Rev. 237), reporting overall Court agreement rates of roughly 68%–80% with straight SG CVSG recommendations. No searches were run for this case's own disposition, subsequent history, or third-party forecasts.
