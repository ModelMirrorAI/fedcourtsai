# Retrieval Log

Mode: `forward` (`record/context.json`). All external calls attempted beyond the provisioned files are logged below.

## 1. Corpus CLI (`fedcourts`)

1. **Command:**
   `uv run fedcourts query --court scotus --citation "555 U.S. 70" && uv run fedcourts query --court scotus --era Roberts --disposition granted --limit 10 && uv run fedcourts query --court scotus --era Roberts --disposition denied --limit 10`
   - **Transfer line:** `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - **Result:** The `--citation "555 U.S. 70"` query returned 0 rows (note explained only 195 rows in `scotus` carry parallel citations). The chained `--era Roberts` command failed with `Unknown era 'Roberts'; an era is one decade token` and printed the `fedcourts query` usage help.

2. **Command:**
   `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10 && uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10 && uv run fedcourts open-events --court scotus --limit 20`
   - **Transfer lines:**
     - `ranged corpus reads: 38 GET(s), 9961472 byte(s)` (for `--disposition granted --limit 10`)
     - `ranged corpus reads: 34 GET(s), 8912896 byte(s)` (for `--disposition denied --limit 10`)
   - **Result:** Returned 10 recent 2020s granted SCOTUS cert rows (e.g., `25-944`, *Robinhood Markets v. Sodha*, showing distribution counts, CVSG dates, and counsel structure) and 10 recent 2020s denied SCOTUS cert rows. The chained `open-events --court scotus --limit 20` command failed with `No such option: --limit`.

3. **Command:**
   `uv run fedcourts open-events --court scotus | head -n 30`
   - **Transfer line:** None (`open-events` prints no transfer line; command exited with usage validation message).
   - **Result:** Printed `Name the case by exactly one of --docket and --docket-number.`

4. **Command:**
   `uv run fedcourts open-events --court scotus --docket 9026000235`
   - **Transfer line:** None (`open-events` prints no transfer line).
   - **Result:** Confirmed `evt-petition-disposition` is the sole open event on `scotus/9026000235`.

*(Note: `uv run fedcourts paths --court "scotus" --docket "9026000235" --event "evt-petition-disposition" --role predictor` and `uv run fedcourts query --help` were also run at startup for CLI path/flag orientation.)*

## 2. CourtListener MCP

1. **`mcp_courtlistener_search`** (`type="o"`, `case_name="Fontaine v. Philip Morris"`, `num_results=5`)
   - **Result:** 2 results, both from `fladistctapp` (2019, *Philip Morris, USA, Inc. v. Fontaine Wallace*, 268 So. 3d 721); the April 22, 2026 Massachusetts SJC opinion in *Fontaine v. Philip Morris USA Inc.* was not returned.

2. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `case_name="Monsanto v. Durnell"`, `num_results=5`)
   - **Result:** 1 cluster (`cluster_id=10880244`, *Monsanto v. Durnell*, 146 S. Ct. 2001, filed `2026-06-25`), containing Kavanaugh's majority opinion (`opinion_id=11545427`), Thomas's concurrence (`opinion_id=11545428`), and Jackson's dissent joined by Gorsuch (`opinion_id=11545429`).

3. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `q='"Philip Morris" OR "R.J. Reynolds" "certiorari denied"'`, `num_results=20`)
   - **Result:** Returned historical SCOTUS cert-denial orders in tobacco litigation (e.g., *R. J. Reynolds Tobacco Co. v. Clay*, 568 U.S. 1027; *Gray*, 566 U.S. 905; *Martin*, 566 U.S. 905; *Hall*, 566 U.S. 905; *Campbell*, 566 U.S. 905).

4. **`mcp_courtlistener_search`** (`type="o"`, `court="mass"`, `filed_after="2026-01-01"`, `q='"Fontaine" "Philip Morris"'`, `num_results=10`)
   - **Result:** 0 results (the April 22, 2026 Massachusetts SJC opinion is not yet indexed in CourtListener).

5. **`mcp_courtlistener_search_document`** (`opinion_id=[11545427, 11545428, 11545429]`, `query="Altria"`)
   - **Result:** 0 matches across all three opinions in *Monsanto v. Durnell* (`146 S. Ct. 2001`), confirming *Durnell* did not cite *Altria Group, Inc. v. Good*.

6. **`mcp_courtlistener_search_document`** (`opinion_id=[11545427, 11545428, 11545429]`, `query="presumption"`)
   - **Result:** 0 matches in Kavanaugh's majority opinion (`11545427`) and Thomas's concurrence (`11545428`); 1 passing historical match in Jackson's dissent (`11545429`) describing *Bates v. Dow Agrosciences LLC*, 544 U.S. 431, 449–50 (2005).

7. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `filed_after="2017-01-01"`, `q='("Philip Morris" OR "R. J. Reynolds" OR "R.J. Reynolds") ("dissenting" OR "statement" OR "Altria" OR "Labeling Act")'`, `num_results=20`)
   - **Result:** 9 results (led by *FDA v. R. J. Reynolds Vapor Co.*, 606 U.S. 226 (2025), and other SCOTUS opinions citing *R.J. Reynolds* or *Philip Morris*; no separate dissents from denial in recent Labeling Act preemption petitions).

8. **`mcp_courtlistener_search`** (`type="o"`, `docket_number="SJC-13778"`, `num_results=5`)
   - **Result:** 0 results.

9. **`mcp_courtlistener_search`** (`type="o"`, `court="scotus"`, `filed_after="2015-01-01"`, `order_by="dateFiled desc"`, `q='"R. J. Reynolds" OR "Philip Morris"'`, `num_results=15`)
   - **Result:** 33 total matches (top 15 returned, including *Chevron USA Inc. v. Plaquemines Parish* (2026) and *FDA v. R. J. Reynolds Vapor Co.* (2025)).

## 3. Web Lookups (`forward` mode allowed)

1. **`web_fetch`** (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-235.html`)
   - **Result:** Retrieved the official Supreme Court docket for No. 26-235. Confirmed the case remains pending and undecided, and revealed that after petitioner filed its cert reply on December 1, 2026, the Clerk replaced the premature `Nov 24 2026` distribution entry (`Conference of 12/11/2026`) with `Dec 02 2026: DISTRIBUTED for Conference of 1/8/2027` (leaving total `distribution_count` at 1).

2. **`google_web_search`** (`"SJC-13778" "Fontaine" "Philip Morris" (site:mass.gov OR site:law.justia.com)`)
   - **Result:** Confirmed the official Massachusetts Reports citation (`497 Mass. 436`, decided April 22, 2026) and procedural history from official/court-summary sources; no third-party forecasts or odds surfaced.
