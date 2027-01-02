# Retrieval Log

Cell mode: `forward` (`record/context.json`: `mode: "forward"`, `cutoff: "2027-01-01"`).

## 1. Corpus CLI Lookups (`fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000815" --event "evt-petition-arrival-disposition" --role predictor` and `uv run fedcourts query --help`
   - Resolved predictor case/event paths (`case_id: scotus/9026000815`) and printed CLI flags for `fedcourts query`.
2. `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Stderr: `ranged corpus reads: 8 GET(s), 1900544 byte(s)`
   - Returned 10 recent 2020s resolved SCOTUS priors (primarily late-2026 emergency applications and denials such as `26A859` *Gupta v. Walt Disney Co.* and `26A886` *Fang v. Ma*, confirming recent `sal-v10` metadata fields).
3. `uv run fedcourts query --court scotus --docket-number 22-1188`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Returned `scotus/72475373` (*Douglas K. Smith v. Eric Terry*, No. `22-1188`, originating from CA5 No. `22-50764`), filed `2023-06-08`, distributed once (`distributed_for_conference: "2023-09-26"`, `distribution_count: 1`, `cvsg_date: null`), and denied certiorari on `2023-10-02` (`salience_score: 0.0337`, represented by counsel of record Steven H. Jesser for petitioner and Misty Ann Segura for respondent Eric Terry, Trustee).
4. `uv run fedcourts query --court scotus --party "Douglas K. Smith" --limit 10`
   - Failed option attempt (`No such option: --party`); CLI help output confirmed `fedcourts query` filters by `--docket-number`, `--case-name` (with `--merits-judgment`), `--judge`, `--topic`, `--disposition`, and `--era`, rather than `--party`.
5. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 5`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Returned 5 resolved 2020s SCOTUS denial rows from warm cache.

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search` (`type="o"`, `case_name="Smith v. Terry"`, `num_results=15`, `fields=["caseName", "court_id", "dateFiled", "docketNumber", "citation", "cluster_id", "opinions", "status"]`)
   - Returned 212 matches across courts, identifying Petitioner's prior Supreme Court certiorari denial in *Douglas K. Smith v. Eric Terry*, `144 S. Ct. 95` (No. `22-1188`, Oct. 2, 2023).
2. `mcp_courtlistener_search` (`type="d"`, `court="txwd"`, `docket_number="5:25-cv-00101"`, `num_results=5`, `fields=["caseName", "docketNumber", "docket_id", "dateFiled", "dateTerminated", "cause", "natureOfSuit"]`)
   - Returned 1 match: W.D. Tex. docket *Smith v. Terry*, No. `5:25-cv-00101` (`docket_id=69589776`, filed `2025-01-29`; with a field-name warning that RECAP search uses `suitNature` rather than `natureOfSuit`).
3. `mcp_courtlistener_search` (`type="o"`, `court="ca5"`, `case_name="Sun Coast Resources v. Conrad"`, `num_results=5`, `fields=["caseName", "citation", "dateFiled", "cluster_id", "opinions"]`)
   - Returned 2 matches: *Sun Coast Resources, Inc. v. Roy Conrad*, `958 F.3d 396` (`cluster_id=4752377`, `opinion_id=11588711`, May 7, 2020) and `956 F.3d 335` (`cluster_id=4745962`, `opinion_id=11584063`, Apr. 16, 2020).
4. `mcp_courtlistener_search` (`type="o"`, `court=["scotus", "ca5", "txwd"]`, `q=""Douglas K. Smith" "Eric Terry""`, `num_results=20`, `fields=["caseName", "court_id", "dateFiled", "docketNumber", "citation", "cluster_id", "opinions", "status"]`)
   - Returned 1 published opinion: *In re Salubrio, LLC v. Eric Terry*, `667 F. Supp. 3d 390` (W.D. Tex. Mar. 31, 2023) (`cluster_id=11079469`, `opinion_id=11561366`), arising out of Bankruptcy Case No. `20-05078-RBK` and Adversary Proceeding No. `20-05067-RBK`.
5. `mcp_courtlistener_call_endpoint` (`endpoint_id="docket-entries"`, `num_results=25`, `query={"docket": 69589776, "fields": ["entry_number", "date_filed", "description"]}`)
   - Returned 20 docket entry rows (`2025-01-30` to `2026-03-27`, entries 1–19) on W.D. Tex. No. `5:25-cv-00101` (entry-level descriptions blank in RECAP).
6. `mcp_courtlistener_read_document` (`opinion_id=11588711`)
   - Read full text (`8,552` chars) of *Sun Coast Resources, Inc. v. Conrad*, `958 F.3d 396` (5th Cir. 2020) (Ho, J.), cited in `decision-below.txt` regarding frivolous appeals under Fed. R. App. P. 38.
7. `mcp_courtlistener_call_endpoint` (`endpoint_id="recap-documents"`, `num_results=25`, `query={"docket_entry__docket": 69589776, "fields": ["id", "document_number", "description", "is_available", "page_count"]}`)
   - Returned document titles on W.D. Tex. No. `5:25-cv-00101` (briefing in Mar.–May 2025; Order #14 on `2025-12-02`; terminating Order #16 on `2026-03-05`; Notice of Appeal #17 on `2026-03-26`; no PDFs hosted in RECAP, `is_available: false`).
8. `mcp_courtlistener_search` (`type="o"`, `court="ca5"`, `q=""Salubrio" "Douglas""`, `num_results=10`, `fields=["caseName", "dateFiled", "docketNumber", "cluster_id", "opinions"]`)
   - Returned `0` results because unpublished opinions were not enabled in the default status filter.
9. `mcp_courtlistener_search` (`type="o"`, `court="ca5"`, `docket_number="26-50148"`, `stat_Published=true`, `stat_Unpublished=true`, `num_results=5`, `fields=["caseName", "dateFiled", "docketNumber", "cluster_id", "opinions"]`)
   - Returned 1 match: *Smith v. Terry* (*In re Salubrio, L.L.C.*), No. `26-50148` (`cluster_id=10960640`, `opinion_id=11428245`, filed `2026-08-27`).
10. `mcp_courtlistener_search` (`type="o"`, `court="ca5"`, `docket_number="23-50288"`, `stat_Published=true`, `stat_Unpublished=true`, `num_results=5`, `fields=["caseName", "dateFiled", "docketNumber", "cluster_id", "opinions"]`)
    - Returned 1 match: *Smith v. Terry* (*In re Salubrio, L.L.C.*), No. `23-50288` (`cluster_id=9497036`, `opinion_id=9963649`, filed `2024-04-25`).
11. `mcp_courtlistener_read_document` (`opinion_id=11428245`)
    - Read full text (`11,328` chars) of *Smith v. Terry* (*In re Salubrio, L.L.C.*), No. `26-50148`, `2026 WL 2533369` (5th Cir. Aug. 27, 2026) (per curiam, unpublished), cited in `decision-below.txt`, affirming denial of Smith's motion to set aside bankruptcy orders and deeming the appeal procedurally improper and frivolous.
12. `mcp_courtlistener_read_document` (`opinion_id=9963649`)
    - Read full text (`12,305` chars) of *Smith v. Terry* (*In re Salubrio, L.L.C.*), No. `23-50288`, `2024 WL 1795773` (5th Cir. Apr. 25, 2024) (per curiam, unpublished), cited in `decision-below.txt`, affirming dismissal of Smith's challenge to Chapter 7 Trustee Eric Terry's liquidation of medical accounts receivable in *In re Salubrio, L.L.C.*
13. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `case_name="Douglas K. Smith"`, `stat_Published=true`, `stat_Unpublished=true`, `num_results=15`, `fields=["caseName", "dateFiled", "docketNumber", "citation", "cluster_id"]`)
    - Returned 1 match: *Douglas K. Smith v. Eric Terry*, `144 S. Ct. 95` (No. `22-1188`, Oct. 2, 2023), confirming no other resolved Supreme Court orders exist for this petitioner.

## 3. Web Search and Direct Docket Check (`forward` mode)

1. `mcp_websearch_web_search` (`query=""Douglas K. Smith" "Eric Terry" site:supremecourt.gov"`, `max_results=5`)
   - Returned Supreme Court Press word-count and service certificates filed June 5, 2023 in Smith's earlier represented cert petition, No. `22-1188`.
2. `web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-815.html`)
   - Checked whether an electronic petition PDF link had been posted on the live Supreme Court docket page since docketing on December 31, 2026. Confirmed the live page matches `record/snapshots/2027-01-01.json` (single Dec. 22, 2026 petition entry, response due Feb. 1, 2027, petitioner self-represented, no respondent counsel listed, and no PDF link posted for the petition; personal contact details displayed on the live docket page were disregarded and withheld).
