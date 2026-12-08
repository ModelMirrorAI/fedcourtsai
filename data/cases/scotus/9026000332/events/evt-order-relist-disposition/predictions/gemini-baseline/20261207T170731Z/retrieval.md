# Retrieval Log

All lookups attempted beyond the provisioned inputs (`record/` and `metrics/statpack.md`), in execution order:

## 1. `fedcourts` Corpus CLI Lookups

1. `uv run fedcourts query --court scotus --party "Oklahoma" --limit 10`
   - **Stderr / corpus reads:** CLI usage error (`No such option: --party`); 0 corpus reads.
   - **Result:** Printed `fedcourts query` flag specification showing `--docket-number` as the structured filter for companion/prior dockets.

2. `uv run fedcourts query --court scotus --docket-number 25-1325 --include-open`
   - **Stderr / corpus reads:** `ranged corpus reads: 21 GET(s), 5505024 byte(s)` (combined stderr across the chained shell invocation with `24-489`, `24-433`, and `24-429` below).
   - **Result:** Returned `scotus/73500226`, *Oklahoma v. United States*, docket `25-1325` (from CA6 `22-5487`, filed `2026-05-29`), open (`disposition: null`), `distributed_for_conference: "2026-12-04"`, `distribution_count: 2` — confirming the parallel Sixth Circuit HISA petition is moving on the exact same December 4 / December 11, 2026 conference schedule as the five Fifth Circuit petitions.

3. `uv run fedcourts query --court scotus --docket-number 24-489 --include-open`
   - **Stderr / corpus reads:** Included in the chained invocation above (`0 GET(s), 0 byte(s)` on individual re-read below).
   - **Result:** Returned Gulf Coast Racing's prior OT2024 petition from CA5 `23-10520` (*Gulf Coast Racing, L.L.C., et al. v. Horseracing Integrity and Safety Authority, Inc., et al.*), `disposition: "gvr"`, `date_cert_granted: "2025-06-30"`, `distribution_count: 3`.

4. `uv run fedcourts query --court scotus --docket-number 24-433 --include-open`
   - **Stderr / corpus reads:** `0 GET(s), 0 byte(s)` (cached from ranged shard above).
   - **Result:** Returned HISA's prior OT2024 petition (*Horseracing Integrity and Safety Authority, Inc., et al. v. National Horsemen's Benevolent and Protective Ass'n, et al.*), `disposition: "gvr"`, `date_cert_granted: "2025-06-30"`, `distribution_count: 3`.

5. `uv run fedcourts query --court scotus --docket-number 24-429 --include-open`
   - **Stderr / corpus reads:** `0 GET(s), 0 byte(s)` (cached from ranged shard above).
   - **Result:** Returned FTC's prior OT2024 petition (*Federal Trade Commission, et al. v. National Horsemen's Benevolent and Protective Ass'n, et al.*), `disposition: "gvr"`, `date_cert_granted: "2025-06-30"`, `distribution_count: 3`.

6. `uv run fedcourts query --court scotus --docket-number 24-465 --include-open` and `uv run fedcourts query --court scotus --docket-number 24-472 --include-open`
   - **Stderr / corpus reads:** `ranged corpus reads: 0 GET(s), 0 byte(s)` on each.
   - **Result:** Returned Texas's (`24-465`) and NHBPA's (`24-472`) prior OT2024 cross-petitions from CA5 `23-10520`; both resolved as `disposition: "gvr"` on `2025-06-30` with `distribution_count: 3` (`distributed_for_conference: "2025-06-26"`).

7. `uv run fedcourts query --court scotus --docket-number 24-86 --include-open`
   - **Stderr / corpus reads:** `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - **Result:** Returned an unrelated OT2024 docket (*Career Counseling, Inc. v. Amerifactors Financial Group, LLC*, denied `2025-06-30`); disregarded.

*(Note: `24-489`, `24-433`, and `24-429` were re-invoked once with a Python field projection to inspect their exact `disposition`, `date_cert_granted`, and `distribution_count` fields without terminal truncation; each printed `ranged corpus reads: 0 GET(s), 0 byte(s)`.)*

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", court="ca8", case_name="Walmsley v. FTC", fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id"], num_results=5)`
   - **Result:** 1 opinion match — *Bill Walmsley v. FTC*, `117 F.4th 1032` (8th Cir. Sept. 20, 2024), docket `23-2687`, `cluster_id: 10122738` (no post-remand Eighth Circuit decision published).

2. `mcp_courtlistener_search(type="o", court="ca8", docket_number="23-2687", fields=["caseName", "dateFiled", "docketNumber", "status"], num_results=5)`
   - **Result:** Confirmed the same single published opinion (`2024-09-20`), verifying that the Eighth Circuit had not issued a post-GVR remand opinion altering the Fifth-versus-Sixth Circuit split posture.

## 3. Web Searches

None attempted.
