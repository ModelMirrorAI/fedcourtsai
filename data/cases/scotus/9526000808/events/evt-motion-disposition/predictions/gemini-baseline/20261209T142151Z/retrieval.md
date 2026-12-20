# Retrieval Log

All external and corpus lookups performed beyond the provisioned files under `data/cases/scotus/9526000808/` and `metrics/statpack.{md,json}`:

## 1. Local `fedcourts` CLI Lookups

1. **Path resolution and CLI help check (no corpus transfer):**
   - Command: `uv run fedcourts paths --court "scotus" --docket "9526000808" --event "evt-motion-disposition" --role predictor` and `uv run fedcourts query --help`
   - Transfer line: none (local CLI metadata/help only).
   - Returned: Verified `case_id` (`scotus/9526000808`), event path, and `fedcourts query` flags.

2. **Recent OT2026 SCOTUS resolved priors:**
   - Command: `uv run fedcourts query --court scotus --era 2020s --limit 10`
   - Transfer line: `ranged corpus reads: 11 GET(s), 2883584 byte(s)`
   - Returned: 10 recent OT2026 resolved SCOTUS docket rows (denied certiorari petitions from December 2026 conferences) for recent docket context.

3. **Recent OT2026 SCOTUS granted priors (including granted substantive applications):**
   - Command: `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 10`
   - Transfer line: `ranged corpus reads: 33 GET(s), 8650752 byte(s)`
   - Returned: 10 recent OT2026 granted SCOTUS rows, including three granted substantive stay applications (`26A560` *Mullin v. Friends of the Ruidosa Church*, `26A512` *Scanlan v. Coalition for Open Democracy*, and `26A476` *Federal Communications Commission v. Brown*), confirming that recent stay grants involved federal or state government applicants referred to the full Court with amicus filings.

## 2. CourtListener MCP Lookups (Citation & Collateral-Docket Verification for `ocr_derived: true` Filing)

No search was run for SCOTUS docket `26A808` or its disposition. Lookups were strictly restricted to verifying citations and pre-submission collateral federal district court proceedings referenced in the OCR-derived application (`application.txt`):

1. **`mcp_courtlistener_search` (RECAP docket verification):**
   - Parameters: `type="d"`, `court="wawd"`, `docket_number="2:26-cv-00295"`, `fields=["caseName", "docketNumber", "dateFiled", "dateTerminated", "cause", "natureOfSuit", "assignedTo"]`, `num_results=5`
   - Returned (`query_id="80e4a4d3"`, `count=1`): *Huffman v. State of Washington*, No. `2:26-cv-00295` (W.D. Wash., filed `2026-01-22`, assigned to Judge Richard A. Jones), confirming the collateral federal lawsuit referenced in `application.txt` (with a field-name warning that `suitNature` replaces `natureOfSuit`).

2. **`mcp_courtlistener_search` (Washington mandamus citation check — first attempt):**
   - Parameters: `type="o"`, `citation="195 Wn.2d 879"`, `fields=["caseName", "citation", "dateFiled", "court"]`, `num_results=5`
   - Returned (`query_id="350305e3"`, `count=0`): 0 results due to `Wn.2d` vs. `Wash. 2d` reporter abbreviation.

3. **`mcp_courtlistener_search` (U.S. Reports citation check — *DeShaney*):**
   - Parameters: `type="o"`, `citation="489 U.S. 189"`, `fields=["caseName", "citation", "dateFiled", "court"]`, `num_results=5`
   - Returned (`query_id="fc21d173"`, `count=6`): Verified *DeShaney v. Winnebago County Department of Social Services*, `489 U.S. 189` (1989).

4. **`mcp_courtlistener_search` (U.S. Reports citation check — *Troxel*):**
   - Parameters: `type="o"`, `citation="530 U.S. 57"`, `fields=["caseName", "citation", "dateFiled", "court"]`, `num_results=5`
   - Returned (`query_id="ef32a855"`, `count=18`): Verified *Troxel v. Granville*, `530 U.S. 57` (2000).

5. **`mcp_courtlistener_search` (Washington mandamus citation check — by case name and court):**
   - Parameters: `type="o"`, `court="wash"`, `case_name="Colvin v. Inslee"`, `fields=["caseName", "citation", "dateFiled", "court"]`, `num_results=5`
   - Returned (`query_id="664d7c42"`, `count=1`): Verified *Colvin v. Inslee*, `195 Wash. 2d 879`, `467 P.3d 953` (Wash. July 23, 2020), cited in the Washington Supreme Court Deputy Commissioner's July 31, 2026 dismissal ruling (Appendix C).

## 3. Web Searches

None.
