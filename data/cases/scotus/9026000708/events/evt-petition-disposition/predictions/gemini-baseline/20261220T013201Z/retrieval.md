# Retrieval Log & Transfer Notes — *Tavaris Banks v. United States* (No. 26-708)

Cell mode: **`forward`** (`snapshot_date: 2026-12-20`, `cutoff: null`, `decided_before: null`). No outcome exists yet (distributed December 16, 2026 for the January 8, 2027 conference), and no third-party or project forecasts of `26-708` were queried or encountered.

## 1. Corpus Queries (`fedcourts query`)

Every `fedcourts query` invocation and its exact stderr `ranged corpus reads` transfer line:

1. `uv run fedcourts query --court scotus --docket-number 25-6623`
   - `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Retrieved `scotus/73282277` (*Hamed Kian v. Florida*, No. 25-6623, `date_cert_granted: 2026-06-15`, pending OT2026 merits case cited by Petitioner for an alternative hold/GVR).
2. `uv run fedcourts query --court scotus --citation "144 S. Ct. 1003"`
   - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Returned 0 rows (CLI note indicated `citations` stores a case's own parallel cites on 195 SCOTUS rows; switched to `--docket-number` after identifying `23-437` via CourtListener).
3. `uv run fedcourts query --court scotus --docket-number 23-437`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Retrieved `scotus/72480012` (*Anthony A. Anderson v. United States*, No. 23-437, originating from CAAF `22-0193`, `disposition: denied` on `2024-02-20`, `distribution_count: 1`, `has_opinion: false`).
4. `uv run fedcourts query --court scotus --docket-number 26-131`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Retrieved `scotus/9026000131` (*Jonatan O. RosarioMartinez v. United States*, No. 26-131, originating from CAAF `25-0102`, filed `2026-07-29`, `disposition: denied` on `2026-10-05`, `distribution_count: 1`, `response_requested: null`, `has_opinion: false`).
5. `uv run fedcourts query --court scotus --docket-number 26-574`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Retrieved `scotus/9026000574` (*Brock T. Anderson v. United States*, No. 26-574, originating from CAAF `26-0259`, counsel of record `John Michael Fredericks`, filed `2026-10-30`, `disposition: denied` on `2026-12-07`, `distribution_count: 1`, `response_requested: null`, `has_opinion: false`).
6. `uv run fedcourts query --court scotus --docket-number 25-1182`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Retrieved `scotus/73281665` (*Anton Soloshenko v. United States*, No. 25-1182, originating from CAAF `25-0273`, `disposition: denied` on `2026-05-18`, `distribution_count: 1`, `has_opinion: false`).
7. `uv run fedcourts query --court scotus --docket-number 25-979`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Retrieved `scotus/73281027` (*Richard L. Livingston v. Douglas Curtis*, No. 25-979, originating from CA10 `24-3128`, `disposition: denied` on `2026-03-30`, `distribution_count: 1`, `has_opinion: false`).
8. `uv run fedcourts query --court scotus --docket-number 23-242`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Retrieved `scotus/72479801` (*Jonathan M. Martinez v. United States*, No. 23-242, originating from CAAF `22-0165`, `disposition: denied` on `2024-02-20`, `distribution_count: 2`, `has_opinion: false`).
9. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 5`
   - `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Sampled 5 recent December 2026 SCOTUS denials (`26A857`, `26A861`, `26A458`, `25-1360`, `26-8`), confirming live corpus ingestion through December 18, 2026.

## 2. CourtListener MCP Retrieval (`courtlistener`)

1. `search(type="o", court="scotus", case_name="Anderson v. United States", filed_after="2023-10-01", filed_before="2024-07-01")`
   - Located *Anthony A. Anderson v. United States*, No. 23-437, 144 S. Ct. 1003 (`cluster_id: 11438810`, `dateFiled: 2024-02-20`), confirming a summary denial order with no separate writings.
2. `search(type="o", court="armfor", q='"Ramos" "unanimous" "Anderson"')`
   - Located *United States v. Anderson*, 83 M.J. 291 (`cluster_id: 9410650`, `dateFiled: 2023-06-29`, No. 22-0193/AF) and *United States v. Cunningham*, 83 M.J. 367 (`cluster_id: 9415049`).
3. `search(type="o", court="scotus", filed_after="2026-06-15", q='"Court of Appeals for the Armed Forces"')`
   - First call hit a transient HTTP 429 rate-limit response; retried successfully and returned 1 result (*Trump v. Cook*, 146 S. Ct. 2234, 2026-06-29), confirming no published SCOTUS separate opinions on CAAF cert orders since June 15, 2026.
4. `get_endpoint_item(endpoint_id="clusters", item_id=9410650)` and `read_document(opinion_id=12098523, chunk_index=[0, 6, 11])` (after an initial HTTP 429 on `opinion_id=9410650` and a no-text response on `opinion_id=9406126`)
   - Read Judge Hardy's unanimous opinion for CAAF (`Effron, Hardy, Maggs, Ohlson, Sparks`) in *United States v. Anderson*, 83 M.J. 291 (C.A.A.F. 2023), verifying its holdings under the Sixth Amendment, *Weiss v. United States* Fifth Amendment due process, incorporation doctrine (*Sanford v. United States*), and individual-juror reasonable doubt (*Johnson v. Louisiana*).

## 3. Web Search MCP Retrieval (`websearch`)

1. `web_search(query='"Kian v. Florida" "25-6623"')`
   - Retrieved `supremecourt.gov` briefs in *Hamed Kian v. Florida*, No. 25-6623 (`20260813120847299_Kian%20v.%20Florida_Final.pdf` and `20261002210129510_Kian%20-%20%20final.pdf`), confirming the Question Presented is strictly whether to overrule *Williams v. Florida*, 399 U.S. 78 (1970), and hold that the Sixth and Fourteenth Amendments require 12-person juries for serious civilian felonies.
2. `web_search(query='"Due Process Clause permit conviction in a court-martial" supremecourt.gov')`
   - Retrieved `supremecourt.gov` cert-stage filings in *Martinez v. United States* (`No. 23-242`) and *Anderson v. United States* (`No. 23-437`).
3. `web_search(query='"Kian v. Florida" "court-martial" supremecourt.gov')`
   - Retrieved `supremecourt.gov` briefs showing Florida 6-person-jury petitions (`Nos. 26-5308, 26-5626, 26-5768, 26-6096`) being held for *Kian*, in contrast to military unanimity petitions.
4. `web_search(query='"RosarioMartinez" OR "Rosario-Martinez" "United States" supremecourt.gov')` and `web_search(query='"26-131" "RosarioMartinez" supremecourt.gov')`
   - Identified *Jonatan O. RosarioMartinez et al. v. United States* as `No. 26-131`, verified its `supremecourt.gov` docket (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-131.html`: filed July 24, 2026, SG waiver Aug. 11, 2026, distributed Aug. 19 for Sept. 28, 2026 conference, denied Oct. 5, 2026), and confirmed its word-for-word identical Question Presented.
5. `web_search(query='site:supremecourt.gov "permit conviction in a court-martial"')`, `web_search(query='site:supremecourt.gov "26-574" "Kian"')`, and `web_search(query='site:supremecourt.gov "Brock T. Anderson" "Kian"')`
   - Surfaced `No. 26-574` (*Brock T. Anderson & Cody L. Kindred v. United States*, `https://www.supremecourt.gov/docket/docketfiles/html/public/26-574.html` and petition PDF), confirming that the exact same counsel of record filed the identical QP and Table of Contents on October 27, 2026 and the Court denied certiorari on December 7, 2026 after an SG waiver and single distribution.
