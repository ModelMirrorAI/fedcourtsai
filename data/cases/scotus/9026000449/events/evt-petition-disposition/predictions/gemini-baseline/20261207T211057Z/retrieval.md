# Retrieval Log — `scotus/9026000449` (`evt-petition-disposition`)

Mode: `forward` (`DECIDED_BEFORE` unset; `context.decided_before: null`).

## 1. Corpus CLI (`uv run fedcourts query`)

1. **Companion / hold-target lookup (`Marschner v. Marschner`, No. 25-1349):**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-1349`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: Returned 1 row (`scotus/73500251`, *Roxane M. Marschner v. Richard A. Marschner*), originating from the Supreme Court of North Dakota (`20250066`), filed `2026-06-03`, distributed `2026-09-28` (`distribution_count: 1`, `cvsg_date: null`), granted `2026-10-01` (`disposition: "granted"`), with counsel Adam G. Unikowsky (petitioner), Johanna P. Clyborne (respondent), and amici Military Spouse JD Network and American Academy of Matrimonial Lawyers. Directly informed `reasoning.md` (verifying `supplemental-brief.txt` and establishing judgment polarity and no-CVSG grant posture).

2. **Known-citation lookup (`Howell` / `Mansell`):**
   - Command: `uv run fedcourts query --court scotus --citation "581 U.S. 214" --citation "490 U.S. 581"`
   - Transfer: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (printed corpus coverage note that only 195 SCOTUS rows populate `citations`). Did not retry per prompt guidance on sparse citation columns.

3. **2020s SCOTUS GVR priors:**
   - Command: `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 10`
   - Transfer: `ranged corpus reads: 37 GET(s), 9633792 byte(s)`
   - Result: Returned 10 resolved OT2026 GVR rows (e.g., `26-5378`, `26-5401`), confirming `disposition: "gvr"` coding and distribution-count tracking. Informed `reasoning.md` base-rate and disposition-coding checks.

4. **Prior USFSPA indemnification cert petition lookup (`Tronsrue v. Tronsrue`, No. 25-500):**
   - Command: `uv run fedcourts query --court scotus --docket-number 25-500`
   - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Result: Returned 1 row (`scotus/73278551`, *George M. Tronsrue, III v. Elsa M. Tronsrue*, from Supreme Court of Illinois `130596, 130597`), confirming cert denial on `2026-01-12` after 1 distribution (`distribution_count: 1`). Informed `reasoning.md` on the Court's pre-*Marschner* denials of veterans' petitions from pro-enforcement state courts with alternative *res judicata* grounds.

## 2. CourtListener MCP (`courtlistener`)

5. **Opinion search for *Marschner v. Marschner*:**
   - Tool: `mcp_courtlistener_search` (`type="o"`, `case_name="Marschner v. Marschner"`, `fields=["caseName","dateFiled","citation","court","cluster_id","opinions"]`)
   - Result: Error `HTTP 429` (`Rate limit exceeded: 1400/day. Expected available in 5294 seconds.`). Degraded gracefully without retrying; noted in `reasoning.md` and `tooling.json`.

## 3. Open-Web Search MCP (`websearch`)

6. **Lower-court holding verification for *Marschner v. Marschner*, `2026 ND 66`:**
   - Tool: `mcp_websearch_web_search` (`query=""Marschner v. Marschner" "2026 ND 66""`, `max_results=5`)
   - Result: Returned 5 results (`19` searches remaining) summarizing *Marschner v. Marschner*, 2026 ND 66, 33 N.W.3d 9 (N.D. Mar. 4, 2026), confirming that the North Dakota Supreme Court reversed an amended divorce judgment after Richard Marschner's Chapter 61 combat-related disability retirement and held indemnification/make-whole orders federally preempted and void under *Howell*, and that former spouse Roxane Marschner petitioned for certiorari in No. 25-1349 (granted Oct. 1, 2026). No third-party forecasts surfaced. Directly informed the polarity analysis in `reasoning.md`.
