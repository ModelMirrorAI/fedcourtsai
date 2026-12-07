# Retrieval Log

All lookups conducted beyond the provisioned case inputs (`data/cases/scotus/9026000662/`) are recorded below. No lookup sought this case's disposition or any third-party forecast.

## 1. Corpus Lookups (`fedcourts query`)

1. **`uv run fedcourts query --court scotus --docket-number 26-518`**
   - Transfer: `ranged corpus reads: 20 GET(s), 5242880 byte(s)`
   - Purpose: Inspect SCOTUS docket No. 26-518 (*Donald J. Trump, et al. v. Hillary R. Clinton, et al.*), cited in the petition (pp. 4, 23–24) as a related pending petition on inherent-power sanctions.
   - Result: Returned 1 row (`scotus/9026000518`, filed `2026-10-19`, `originating_court: ca11`, `distributed_for_conference: 2026-11-06`, `distribution_count: 1`, `disposition: null`, `salience_score: 0.0309`, `salience_version: sal-v10`, `last_live_polled: 2026-11-30`).

2. **`uv run fedcourts query --court scotus --citation "581 U.S. 101" --limit 5`**
   - Transfer: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Purpose: Check corpus metadata for *Goodyear Tire & Rubber Co. v. Haeger*, 581 U.S. 101 (2017).
   - Result: Returned 0 rows with note explaining only 195 SCOTUS rows in the corpus carry parallel reporter citations in the `citations` column.

3. **`uv run fedcourts query --court scotus --era 2020s --limit 10`**
   - Transfer: `ranged corpus reads: 6 GET(s), 1507328 byte(s)`
   - Purpose: Retrieve recent 2020s SCOTUS resolved priors in the corpus to verify schema fields and recent cert/application dispositions.
   - Result: Returned 10 recent 2020s SCOTUS rows (primarily late-2026 cert denials and emergency applications).

4. **`uv run fedcourts query --court scotus --docket-number 24-880`**
   - Transfer: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Purpose: Inspect prior SCOTUS cert petition arising out of the same Highland Capital / NexPoint bankruptcy litigation (*NexPoint Asset Management, L.P. v. Highland Capital Management, L.P.*, No. 24-880).
   - Result: Returned 1 row (`scotus/72487155`, `originating_court: ca5`, filed `2025-02-18`, `distributed_for_conference: 2025-03-21`, `distribution_count: 1`, `disposition: denied`, `date_cert_denied: 2025-03-24`, `salience_score: 0.0337`, `salience_version: sal-v10`).

5. **`uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 5`**
   - Transfer: `ranged corpus reads: 23 GET(s), 6029312 byte(s)`
   - Purpose: Inspect recent 2020s granted SCOTUS cert rows as positive comparators (relist counts, CVSG presence, and salience scores on granted dockets).
   - Result: Returned 5 recent 2020s granted SCOTUS rows.

## 2. CourtListener MCP Lookups

1. **`mcp_courtlistener_call_endpoint` (`endpoint_id: "docket-entries"`, `query: {"docket": 71773068, "fields": ["entry_number", "date_filed", "description"], "order_by": "-entry_number"}`, `num_results: 20`)**
   - Purpose: Verify the post-judgment rehearing and mandate entries on the originating Fifth Circuit docket (No. 25-11185, CourtListener docket `71773068`), since `lower-court-docket.txt` noted an en banc rehearing petition filed September 30, 2026 with `disposition: not found`.
   - Result: Returned 20 entries (of 54 total), confirming Entry 91 (`2026-10-02`) gave notice that no action would be taken on the en banc rehearing petition because it was untimely, Entry 90 (`2026-10-02`) denied NexPoint's motion to recall and stay the mandate, Entry 102 (`2026-10-16`) denied reconsideration of that order, and Entry 103 (`2026-11-23`) recorded the notice of filing of the cert petition in No. 26-662.

2. **`mcp_courtlistener_search` (`type: "o"`, `court: "scotus"`, `case_name: "Highland Capital Management"`, `num_results: 10`)**
   - Purpose: Identify prior Supreme Court certiorari dispositions involving Highland Capital Management and NexPoint entities.
   - Result: Returned 5 results, confirming prior cert denials in *NexPoint Asset Management v. Highland Capital Management*, No. 24-880, 145 S. Ct. 1435 (Mar. 24, 2025); *Highland Capital Management v. NexPoint Advisors*, No. 22-631, 143 S. Ct. 2454 (May 15, 2023); and *NexPoint Advisors v. Highland Capital Management*, No. 22-669, 143 S. Ct. 2455 (May 15, 2023).

3. **`mcp_courtlistener_search` (`type: "o"`, `citation: "851 F.3d 1218"`, `num_results: 5`)**
   - Purpose: Verify citation and citation count of *Purchasing Power, LLC v. Bluestem Brands, Inc.*, 851 F.3d 1218 (11th Cir. 2017), relied upon in Question Presented 1.
   - Result: Returned 1 result (*Purchasing Power, LLC v. Bluestem Brands, Inc.*, 851 F.3d 1218 (11th Cir. Mar. 20, 2017), `citeCount: 315`).

4. **`mcp_courtlistener_search` (`type: "o"`, `citation: "602 F.3d 742"`, `num_results: 5`)**
   - Purpose: Verify citation and citation count of *BDT Products, Inc. v. Lexmark International, Inc.*, 602 F.3d 742 (6th Cir. 2010), relied upon in Question Presented 1.
   - Result: Returned 3 results, including *BDT Products, Inc. v. Lexmark International, Inc.*, 602 F.3d 742 (6th Cir. Apr. 21, 2010), `citeCount: 97`.

5. **`mcp_courtlistener_search` (`type: "o"`, `court: "ca11"`, `case_name: "Trump v. Clinton"`, `num_results: 5`)**
   - Purpose: Identify the Eleventh Circuit opinion underlying pending SCOTUS petition No. 26-518 (*Trump v. Clinton*).
   - Result: Returned 1 result (*Donald Trump v. Hillary Clinton*, No. 23-13177, 161 F.4th 671 (11th Cir. Nov. 26, 2025)).

## 3. Web Lookups

1. **`web_fetch` (`https://www.supremecourt.gov/docket/docketfiles/html/public/26-518.html` and `https://www.supremecourt.gov/search.aspx?filename=/docket/docketfiles/html/public/26-518.html`)**
   - Purpose: Check the official Supreme Court docket proceedings for related petition No. 26-518 (*Trump v. Clinton*) to see whether the response requested on October 27, 2026 had been filed or acted upon.
   - Result: Confirmed that in No. 26-518, respondents waived on October 19, 2026; the Court distributed the petition on October 21 for the November 6 conference and requested a response on October 27 (due November 27); respondents filed their brief in opposition on November 13, 2026; and the Federal respondent submitted a letter on November 24, 2026, with no grant or disposition entered.
