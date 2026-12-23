# Retrieval Log — `scotus/9026000111` (`evt-petition-disposition`)

Mode: `forward` (`cutoff: null`, `decided_before: null`). No lookup queried the disposition or forecasts of `scotus/9026000111` (No. 26-111).

## 1. Corpus CLI (`fedcourts`) Lookups

1. `uv run fedcourts paths --court "scotus" --docket "9026000111" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Result: printed resolved paths and CLI flag help; no corpus reads.
2. `uv run fedcourts open-events --help`
   - Result: printed CLI flag help; no corpus reads.
3. `uv run fedcourts open-events --court scotus --docket-number 25-417`
   - Result: `note: docket number 25-417 -> scotus/73278422`; open events `evt-argument-judgment`, `evt-brief-judgment`, `evt-order-judgment` (confirming *Nielsen v. Watanabe* remains undecided on the merits).
4. `uv run fedcourts query --court scotus --docket-number 25-417 --exclude scotus/9026000111`
   - Result: CLI error (`No such option: --exclude`).
5. `uv run fedcourts query --court scotus --case-name "Goldey" --exclude scotus/9026000111 --limit 5` (chained with `--docket-number 23-976` and `--docket-number 23-324`, which did not execute after the first command's non-zero exit)
   - Result: CLI error (`No such option: --exclude`).
6. `uv run fedcourts query --court scotus --docket-number 25-417`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: `scotus/73278422` (*Francis Nielsen v. Kekai Watanabe*, No. 25-417, `disposition: granted`, `date_cert_granted: 2026-06-22`, `distribution_count: 4`, `merits_decided: null`, D. John Sauer appearing for United States as amicus).
7. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Goldey" --limit 5`
   - `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: `scotus/73277225` (*Andrew Goldey, Warden, et al. v. Ajaj Fields*, No. 24-809, `disposition: granted`, `date_cert_granted: 2025-06-30`, `merits_decided: 2025-06-30`, `merits_judgment: reversed`, `distribution_count: 4`).
8. `uv run fedcourts query --court scotus --docket-number 23-976`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: `scotus/72053639` (*Patrick Henning v. Kenneth Snowden*, No. 23-976, `disposition: denied`, `date_cert_denied: 2024-10-07`, `distribution_count: 2`, private counsel Jeffrey Alan Lamken).
9. `uv run fedcourts query --court scotus --docket-number 23-324`
   - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: `scotus/71485081` (*Nathaniel Ferreyra, et al. v. Gerald R. Hicks*, No. 23-324, `disposition: denied`, `date_cert_denied: 2024-01-08`, `distribution_count: 2`, private counsel Jeffrey S. Bucholtz).
10. `uv run fedcourts query --court scotus --disposition gvr --limit 15`
    - `ranged corpus reads: 42 GET(s), 11010048 byte(s)`
    - Result: 15 OT2025–OT2026 GVR rows (`26-116`, `26-5378`, `26-5401`, `26-5444`, `26-5528`, `25-1421`, `25-1348`, `25-1269`, `25-1367`, `26-139`, `25-901`, `25-442`, `26-5123`, `26-5216`, `25-7670`), showing `distribution_count >= 2` across held paid petitions redistributed after the lead decision.
11. `uv run fedcourts query --court scotus --disposition summary-reversal --limit 10`
    - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Result: 0 rows (summary reversals such as *Goldey* carry `disposition: granted` with same-day `merits_decided`).
12. `uv run fedcourts query --court scotus --docket-number 25-1250`
    - `ranged corpus reads: 19 GET(s), 4980736 byte(s)`
    - Result: `scotus/73298285` (*Karina Sigalovskaya v. Abigail Braden*, No. 25-1250, `distributed_for_conference: 2026-09-28`, `distribution_count: 2`, `disposition: null`, currently held pending *Nielsen*).
13. `uv run fedcourts query --court scotus --salience-band federal --include-open --limit 25`
    - Result: CLI error (`No such option: --salience-band`).
14. `uv run fedcourts query --court scotus --docket-number 25-952`
    - `ranged corpus reads: 1 GET(s), 262144 byte(s)`
    - Result: `scotus/73280995` (*Brij Mohan, et al. v. Jordan Watkins*, No. 25-952, D. John Sauer counsel of record for petitioners, `distributed_for_conference: 2026-06-18`, `distribution_count: 2`, `disposition: null`, currently held pending *Nielsen*).

## 2. CourtListener MCP Lookups

1. `mcp_courtlistener_search(type="o", case_name="Watanabe v. Derr", num_results=5, fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Result (`query_id: f85de2a6`, `count: 2`): *Kekai Watanabe v. Estela Derr*, 139 F.4th 1056 (9th Cir. June 5, 2025) (`cluster_id: 10599095`, en banc denial and concurrences/dissents) and 115 F.4th 1084 (9th Cir. Aug. 28, 2024) (`cluster_id: 10108176`, panel opinion).
2. `mcp_courtlistener_search(type="o", case_name="Orellana v. Godec", num_results=5, fields=["caseName", "citation", "court", "dateFiled", "cluster_id", "opinions", "snippet"])`
   - Result (`query_id: 8b52a46a`, `count: 1`): *Evy Orellana v. Deputy United States Marshal Ryan Godec*, 145 F.4th 516 (4th Cir. July 30, 2025) (`cluster_id: 10645555`).

## 3. WebSearch MCP Lookups (`websearch`)

1. `mcp_websearch_web_search(query='"Nielsen v. Watanabe" Supreme Court oral argument November 2026 Bivens', max_results=5)`
   - Result: 5 results — official November 9, 2026 oral argument transcript snippet (`25-417_b81g.pdf` on `supremecourt.gov`), oral argument audio/video listings, Oyez case page, and SCOTUSblog post-argument report headline (*"At least some justices seem skeptical of ending right to sue federal officials altogether"*, Nov. 10, 2026). (`19 search(es) remaining.`)
2. `mcp_websearch_web_search(query='"Orellana v. Godec" certiorari Supreme Court Bivens', max_results=5)`
   - Result: 5 results — snippet from `26-111HerzonCertReply.pdf` (already provisioned in `cert-reply.txt`), Fourth Circuit opinion PDF (`232224.P.pdf`), Justia opinion page, and two secondary legal commentary summaries of the Fourth Circuit ruling; no cert petition by Orellana. (`18 search(es) remaining.`)
3. `mcp_websearch_web_search(query='"Nielsen v. Watanabe" SCOTUSblog argument analysis Bivens', max_results=5)`
   - Result: 5 results — SCOTUSblog pre-argument preview (Nov. 4, 2026), Cornell LII bulletin for `25-417`, SCOTUSblog post-argument analysis (Nov. 10, 2026, noting questions from Roberts and Jackson and SG Vivek Suri's position favoring reversal under *Egbert* without formally overruling *Bivens*/*Carlson*), Bloomberg Law article (Nov. 9, 2026), and Cato amicus page. (`17 search(es) remaining.`)
4. `mcp_websearch_web_search(query='"Nielsen v. Watanabe" "hold" OR "25-417" petition certiorari Bivens', max_results=5)`
   - Result: 5 results — reply brief in No. `25-1250` (*Sigalovskaya*) requesting alternative hold for *Nielsen*, *Nielsen* cert reply and supplemental brief referencing the SG's *Mohan* petition, and `26-111` petition/reply PDFs on `supremecourt.gov` (identical to provisioned texts). (`16 search(es) remaining.`)
5. `mcp_websearch_web_search(query='"Mohan" "25-417" "Nielsen" certiorari Bivens', max_results=5)`
   - Result: 5 results — `25A823` *Mohan* extension application, `25-417` supplemental brief, `26-111` cert reply PDF, `25-417` BIO PDF, and LII `25-417` bulletin. (`15 search(es) remaining.`)
6. `mcp_websearch_web_search(query='"Mohan" "February 10, 2026" OR "25-9" Solicitor General Bivens certiorari', max_results=5)`
   - Result: 5 results — `25-417` supplemental brief identifying *Mohan v. Watkins*, No. `25-952` (filed Feb. 10, 2026), OSG brief index pages, and *Nielsen* amicus brief PDFs. (`14 search(es) remaining.`)
7. `mcp_websearch_web_search(query='"Orellana v. Godec" supremecourt.gov OR "DocketPDF"', max_results=5)`
   - Result: 5 results — `26-111` reply and petition PDFs, `25-1250` petition and reply PDFs, and `25-952` BIO PDF, confirming *Orellana v. Godec* was cited as split authority but not separately petitioned to SCOTUS. (`13 search(es) remaining.`)
