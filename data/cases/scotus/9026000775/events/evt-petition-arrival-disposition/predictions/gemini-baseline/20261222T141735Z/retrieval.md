# Retrieval Log — `scotus/9026000775` (`evt-petition-arrival-disposition`)

Mode: `forward` (`DECIDED_BEFORE` unset; no post-cutoff outcome exists as the petition was docketed December 21, 2026, with response due January 20, 2027). No open-web searches (`websearch`) were executed. All `fedcourts query` and `courtlistener` MCP calls executed during this run are logged below in chronological order.

1. **Query**: `uv run fedcourts query --court scotus --docket-number 26A482 --limit 5`
   - **Source**: `fedcourts query` (`ranged corpus reads: 21 GET(s), 5505024 byte(s)`)
   - **Returned**: 1 row — `scotus/9526000482` (*Joshua Lee Close, et al. v. City of Bellevue, Iowa, et al.*, No. 26A482, `application_kind: "extension"`, filed and granted `2026-10-09`, `originating_court: "ca8"`, `originating_docket_number: "25-1287"`, counsel of record Andrew Timothy Tutt).
   - **How it informed the prediction**: Confirmed that linked docket `26A482` on the `2026-12-22.json` snapshot was purely a routine 60-day time-extension application granted by Circuit Justice Kavanaugh, carrying no substantive interim-relief signal.

2. **Query**: `uv run fedcourts query --court scotus --judge Stras --limit 10`
   - **Source**: `fedcourts query` (`ranged corpus reads: 749 GET(s), 196214784 byte(s)`)
   - **Returned**: 0 rows (SCOTUS certiorari rows in `corpus.db` do not populate the `judges` array with originating circuit panel judges).
   - **How it informed the prediction**: Did not directly shift probabilities; relied instead on the `ca8` originating-court base rates in `metrics/statpack.md` (`n = 2,203` resolved: `denied 95.4%`, `dismissed 2.0%`, `gvr 1.6%`, `granted 1.0%`).

3. **Query**: `uv run fedcourts query --court scotus --case-name "Kotek" --limit 10`
   - **Source**: `fedcourts query` (CLI validation error before reading corpus: `--case-name is served over the rows carrying a merits judgment only; add --merits-judgment any`).
   - **Returned**: Error / 0 rows.
   - **How it informed the prediction**: Prompted switching to CourtListener opinion search to inspect *Wyatt B. v. Kotek* directly.

4. **Query**: `mcp_courtlistener_search(type="o", case_name="Wyatt B. v. Kotek", fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "absolute_url"], num_results=5)`
   - **Source**: `courtlistener` MCP (`query_id: "8dccdcc9"`)
   - **Returned**: 1 result — *Wyatt B. v. Kotek*, `146 F.4th 1267` (9th Cir. Aug. 12, 2025), No. 24-4689, cluster `10652301`.
   - **How it informed the prediction**: Verified the vintage and posture of the Ninth Circuit decision cited at Pet. 14 as petitioners' primary circuit-tension authority on Question 2, confirming it addresses foster children in the State's *legal* custody rather than non-custodial protective-order beneficiaries.

5. **Query**: `mcp_courtlistener_search(type="o", case_name="Mormann v. City of Manchester", fields=["caseName", "court", "dateFiled", "citation", "docketNumber", "cluster_id", "absolute_url"], num_results=5)`
   - **Source**: `courtlistener` MCP (`query_id: "9bfb60be"`)
   - **Returned**: 1 result — *Sandra K. Mormann, et al. v. City of Manchester, Iowa and James Louis Wessels*, `27 N.W.3d 820` (Iowa Nov. 21, 2025), No. 24-0828, cluster `10740259`.
   - **How it informed the prediction**: Confirmed that *Mormann* was decided November 21, 2025—two days after Eighth Circuit submission (`2025-11-19`) and seven months *before* the panel decision (`2026-06-24`)—so it is not an unaddressed post-decision state-law development warranting a GVR.

6. **Query**: `mcp_courtlistener_search(type="o", court="scotus", q='"DeShaney" OR "Castle Rock"', filed_after="2020-01-01", fields=["caseName", "dateFiled", "citation", "docketNumber", "cluster_id", "judge", "status"], num_results=15)`
   - **Source**: `courtlistener` MCP (`query_id: "b10fe35b"`)
   - **Returned**: 7 cluster entries across 3 Supreme Court merits decisions: *United States v. Texas*, `599 U.S. 670` (2023) (Kavanaugh, J., cluster `9409091`); *Gonzalez v. Trevino*, `602 U.S. 653` (2024) (per curiam, cluster `9598786`); and *Department of State v. Muñoz*, `602 U.S. 899` (2024) (Barrett, J., cluster `9679361`). Zero dissents or statements respecting denial of certiorari appeared.
   - **How it informed the prediction**: Strongly supported low `disposition` (`0.012`) and low `dissent-from-denial` (`0.012`) probabilities by confirming that no current Justice has written separately at the cert stage urging reconsideration of *DeShaney* or *Castle Rock*, while recent Court majorities have cited *Castle Rock* approvingly.

7. **Query**: `mcp_courtlistener_call_endpoint(endpoint_id="opinions", query={"cluster": 10740259, "fields": ["id", "type", "author_str"]}, num_results=5)` followed by `mcp_courtlistener_search_document(opinion_id=11924912, query="670.4", snippet_size=400)`
   - **Source**: `courtlistener` MCP (`query_id: "f5965360"`, opinion `11924912` by Waterman, J.)
   - **Returned**: 20 matching excerpts in *Mormann v. City of Manchester*, `27 N.W.3d 820` (Iowa 2025), showing *Mormann* involved common-law assault-and-battery claims from an affirmative police pursuit collision where Iowa Code § 321.231(5)'s reckless-driving standard pierced emergency-response immunity under Iowa Code § 670.4(1)(k).
   - **How it informed the prediction**: Verified that Judge Stras's panel opinion (App. 9a) accurately read and distinguished *Mormann*, undermining petitioners' argument for a *McKesson v. Doe* summary vacatur/certification remand on Question 1.

8. **Query**: `mcp_courtlistener_call_endpoint(endpoint_id="opinions", query={"cluster": 9679361, "fields": ["id", "type", "author_str"]}, num_results=5)` followed by `mcp_courtlistener_search_document(opinion_id=11547757, query="Castle Rock", snippet_size=400)`
   - **Source**: `courtlistener` MCP (`query_id: "f29c30c6"`, opinion `11547757` by Barrett, J.)
   - **Returned**: 4 matching excerpts in *Department of State v. Muñoz*, `602 U.S. 899, 916–17` (`144 S. Ct. at 1826`) (2024), quoting *Castle Rock v. Gonzales*, `545 U.S. 748, 767` (2005), for the principle that the Constitution does not ordinarily prevent the government from taking actions (or omissions) directed at third parties that indirectly or incidentally burden a citizen's interests.
   - **How it informed the prediction**: Confirmed that the current six-Justice majority actively relies on *Castle Rock*'s Part II-B/C anti-entitlement reasoning, reinforcing our view that the Court will not grant plenary review to narrow *Castle Rock* or expand *DeShaney*.

9. **Query**: `uv run fedcourts query --court scotus --disposition granted --include-open --limit 50`
   - **Source**: `fedcourts query` (`ranged corpus reads: 24 GET(s), 6291456 byte(s)`)
   - **Returned**: 50 open granted Supreme Court dockets on the OT2026 docket.
   - **How it informed the prediction**: Screened the active OT2026 merits docket for any pending case that could trigger a hold-and-GVR on *Close v. City of Bellevue*.

10. **Query**: `uv run fedcourts query --court scotus --docket-number 25-238 --include-open --limit 2` and `uv run fedcourts query --court scotus --docket-number 25-965 --include-open --limit 2`
    - **Source**: `fedcourts query` (`ranged corpus reads: 21 GET(s), 5505024 byte(s)` and `ranged corpus reads: 0 GET(s), 0 byte(s)`)
    - **Returned**: Full metadata rows for `scotus/73275179` (`25-238`, *Christopher Khaya, et al. v. Cook County, Illinois, et al.*, Second Amendment challenge) and `scotus/73281006` (`25-965`, *Daniel Grand v. City of University Heights, Ohio, et al.*, religious land-use / RLUIPA dispute).
    - **How it informed the prediction**: Confirmed that neither municipal-respondent merits case pending on the OT2026 docket involves Fourteenth Amendment *DeShaney*/*Castle Rock* duties or state-law certification, ruling out a pending hold-and-GVR anchor and informing `summary-disposition-route = 0.38`.
