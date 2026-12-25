# Retrieval Log — `scotus/9026000463` (`evt-petition-disposition`)

Mode: `forward` (`snapshot_date: 2026-12-25`). No query was made on this case's own caption or docket (`26-463` / `9026000463`) beyond the provisioned record; all external lookups targeted companion/pending petitions and Supreme Court precedents cited in the provisioned briefs.

## 1. Corpus Queries (`fedcourts query`)

1. `uv run fedcourts query --court scotus --docket-number 25-6911`
   - Transfer: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Result: 1 row — *Gregory W. Pheasant v. United States* (`scotus/73283248`, No. 25-6911, noted as pending in SG BIO p. 7 n.`*`), showing `disposition: "denied"`, `date_cert_denied: "2026-12-07"`, `distribution_count: 7`, and 7 amicus counsel entries.
2. `uv run fedcourts query --court scotus --docket-number 25-7141`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm cache)
   - Result: 1 row — *Thomas Keller v. United States* (`scotus/73284457`, No. 25-7141, noted as pending in SG BIO p. 7 n.`*`), showing `disposition: "denied"`, `date_cert_denied: "2026-12-07"`, `distribution_count: 7`.
3. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Learning Resources"`
   - Transfer: `ranged corpus reads: 35 GET(s), 9175040 byte(s)`
   - Result: 1 row — *Learning Resources, Inc. v. Trump* (`scotus/9024001287`, No. 24-1287), `merits_judgment: "affirmed-in-part-reversed-in-part"` (with consolidated *Trump v. V.O.S. Selections, Inc.*).
4. `uv run fedcourts query --court scotus --merits-judgment any --case-name "Consumers' Research"`
   - Transfer: `ranged corpus reads: 0 GET(s), 0 byte(s)` (warm cache)
   - Result: 2 rows — *Federal Communications Commission v. Consumers' Research* (`scotus/9024000354`, No. 24-354) and *Schools, Health & Libraries Broadband Coalition v. Consumers' Research* (`scotus/9024000422`, No. 24-422), `merits_judgment: "reversed"`, decided `2025-06-27`.
5. `uv run fedcourts query --court scotus --judge Hardiman --judge Krause --judge Freeman --limit 5`
   - Transfer: `ranged corpus reads: 748 GET(s), 196083712 byte(s)`
   - Result: 0 rows (checked for any companion filing citing those judges; live-channel SCOTUS rows carry empty `judges`).
6. `uv run fedcourts query --court scotus --citation "645 F.3d 564" --citation "73 F.4th 1077" --citation "684 F.3d 331" --limit 5`
   - Transfer: `ranged corpus reads: 7 GET(s), 1835008 byte(s)`
   - Result: 0 rows with coverage note (`--citation` matches a SCOTUS row's own parallel cites rather than cases citing circuit opinions).

## 2. CourtListener MCP Calls

1. `mcp_courtlistener_search(type="o", court="scotus", case_name="Learning Resources v. Trump", num_results=5, fields=[...])`
   - Returned 8 cluster matches for *Learning Resources, Inc. v. Trump*, 607 U.S. 229 (decided Feb. 20, 2026, No. 24-1287), including `cluster_id=11454513` (`opinion_id=12141096`), `cluster_id=10799354` (`opinion_id=11266028`), and `cluster_id=11449473` (sub-opinions `12133739`–`12133745`).
2. `mcp_courtlistener_search(type="o", court="scotus", case_name="Consumers' Research", num_results=5, fields=[...])`
   - Returned 11 cluster matches including *FCC v. Consumers' Research*, 606 U.S. 656 (decided June 27, 2025, No. 24-354, `cluster_id=10776820`, sub-opinions `11545614`–`11545617`).
3. `mcp_courtlistener_search(type="o", court="scotus", case_name="Pheasant v. United States", num_results=5, fields=[...])`
   - Returned 0 matches under exact `case_name` filter.
4. `mcp_courtlistener_search(type="o", court="scotus", case_name="Keller v. United States", filed_after="2026-01-01", num_results=5, fields=[...])`
   - Returned 0 matches.
5. `mcp_courtlistener_search_document(opinion_id=[12133739, 12133743, 11545616], query="foreign", snippet_size=400)`
   - `12133739` and `12133743` returned `"No text is available for this document."`
   - `11545616` (*FCC v. Consumers' Research*, Kavanaugh, J., concurring, 606 U.S. at 706) returned 5 matches explaining that in the national-security and foreign-policy realms, the nondelegation doctrine plays an even more limited role in light of the President's Article II responsibilities.
6. `mcp_courtlistener_search_document(opinion_id=[12141096, 11266028], query="nondelegation", snippet_size=400)`
   - `12141096` returned `"No text is available for this document."`
   - `11266028` (*Learning Resources, Inc. v. Trump*, Feb. 20, 2026 combined slip opinion) returned 47 matches (20 shown), including Justice Gorsuch's concurrence (recognizing nondelegation may speak with less force where Congress and the President enjoy overlapping foreign-affairs authority) and Justice Thomas's dissent (stating that power over foreign commerce was not within core legislative power and the nondelegation doctrine does not apply to delegations of power to make rules governing private conduct in foreign trade).
7. `mcp_courtlistener_search(type="o", court="scotus", docket_number="25-6911", num_results=5, fields=[...])`
   - Returned 0 matches (CourtListener slip-opinion docket number indexed with en-dash `25–6911`).
8. `mcp_courtlistener_search(type="o", court="scotus", docket_number="25-7141", num_results=5, fields=[...])`
   - Returned 0 matches.
9. `mcp_courtlistener_get_endpoint_item(endpoint_id="clusters", item_id=11301775, fields=["id", "case_name", "date_filed", "sub_opinions"])`
   - Returned *Pheasant v. United States* (`date_filed: "2026-12-07"`, `sub_opinions: [".../opinions/11946374/"]`).
10. `mcp_courtlistener_read_document(opinion_id=11946374)`
    - Read full text (16,595 chars) of Justice Gorsuch's solo dissent from the denial of certiorari in *Gregory W. Pheasant v. United States*, No. 25–6911, 610 U.S. ____ (Dec. 7, 2026).

## 3. Web Search MCP Calls (`websearch`)

1. `mcp_websearch_web_search(query=""Pheasant v. United States" "25-6911"", max_results=5)`
   - Returned 5 results (amici briefs on supremecourt.gov and the December 7, 2026 slip opinion `25-6911_9ol1.pdf` showing Justice Gorsuch dissenting from the denial of certiorari).
2. `mcp_websearch_web_search(query=""25-6911_9ol1" OR ("Pheasant v. United States" "dissenting from the denial")", max_results=5)`
   - Returned 5 results, identifying CourtListener cluster `11301775` for *Pheasant v. United States* and confirming no separate writing existed for *Keller v. United States* (No. 25-7141).
