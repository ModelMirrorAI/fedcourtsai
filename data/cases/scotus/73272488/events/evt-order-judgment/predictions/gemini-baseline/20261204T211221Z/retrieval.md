# Retrieval Log

Mode: `forward` (`opened_at: 2026-12-04`, `snapshot_date: 2026-12-04`, `cutoff: null`). No search was made for any forecast or post-grant disposition of this case (certiorari was granted on the snapshot date, December 4, 2026).

## 1. `fedcourts query` Calls (Corpus Priors and Related Petition Check)

1. `uv run fedcourts query --court scotus --citation "589 U.S. 169"`
   - Stderr: `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
   - Result: 0 rows returned (CLI note explained that `--citation` matches only a case's own parallel cites on the 195 SCOTUS rows carrying citations in the corpus, recommending CourtListener MCP for precedent lookup).
2. `uv run fedcourts query --court scotus --citation "577 U.S. 237"`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: 0 rows returned (same citation-column coverage note).
3. `uv run fedcourts query --court scotus --era roberts --disposition reversed --limit 10`
   - Stderr: CLI validation error (`Unknown disposition 'reversed'; choose one of: granted, denied, granted-in-part, gvr, summary-reversal, dismissed, withdrawn, other`). No corpus reads performed.
4. `uv run fedcourts query --court scotus --disposition granted --era 2020s --limit 15`
   - Stderr: `ranged corpus reads: 42 GET(s), 10878976 byte(s)`
   - Result: Returned 15 recent 2020s granted SCOTUS docket rows (including `scotus/73272488` at the top and 14 prior 2020s granted priors).
5. `uv run fedcourts query --court scotus --docket-number 25-6344`
   - Stderr: (suppressed/truncated in combined shell output; re-run cleanly in call #7 below).
6. `uv run fedcourts query --court scotus --originating-court ca3 --disposition granted --limit 15`
   - Stderr: CLI validation error (`No such option: --originating-court`). No corpus reads performed.
7. `uv run fedcourts query --court scotus --docket-number 25-6344 --include-open`
   - Stderr: `ranged corpus reads: 0 GET(s), 0 byte(s)`
   - Result: Returned 1 row (`scotus/73282036`, *Ralph Kevin Tovar v. United States*, No. 25-6344, originating from CA11, cited on p. 11 of the SG's BIO in *Abrams*; confirmed `disposition: "denied"` on `2026-05-18` after 2 distributions).

## 2. CourtListener MCP Calls (Precedent and Lower-Court Context)

1. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""Holguin-Hernandez" OR "Greer v. United States" OR "Musacchio v. United States" OR "Puckett v. United States" OR "Rule 29" "plain error""`, `num_results=10`)
   - Result: Returned SCOTUS opinions including *Holguin-Hernandez v. United States*, 589 U.S. 169 (2020) (`opinion_id: 4510466`), and *Musacchio v. United States*, 577 U.S. 237 (2016) (`opinion_id: 3171723`).
2. `mcp_courtlistener_read_document` (`opinion_id=4510466`)
   - Result: Full text of *Holguin-Hernandez v. United States*, 589 U.S. 169 (2020), including Justice Breyer's unanimous opinion on Fed. R. Crim. P. 51(b) and vacatur/remand disposition, and Justice Alito's concurrence (joined by Justice Gorsuch) distinguishing general preservation from unraised particular arguments.
3. `mcp_courtlistener_search_document` (`opinion_id=3171723`, `query="Rule 29"`)
   - Result: 0 literal matches for `"Rule 29"` in *Musacchio v. United States*, 577 U.S. 237 (2016).
4. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q="("Rule 47" OR "Rule 51(b)" OR "Rule 29") AND ("preserve" OR "specificity" OR "particularity" OR "plain error")"`, `num_results=10`)
   - Result: Returned 21 SCOTUS matches including *Henderson v. United States*, 568 U.S. 266 (2013) (6–3; Scalia, Thomas, Alito, JJ., dissenting on Rule 52(b) preservation).
5. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""Dupree v. Younger" OR "Smith v. Massachusetts" OR "Bloate v. United States" OR "Unitherm Food""`, `num_results=10`)
   - Result: Returned SCOTUS opinions including *Dupree v. Younger*, 598 U.S. 729 (2023) (`opinion_id: 9397382`), *Bloate v. United States*, 559 U.S. 196 (2010), *Smith v. Massachusetts*, 543 U.S. 462 (2005), and *Unitherm Food Systems, Inc. v. Swift-Eckrich, Inc.*, 546 U.S. 394 (2006).
6. `mcp_courtlistener_search` (`type="o"`, `court="ca3"`, `q=""United States v. Abrams" "24-1998""`, `num_results=5`)
   - Result: 0 search index hits (panel composition—Judges Bibas, Scirica, and Smith, opinion by Judge Smith—was already present directly in provisioned `decision-below.txt`).
7. `mcp_courtlistener_search_document` (`opinion_id=4510466`, `query="remanded"`)
   - Result: 1 match confirming the exact judgment formula in *Holguin-Hernandez* ("The judgment of the Court of Appeals is vacated, and the case is remanded for further proceedings consistent with this opinion.").
8. `mcp_courtlistener_search` (`type="o"`, `court="scotus"`, `q=""Davis v. United States" "589 U.S. 345" OR "Molina-Martinez v. United States" OR "Ciminelli v. United States" OR "Dubin v. United States""`, `num_results=8`)
   - Result: Returned SCOTUS opinions including *Davis v. United States*, 589 U.S. 345 (2020) (`opinion_id: 4518658`).
9. `mcp_courtlistener_read_document` (`opinion_id=4518658`)
   - Result: Full text of *Davis v. United States*, 589 U.S. 345 (2020) (per curiam), vacating and remanding the Fifth Circuit's extratextual criminal-preservation barrier under Rule 52(b).
10. `mcp_courtlistener_search_document` (`opinion_id=9397382`, `query="remand"`)
    - Result: 1 match confirming the exact judgment formula in *Dupree v. Younger*, 598 U.S. at 738 ("We therefore vacate the judgment of the Court of Appeals and remand the case for further proceedings consistent with this opinion.").

## 3. Web Searches

None attempted.
