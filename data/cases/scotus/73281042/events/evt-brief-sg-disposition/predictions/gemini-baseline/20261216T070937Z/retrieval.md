# Retrieval Log — `scotus/73281042` (`evt-brief-sg-disposition`)

Mode: `forward` (`decided_before: null`, `cutoff: "2026-11-25"`). No third-party predictions, forecasts, or odds of this case were searched or consulted.

## 1. Corpus Queries (`uv run fedcourts query`)

1. **Recent 2020s SCOTUS granted priors**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 15`
   - Transfer line: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`
   - Purpose & takeaway: Checked recent OT2025/OT2026 granted petitions (distribution counts, timing of December/January conference grants, and absence/presence of CVSG dates) to calibrate post-distribution grant timing and plenary-grant coding.

2. **Recent 2020s SCOTUS denied priors**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 15`
   - Transfer line: `ranged corpus reads: 11 GET(s), 2883584 byte(s)`
   - Purpose & takeaway: Checked recent 2020s denials in high-amicus dockets to verify corpus disposition coding and recent December 2026 live-poll currency.

3. **Forward-mode corpus status check on target docket `25-1002`**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-1002`
   - Transfer line: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Purpose & takeaway: Verified that `scotus/73281042` (`25-1002`) remains genuinely pending (`disposition: null`, `date_cert_granted: null`, `date_cert_denied: null` as of `last_live_polled: "2026-12-16"`) and observed that after the November 24, 2026 SG brief, the docket progressed to `distribution_count: 3` (`distributed_for_conference: "2027-01-08"`), informing `relist-increment` (`0.99`) and conference timing.

4. **Recent 2020s SCOTUS GVR / cert-order vacatur priors**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 15`
   - Transfer line: `ranged corpus reads: 12 GET(s), 3145728 byte(s)`
   - Purpose & takeaway: Checked how recent cert-order vacaturs—specifically including post-CVSG vacatur `scotus/73278467` (*Roybal v. Griffith*, No. 25-442, `cvsg_date: "2026-06-30"`, resolved `"gvr"` on `2026-11-09` at `distribution_count: 3`)—are classified in the corpus and resolved on `summary-disposition-route`.

## 2. CourtListener MCP Calls (`mcp_courtlistener_search`)

1. **`National Association of Diversity Officers in Higher Education v. Trump` (`type="o"`)**
   - Result: HTTP 429 transient upstream rate-limit (`25/min`). The Fourth Circuit's citation and holding (`167 F.4th 86, 103–04 (4th Cir. Feb. 6, 2026)`) were already quoted directly in the provisioned `petition.txt` (p. 22) and Petitioner's December 8, 2026 Supplemental Brief, so no retry was needed.
2. **`American Alliance for Equal Rights v. Fearless Fund` (`type="o"`)**
   - Result: HTTP 429 transient upstream rate-limit (`25/min`). The Eleventh Circuit's published decision (`103 F.4th 765 (11th Cir. 2024)`) was extensively analyzed across `petition.txt`, `brief-in-opposition.txt`, `cert-reply.txt`, and `sg-invited-brief.txt` (p. 15), providing all needed doctrinal detail.

## 3. Open-Web Searches (`mcp_websearch_web_search`)

1. **Query:** `"25-1002" "Saadeh" site:supremecourt.gov`
   - Purpose & takeaway: Checked official `supremecourt.gov` docket and PDF entries for `25-1002` in forward mode; confirmed no cert disposition has issued.
2. **Query:** `"Solicitor General" CVSG recommends grant Supreme Court empirical rate percent`
   - Purpose & takeaway: Retrieved empirical scholarship benchmarks on Supreme Court agreement rates with CVSG recommendations (~68%–80% overall follow rate across Rehnquist and Roberts Court studies) to calibrate the update above the statpack's unconditional 44.0% CVSG grant rate.
3. **Query:** `"25-1002" "Supplemental" OR "December" OR "2027" site:supremecourt.gov`
   - Purpose & takeaway: Located both post-cutoff Rule 15.8 supplemental briefs filed on `supremecourt.gov`: Petitioner's Supplemental Brief (`20261208160953626_25-1002 Supplemental Brief.pdf`, Dec. 8, 2026) and Respondent's Supplemental Brief (`20261209122134786_25-1002RespondentsSupplementalBrief.pdf`, Dec. 9, 2026).
4. **Query:** `"25-1002" "DocketPDF/25/25-1002" site:supremecourt.gov`
   - Purpose & takeaway: Verified complete `DocketPDF` inventory on `25-1002` (four private/State amicus briefs, BIO, Reply, Rule 32.3 letter, SG invited brief, and the two December 2026 supplemental briefs).
5. **Query:** `"25-1002RespondentsSupplementalBrief" OR "THE COURT SHOULD REJECT THE SOLICITOR GENERAL'S REQUEST FOR SUMMARY REVERSAL" site:supremecourt.gov`
   - Purpose & takeaway: Extracted the Table of Contents and Introduction of Respondent's December 9, 2026 Supplemental Brief, confirming that NJSBA did not moot or repeal its bylaws and instead argued against summary reversal on three grounds: novel *Dale* question, contested/undeveloped *ASARCO* standing, and interlocutory practical effect.
6. **Query:** `"SUPPLEMENTAL BRIEF FOR PETITIONER" "25-1002" "Solicitor General" site:supremecourt.gov`
   - Purpose & takeaway: Confirmed that Supreme Court appellate specialists Jessica L. Ellsworth and Jo-Ann Tamila Sagar (Hogan Lovells US LLP) joined Respondent's counsel on the Dec. 9 Supplemental Brief, and extracted Petitioner's Dec. 8 Supplemental Brief structure (supporting summary reversal first and plenary review in the alternative).
7. **Query:** `"Solicitor General" CVSG recommends "summary reversal" Supreme Court empirical rate`
   - Purpose & takeaway: Checked empirical literature on SG CVSG follow rates by recommendation type (confirming ~79.5% historical follow rate across OT1998–OT2004 and ~68% in later Roberts Court sub-samples).
8. **Query:** `"25-442" "Roybal" "Solicitor General" site:supremecourt.gov`
   - Purpose & takeaway: Checked `25-442` (*Roybal v. Griffith*), a contemporaneous OT2025/OT2026 CVSG petition where SG D. John Sauer filed the invited brief on Sept. 25, 2026 and the Court entered a `gvr` order on Nov. 9, 2026.
9. **Query:** `"20261208160953626" OR ("SUPPLEMENTAL BRIEF FOR PETITIONER" "25-1002" "plenary") site:supremecourt.gov`
   - Purpose & takeaway: Confirmed Petitioner's exact framing of the SG's alternative plenary-review discussion.
10. **Query:** `"25-442_Roybal_CVSG" OR ("E.M.D. Sales" "summarily reverse" "Solicitor General") site:supremecourt.gov`
    - Purpose & takeaway: Confirmed that in *E.M.D. Sales, Inc. v. Carrera*, No. 23-217 (604 U.S. 45 (2025)), the Solicitor General's CVSG brief urged summary reversal of an outlier ruling, and the Supreme Court instead granted **plenary review**, heard oral argument, and reversed—a directly relevant comparator for calibrating `predicted_disposition: "granted"` vs. `summary-disposition-route: 0.35`.
11. **Query:** `"Standing Is Contested, Undeveloped, And Cannot Be Resolved Summarily" OR "A Summary Reversal Would Be Interlocutory In Effect" site:supremecourt.gov`
    - Purpose & takeaway: Retrieved additional argument excerpts from Petitioner's Dec. 8, 2026 Supplemental Brief (`"Though the United States urges summary reversal, its '[a]lternativ[e]' recommendation is 'plenary review.' CVSG-Br.15. In other words, the one course the government does not recommend is denying certiorari."`) and Respondent's Dec. 9, 2026 Supplemental Brief.
