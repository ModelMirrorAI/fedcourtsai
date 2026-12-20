# Retrieval Log

Mode: `forward` (`DECIDED_BEFORE` unset; `cutoff: null`, `snapshot_date: 2026-12-07`).

## 1. Corpus CLI Lookups (`uv run fedcourts ...`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000109" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help`
   - Transfer: none (metadata/help command).
   - Result: Resolved case/corpus/event paths and documented structured flags for `fedcourts query`.

2. `uv run fedcourts query --court scotus --docket-number "26-96" --show-entries --limit 5` (chained with `uv run fedcourts query --court scotus --stage cert --text "Federal Land Policy and Management Act land exchange" --limit 10`)
   - Transfer: none (rejected at CLI argument parsing before querying).
   - Result: Usage error (`No such option: --show-entries`); second chained command did not execute. Re-issued with valid structured flags below.

3. `uv run fedcourts query --court scotus --docket-number "26-96" --include-open --full`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned companion federal-government docket `scotus/9026000096` (*Department of the Interior, et al. v. Shoshone-Bannock Tribes of the Fort Hall Reservation, et al.*), showing `disposition: null`, `distributed_for_conference: "2026-12-11"`, `distribution_count: 2`, and `last_live_polled: "2026-12-07"` (confirming both Nos. 26-96 and 26-109 were relisted together on Dec 7, 2026).

4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 10` (executed in the same shell call right after lookup #3)
   - Transfer: reported on stderr inside the combined invocation (`24-48 GET(s)` warm/ranged read).
   - Result: Returned 10 recent OT2025/OT2026 granted SCOTUS rows (including recent Solicitor General one-relist grants such as Nos. 26-239, 26-204, and 25-1103, and multi-relist grants Nos. 25-1236 and 26-12).

5. `uv run fedcourts query --court scotus --stage cert --disposition granted --limit 100 --full`
   - Transfer: none (rejected at CLI argument parsing before querying).
   - Result: Usage error (`No such option: --stage`). Re-issued without `--stage` below.

6. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 100 --full`
   - Transfer: `ranged corpus reads: 48 GET(s), 12582912 byte(s)`
   - Result: Returned 100 recent 2020s granted SCOTUS rows (cert petitions and emergency applications) with originating docket numbers and distribution counts.

7. Companion Solicitor General + private-intervenor cert-pair lookups (`for d in 23-235 23-236 23-1300 23-1312 24-354 24-422 18-1584 18-1587; do uv run fedcourts query --court scotus --docket-number "$d"; done`):
   - `uv run fedcourts query --court scotus --docket-number "23-235"` — `ranged corpus reads: 22 GET(s), 5767168 byte(s)` -> *FDA v. Alliance for Hippocratic Medicine*, `disposition: "granted"`.
   - `uv run fedcourts query --court scotus --docket-number "23-236"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *Danco Laboratories, LLC v. Alliance for Hippocratic Medicine*, `disposition: "granted"`.
   - `uv run fedcourts query --court scotus --docket-number "23-1300"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *Nuclear Regulatory Commission v. Texas*, `disposition: "granted"`.
   - `uv run fedcourts query --court scotus --docket-number "23-1312"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *Interim Storage Partners, LLC v. Texas*, `disposition: "granted"`.
   - `uv run fedcourts query --court scotus --docket-number "24-354"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *FCC v. Consumers' Research*, `disposition: "granted"` (`distribution_count: 2`).
   - `uv run fedcourts query --court scotus --docket-number "24-422"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *SHLB Coalition v. Consumers' Research*, `disposition: "granted"` (`distribution_count: 2`).
   - `uv run fedcourts query --court scotus --docket-number "18-1584"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *U.S. Forest Service v. Cowpasture River Preservation Ass'n*, `disposition: "granted"`.
   - `uv run fedcourts query --court scotus --docket-number "18-1587"` — `ranged corpus reads: 1 GET(s), 262144 byte(s)` -> *Atlantic Coast Pipeline, LLC v. Cowpasture River Preservation Ass'n*, `disposition: "granted"`.

8. `uv run fedcourts query --court scotus --disposition denied --era 2020s --limit 100`
   - Transfer: `ranged corpus reads: 24 GET(s), 6291456 byte(s)`
   - Result: Returned 100 recent 2020s cert denials; verified caption distribution (federal agencies appearing as respondents rather than petitioners across the sampled denials).

9. `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 25`
   - Transfer: `ranged corpus reads: 26 GET(s), 6750208 byte(s)`
   - Result: Returned 25 recent 2020s GVR dispositions and their distribution-count profiles.

## 2. CourtListener MCP Lookups

None attempted (the Ninth Circuit panel opinion, dissent, district court summary-judgment and § 1292(b) certification orders, and rehearing en banc dissents were provisioned in `record/documents/appendix.txt`).

## 3. Web Searches (`mcp_websearch_web_search`)

1. Query: `"26-96" "26-109" "Shoshone-Bannock" Supreme Court December 2026` (`max_results: 6`)
   - Result: Returned NARF Tribal Supreme Court Project, Earthjustice Bulletin, and DOJ OSG listings confirming parallel tracking of Nos. 26-96 and 26-109 distributed for the Dec 4, 2026 Conference.
2. Query: `"Blackrock Land Exchange" OR "1091" "Simplot" NDAA 2027` (`max_results: 6`)
   - Result: Returned Idaho Conservation League (Nov 11, 2026) and Idaho State Journal (Jul 29, 2026) articles detailing Senate FY 2027 NDAA (`S. 4784`) § 1091(b) proposing to ratify the 2020 Blackrock Land Exchange and tribal opposition.
3. Query: `"26-96" ("12/11/2026" OR "December 4, 2026" OR "December 7, 2026" OR "CERTIORARI GRANTED") "Shoshone-Bannock"` (`max_results: 6`)
   - Result: Confirmed no grant or denial order had issued on either No. 26-96 or No. 26-109 from the Dec 4 Conference.
4. Query: `"National Defense Authorization Act for Fiscal Year 2027" ("December 2026" OR "compromise" OR "conference" OR "Blackrock" OR "Simplot")` (`max_results: 6`)
   - Result: Returned Congress.gov `H.R. 8800` summary and Wikipedia FY 2027 NDAA legislative history confirming House passage of `H.R. 8800` without the Senate land-exchange rider.
5. Query: `"NDAA" ("December 6, 2026" OR "December 7, 2026" OR "compromise text" OR "final text") "2027"` (`max_results: 6`)
   - Result: Returned NDAA.AI legislative status trackers (updated Dec 3, 2026) confirming House-Senate Armed Services negotiators were still negotiating a compromise FY 2027 NDAA text ahead of the Dec 11, 2026 funding deadline, with no compromise text released or enacted yet.
6. Query: `"26-96" "26-109" ("consolidat" OR "1091" OR "NDAA" OR "reaffirm") "Shoshone-Bannock"` (`max_results: 6`)
   - Result: Returned `supremecourt.gov` docket snippet for No. 26-96 (`Vide 26-109`) and the consolidated Brief in Opposition PDF snippet.
7. Query: `"26-96" "Shoshone-Bannock" "Supreme Court Practice" OR "H.R. 880" OR "26-109" site:justice.gov` (`max_results: 6`)
   - Result: Returned DOJ OSG cert reply brief in No. 26-96 (filed Nov 3, 2026), noting that the Senate FY 2027 NDAA language underscored the case's importance while the counterpart House bill lacked such language.
8. Query: `"26-96" "26-109" "petitions for writs of certiorari" OR "consolidated" "SupremeCtBriefs@usdoj.gov"` (`max_results: 6`)
   - Result: Returned the consolidated BIO PDF snippet and Turtle Talk (Oct 30, 2026) case/legislation summary (purely factual/legal background; no outcome forecast or odds).
9. Query: `"United States Dep't of the Interior v. Shoshone-Bannock Tribes" "26-109" "Simplot"` (`max_results: 6`)
   - Result: Returned the consolidated BIO PDF snippet and DOJ OSG cert petition PDF snippet in No. 26-96 (Jul 2026).
