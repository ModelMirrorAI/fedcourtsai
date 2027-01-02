# Retrieval Log — `scotus/9026000762` (`evt-petition-disposition`)

Mode: `forward` (snapshot date `2027-01-01`; first distribution for Conference of `2027-01-15`). No outcome exists yet, and no query sought forecasts or post-snapshot status of No. 26-762. No web searches were performed.

## 1. Corpus CLI Lookups (`uv run fedcourts ...`)

1. **Path & CLI help check (no corpus transfer):**
   - `uv run fedcourts paths --court "scotus" --docket "9026000762" --event "evt-petition-disposition" --role predictor && uv run fedcourts query --help`
   - Returned predictor paths (`corpus/corpus.db`, `event.yaml`) and `fedcourts query` flag reference.

2. **Recent OT2026 granted SCOTUS petitions (`--limit 10`):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Stderr transfer line: `ranged corpus reads: 37 GET(s), 9502720 byte(s)`
   - Returned 10 recent granted SCOTUS cases (newest first, beginning with *Department of the Interior v. Shoshone-Bannock Tribes*, No. 26-96).

3. **Recent Seventh Amendment merits precedent (*SEC v. Jarkesy*):**
   - Command: `uv run fedcourts query --court scotus --merits-judgment any --case-name Jarkesy --limit 5`
   - Stderr transfer line: `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
   - Returned `scotus/68045400` (*Securities and Exchange Commission v. George R. Jarkesy, Jr., et al.*, No. 22-859).

4. **Attempted `--case-name` lookup without `--merits-judgment` (rejected by CLI validation, exit code 2):**
   - Command: `uv run fedcourts query --court scotus --case-name EcoFactor --limit 5 && ...`
   - Output: `--case-name is served over the rows carrying a merits judgment only; add --merits-judgment any` (no corpus reads).

5. **Attempted `fedcourts open-events` lookups without per-case docket selector (rejected by CLI validation, exit code 2):**
   - Command: `uv run fedcourts open-events --limit 20 && uv run fedcourts query --court scotus --era 2020s --party "Google" --limit 10` -> `No such option: --limit` (no corpus reads).
   - Command: `uv run fedcourts open-events --court scotus` -> `Name the case by exactly one of --docket and --docket-number.` (no corpus reads).

6. **Attempted `--party` filter on `fedcourts query` (rejected by CLI validation, exit code 2):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --party "EcoFactor" --limit 5 && ...` -> `No such option: --party` (printed supported `fedcourts query` flags; no corpus reads).

7. **Comparable recent Federal Circuit Rule 50 / JMOL petitions and Seventh Amendment merits row:**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-341 && uv run fedcourts query --court scotus --docket-number 24-723 && uv run fedcourts query --court scotus --merits-judgment any --case-name Perttu --limit 5`
   - Stderr transfer lines:
     - `25-341`: `ranged corpus reads: 18 GET(s), 4718592 byte(s)` — returned `scotus/73277459` (*EcoFactor, Inc. v. Google, LLC*, `originating_court: "cafc"`, `distribution_count: 1`, `disposition: "denied"` on `2025-10-20`).
     - `24-723`: `ranged corpus reads: 1 GET(s), 262144 byte(s)` — returned `scotus/72486691` (*Provisur Technologies, Inc. v. Weber, Inc.*, `originating_court: "cafc"`, `distribution_count: 1`, `disposition: "denied"` on `2025-02-24`).
     - `Perttu`: cached/ranged read over merits-judgment slice returning *Perttu v. Richards* (Seventh Amendment PLRA jury-trial decision).

8. **Comparable recent Federal Circuit patent-validity review petition (*MSN Pharmaceuticals v. Novartis*, No. 25-225):**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-225`
   - Stderr transfer line: `ranged corpus reads: 22 GET(s), 5767168 byte(s)`
   - Returned `scotus/73275166` (*MSN Pharmaceuticals, Inc., et al. v. Novartis Pharmaceuticals Corporation*, `originating_court: "cafc"`, `distribution_count: 2`, 7 amicus groups, `disposition: "denied"` on `2025-12-15`).

9. **Scan of 25 most recent granted SCOTUS cases for potential hold/GVR overlap:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 25`
   - Stderr transfer line: `ranged corpus reads: 44 GET(s), 11337728 byte(s)`
   - Confirmed zero `cafc` or Rule 50 / *Neely* cases among the 25 newest grants.

10. **Extended scan of granted SCOTUS cases 26–60 across OT2025/OT2026:**
    - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 60`
    - Stderr transfer line: `ranged corpus reads: 29 GET(s), 7602176 byte(s)`
    - Confirmed zero `cafc` grants and no Rule 50 / appellate-JMOL merits cases (noting No. 25-966, *Department of Labor v. Sun Valley Orchards, LLC*, from `ca3`, which involves administrative adjudication under *Jarkesy*).

## 2. CourtListener MCP Lookups (`mcp_courtlistener_*`)

1. `search(type="o", court="ca9", case_name="Zunum Aero v. Boeing", num_results=5)` — returned 1 published Ninth Circuit opinion (*Zunum Aero, Inc. v. The Boeing Co.*, cluster `10958439`, opinion `11426044`, filed `2026-08-26`, denying rehearing on Federal Circuit appellate jurisdiction).
2. `search(type="o", court="cafc", case_name="Insulet v. EOFlow", num_results=5)` — returned *Insulet Corp. v. EOFlow, Co. Ltd.*, 104 F.4th 873 (Fed. Cir. 2024) and 176 F.4th 1347 (Fed. Cir. May 28, 2026) (cluster `10865492`, majority opinion `11868247` by Dyk, J., and dissent `11868248` by Prost, J.).
3. `search(type="o", court="ca9", case_name="Krechman v. County of Riverside", num_results=5)` — returned *Carole Krechman v. County of Riverside*, 723 F.3d 1104 (9th Cir. 2013) (cluster `1035265`, opinion `9519969`).
4. `search(type="o", court="ca6", case_name="Ford Global Technologies v. InterMotive", num_results=5)` — returned 0 results under that exact caption query.
5. `search_document(opinion_id=[9519969, 11426044, 11868247, 11868248], query="expert")` — inspected Rule 50 treatment of expert testimony in *Krechman* (competing medical causation experts weighed on credibility by trial judge), *Zunum Aero*, and *Insulet* (majority vs. Prost dissent).
6. `search(type="o", court="scotus", citation="509 U.S. 209", num_results=3)` — returned *Brooke Group Ltd. v. Brown & Williamson Tobacco Corp.*, 509 U.S. 209 (1993) (opinion `112893`).
7. `search(type="o", court="scotus", citation="528 U.S. 440", num_results=3)` — returned *Weisgram v. Marley Co.*, 528 U.S. 440 (2000) (opinion `118337`, unanimous 9–0 opinion by Ginsburg, J.).
8. `search_document(opinion_id=[118337, 112893], query="Seventh Amendment")` — verified *Weisgram*'s unanimous reaffirmation of *Neely*'s Seventh Amendment holding (5 matches).
9. `search_document(opinion_id=112893, query="expert opinion")` — verified *Brooke Group*, 509 U.S. at 242, holding that expert testimony unsupported by sufficient facts or contradicted by indisputable record facts cannot sustain a jury verdict on Rule 50 review.
10. `search(type="o", court="scotus", filed_after="2025-01-01", q='"EcoFactor" OR "Provisur" OR "Top Brand" OR "Finesse Wireless" OR "Seagen" OR "Insulet" OR "Zunum"', num_results=20)` — returned SCOTUS cert denials in *Ecofactor, Inc. v. Google, LLC*, No. 25-341, 146 S. Ct. 333 (Oct. 20, 2025), and *Provisur Technologies, Inc. v. Weber, Inc.*, No. 24-723, 145 S. Ct. 1181 (Feb. 24, 2025).
11. `search_document(opinion_id=11426044, query="Federal Circuit")` — verified the procedural posture of *Zunum Aero* on rehearing in the Ninth Circuit.
12. `search(type="o", court="scotus", filed_after="2024-01-01", q='"Top Brand" OR "Sandoz" OR "Smartrend" OR "Mondis" OR "Novartis" OR "Wonderland" OR "Qiagen"', num_results=20)` — returned SCOTUS cert denial in *MSN Pharmaceuticals, Inc. v. Novartis Pharmaceuticals Corp.*, No. 25-225, 146 S. Ct. 983 (Dec. 15, 2025).
13. `search(type="o", court="ca9", case_name="Zunum Aero v. Boeing", filed_before="2026-01-01", num_results=5)` — returned 0 results (the 2025 panel disposition was an unpublished memorandum not indexed under that search filter).
14. `search(type="o", court="scotus", citation="546 U.S. 394", num_results=3)` — returned *Unitherm Food Systems, Inc. v. Swift-Eckrich, Inc.*, 546 U.S. 394 (2006) (opinion `145687`, by Thomas, J.).
15. `search(type="d", court="scotus", case_name="Insulet", num_results=5)` — returned extension application *Insulet Corp. v. EOFlow, Co., Ltd.*, No. 26A805 (filed Dec. 8, 2026).
16. `search(type="o", court="scotus", case_name="Neely v. Martin K. Eby", num_results=3)` — returned *Neely v. Martin K. Eby Construction Co.*, 386 U.S. 317 (1967) (opinion `2764185`).
17. `search_document(opinion_id=145687, query="Neely")` — verified Justice Thomas's favorable treatment of *Neely* and *Weisgram* in *Unitherm*, 546 U.S. at 401–02 & nn. 3–4 (19 matches).

## 3. Web Searches

None performed.
