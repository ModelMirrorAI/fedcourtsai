# Evaluator Retrieval Log

## Prediction-Time Statpack Reconstruction (`fedcourts statpack-at`)

- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000446/record/blinded/codex-baseline/ --ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/codex-baseline`
  - Resolved `build_sha = 7381fa229bc85fd781d39132a57a3dcd9025e07a` (`digest = sha256:ee2644959f1b1c8b09295bb1139e97ba360028d975e5741c04ade0e4edff8469`, shared by all three candidates on `run_id = 20261115T141636Z`). Verified each candidate's cited statpack figures against that reconstructed `statpack.md`.

## Local Corpus CLI (`fedcourts query` / `open-events`)

- None executed (`used_corpus_query = false`; `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts paths --court scotus --docket 9026000446 --event evt-petition-disposition --role evaluator` used only for path verification).

## CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="d", case_name="Tarquinii", fields=["caseName", "court_id", "dateFiled", "docketNumber", "docket_id", "assignedTo"])`
   - Returned 4 dockets, confirming `TARQUINII v. HARKER`, No. `1:21-cv-01567` (`dcd`, `docket_id = 59974570`), assigned solely to Judge Rudolph Contreras, and `Jawan Tarquinii v. Hung Cao`, No. `24-5243` (`cadc`, `docket_id = 69302646`).
2. `mcp_courtlistener_search(type="o", case_name="Tarquinii", fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions"])`
   - Returned 3 D.D.C. opinion clusters in `Tarquinii v. Harker` (including the September 26, 2024 summary-judgment opinion, `cluster_id = 10125197`, `author_id = 710` [Judge Rudolph Contreras]).
3. `mcp_courtlistener_search(type="o", citation="100 F.4th 257", fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id", "opinions"])`
   - Verified *Jennifer Seed v. EPA*, 100 F.4th 257 (D.C. Cir. May 7, 2024) (`cluster_id = 9499968`) (initial parallel batch attempt returned transient `fetch failed`, succeeded on retry).
4. `mcp_courtlistener_search_document(opinion_id=[9954482, 10588458], query="motivating")`
   - Checked *Bart v. Golub Corp.* (`9954482`) and *McCreight v. Auburn Bank* (`10588458`); text unavailable on that endpoint at evaluation time ("No text is available for this document.").
5. `mcp_courtlistener_search(type="r", court="dcd", docket_number="1:19-cv-02058", fields=["caseName", "docketNumber", "docket_id", "assignedTo", "dateFiled"])`
   - Verified that `1:19-cv-02058` (queried in `gemini-baseline`'s `retrieval_log.json`) is an unrelated case, *SIMMONS v. U.S. DEPARTMENT OF STATE* (`docket_id = 15904461`).
6. `mcp_courtlistener_get_endpoint_item(endpoint_id="dockets", item_id=69302646, fields=["id", "case_name", "docket_number", "date_filed", "date_argued", "date_terminated", "assigned_to_str", "panel_str"])`
   - Verified D.C. Circuit docket `24-5243` (*Jawan Tarquinii v. Hung Cao*): `panel_str = "CTLP, RLW, GGK"`, `date_argued = "2026-04-06"`, `date_terminated = "2026-06-02"`.
7. `mcp_courtlistener_get_endpoint_item(endpoint_id="dockets", item_id=15904461, fields=["id", "case_name", "docket_number", "assigned_to_str"])` and `mcp_courtlistener_search(type="o", case_name="Simmons v. U.S. Department of State", fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id"])`
   - Confirmed *Simmons v. U.S. Department of State* (`cluster_id = 10360610`, filed `2025-03-20` in `dcd`) is distinct from *Tarquinii*.
8. `mcp_courtlistener_search(type="o", citation="42 F.4th 638", fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id"])`
   - Verified *Alice Huff v. Pete Buttigieg*, 42 F.4th 638 (7th Cir. July 28, 2022) (`cluster_id = 7454027`) (succeeded after initial batch `fetch failed`).
9. `mcp_courtlistener_search(type="o", citation="992 F.3d 1193", fields=["caseName", "citation", "court_id", "dateFiled", "cluster_id"])`
   - Verified *Noris Babb v. Secretary, Department of Veterans Affairs*, 992 F.3d 1193 (11th Cir. Apr. 1, 2021) (`cluster_id = 4870011`).
10. `mcp_courtlistener_search(type="o", citation="679 F.3d 840", ...)`
    - Initial 5-way parallel batch attempt returned transient `fetch failed`; *Ponce v. Billington*, 679 F.3d 840, 845 (D.C. Cir. 2012), was verified directly in the reproduced D.C. Circuit judgment at Pet. App. 3a–4a.

## Web Searches

- None executed.
