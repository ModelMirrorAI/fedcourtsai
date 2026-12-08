# Retrieval Log

Mode: `forward` (`record/context.json`, `snapshot_date: 2026-12-07`). No forecasts of this case were searched for or encountered.

## 1. Corpus CLI (`uv run fedcourts`)

1. `uv run fedcourts paths --court "scotus" --docket "9026000467" --event "evt-petition-disposition" --role predictor` (plus `uv run fedcourts query --help` and `uv run fedcourts open-events --help`)
   - Transfer line: *(none — path/help inspection only)*
   - Result: Confirmed `case_id` (`scotus/9026000467`), event path, and structured filter flags for `query` and `open-events`.

2. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 44 GET(s), 11468800 byte(s)`
   - Result: Returned 10 recent 2020s/OT2026 SCOTUS cert grants (including *Abrams v. United States*, No. 25-1236, and *Goldman Sachs Bank USA v. Brown*, No. 25-1408).

3. `uv run fedcourts query --court scotus --era 2020s --disposition denied --limit 10`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 10 recent OT2026 SCOTUS cert denials from warm service cache.

4. `uv run fedcourts query --court scotus --citation "602 U.S. 143" --limit 5`
   - Transfer line: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: 0 rows returned, with coverage note explaining that only 195 SCOTUS corpus rows populate reporter citations (*Coinbase, Inc. v. Suski* citation check).

5. `uv run fedcourts query --court scotus --era 2020s --disposition gvr --limit 5`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 5 recent 2020s SCOTUS GVR dispositions (e.g., *Anthony v. United States*, No. 26-5378) from warm service cache.

6. `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 30`
   - Transfer line: `ranged corpus reads: 18 GET(s), 4718592 byte(s)`
   - Result: Returned 30 recent OT2026 cert grants to check whether any granted OT2026 case overlaps on FAA contract formation or delegation severability.

7. `uv run fedcourts query --court scotus --docket-number "21-1138"`
   - Transfer line: `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
   - Result: Returned *Sherry Treppa, et al. v. George Hengle, et al.* (`scotus/72470455`, No. 21-1138), an analogous Fourth Circuit tribal-lending delegation/choice-of-law cert petition dismissed under Rule 46 on 2022-05-18.

8. `uv run fedcourts query --court scotus --docket-number "25-1359"`
   - Transfer line: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned *TitleMax of Virginia, Inc., et al. v. Wendy S. Spicher* (`scotus/73500260`, No. 25-1359), a consumer-lending petition denied on 2026-12-07 after 2 distributions.

## 2. CourtListener MCP (`mcp_courtlistener_search`)

1. `search(type="o", case_name="Dunn v. Global Trust Management", num_results=5)`
   - Result: 1 match — *Dunn v. Global Trust Management, LLC*, 506 F. Supp. 3d 1214 (M.D. Fla. Dec. 10, 2020), confirming the 2024 Eleventh Circuit decision cited by petitioners was not published in F.4th.

2. `search(type="o", q='"Harris v. W6LS" OR "Otoe-Missouria" "delegation" OR "Fahy v. Minto" OR "Walton v. Uprova"', filed_after="2024-01-01", num_results=15)`
   - Result: 1,959 matches (top 15 returned), including *Fahy v. Minto Development Corp.*, 722 F. Supp. 3d 784 (N.D. Ill. Mar. 14, 2024); *Walton v. Uprova Credit LLC*, 722 F. Supp. 3d 824 (S.D. Ind. Mar. 21, 2024); and the Seventh Circuit original (`171 F.4th 957`, Mar. 31, 2026) and amended (June 5, 2026) opinion clusters in *Joshua Harris v. W6LS, Inc.*, No. 24-2056.

3. `search(type="o", court="scotus", q='"Hengle" OR "Treppa" OR "Medley Opportunity" OR "CashCall" OR "StockX" OR "Bielski" OR "Global Trust Management"', filed_after="2020-01-01", num_results=15)`
   - Result: 11 matches, returning *Coinbase, Inc. v. Bielski*, 599 U.S. 736 (2023), *Smith v. Spizzirri*, 601 U.S. 472 (2024), and *Rivers v. Guerrero*, 605 U.S. 443 (2025); no SCOTUS grants or opinions on *Hengle*, *Medley Opportunity*, *StockX*, or *Global Trust Management*.

4. `search(type="o", court="ca11", q='"Global Trust Management"', filed_after="2024-01-01", num_results=5)`
   - Result: 0 indexed CA11 opinions returned.

5. `search(type="o", court=["ca7","ca4","ca3","ca2","ca9","ca6","ca11"], q='"delegation provision" AND ("tribal" OR "Rent-A-Center")', filed_after="2024-06-01", num_results=15)`
   - Result: 0 matches for that compound literal query.

6. `search(type="o", court="scotus", q='"Treppa" OR "Medley Opportunity" OR "Think Finance" OR "Plain Green" OR "Bielski" OR "Global Trust"', filed_after="2019-01-01", num_results=15)`
   - Result: 12 matches (*Coinbase, Inc. v. Bielski*, *FS Credit Opportunities Corp. v. Saba Capital Master Fund*, *Smith v. Spizzirri*), confirming no SCOTUS grants in prior tribal-lending delegation cases.

7. `search(type="o", court="ca4", docket_number="25-1439", num_results=5)`
   - Result: 1 match — *Goldman Sachs Bank USA v. Rhea Brown*, 170 F.4th 249 (4th Cir. Mar. 18, 2026), confirming OT2026 cert grant No. 25-1408 involves FAA arbitration vs. Bankruptcy Code automatic-stay adversary proceedings rather than contract formation or delegation severability.

8. `search(type="o", court="ca9", docket_number="24-1036", num_results=5)`
   - Result: 1 match — *Sodha v. Golubowski*, 154 F.4th 1019 (9th Cir. Aug. 29, 2025), confirming OT2026 cert grant No. 25-944 (*Robinhood Markets v. Sodha*) involves securities disclosures rather than arbitration.

9. `search(type="d", court="ca7", party_name="Minto Development", num_results=10)`
   - Result: 0 CA7 RECAP dockets returned (confirming no pending Seventh Circuit companion appeal in *Fahy*).

10. `search(type="d", court="ca7", party_name="Uprova Credit", num_results=10)`
    - Result: 0 CA7 RECAP dockets returned (confirming no pending Seventh Circuit companion appeal in *Walton*).

## 3. Web Search MCP (`mcp_websearch_web_search`)

1. `web_search(query='"Dunn v. Global Trust Management" "11th Cir" certiorari OR F.4th', max_results=5)`
   - Result: Returned general 11th Cir. trust/cert references; confirmed *Dunn* (2024 WL 4379966) has no published F.4th reporter citation or cert grant.

2. `web_search(query='"Treppa v. Hengle" OR "Medley Opportunity Fund" "certiorari" tribal arbitration', max_results=5)`
   - Result: Returned *Hengle v. Treppa*, 19 F.4th 324 (4th Cir. 2021), scholarship on tribal arbitration separability, and supremecourt.gov docket summaries for *Treppa v. Hengle* (No. 21-1138) and *Asner v. Hengle* (No. 21-1132), showing both presented tribal choice-of-law / delegation-severability questions and were dismissed under Rule 46 on May 18, 2022.

3. `web_search(query='"Coinbase" "Bielski" "87 F.4th 1003" certiorari', max_results=5)`
   - Result: Returned CourtListener and law-review citations to *Bielski v. Coinbase, Inc.*, 87 F.4th 1003 (9th Cir. 2023), showing no subsequent cert grant on the Ninth Circuit's delegation specificity ruling.

4. `web_search(query='"Treppa v. Hengle" OR "Medley Opportunity Fund II" "S. Ct."', max_results=5)`
   - Result: Returned Fourth Circuit *Hengle* opinion excerpts synthesizing Third and Fourth Circuit tribal-lending delegation decisions (*Williams*, *Gibbs*, *Dillon*, *Hayes*).

5. `web_search(query='"Global Trust Management" "Parnell" "delegation" 2024 OR 2025', max_results=5)`
   - Result: Returned unrelated corporate directory pages and no subsequent cert history for *Dunn*.
