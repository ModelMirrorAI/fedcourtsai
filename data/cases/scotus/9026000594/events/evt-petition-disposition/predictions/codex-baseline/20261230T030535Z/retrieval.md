# Sources beyond the provisioned record

## Local references and corpus

- `uv run fedcourts paths --court scotus --docket 9026000594 --event evt-petition-disposition --role predictor` confirmed the event path. `uv run fedcourts query --help` gave the available filters. Neither printed a transfer line.
- Read metrics/statpack.md for modern cert dispositions, originating courts, paid relists, invitations, amicus counts and Term and band tables. Pooled prior Term classes and reached counts from metrics/statpack.json.
- `uv run fedcourts query --court scotus --merits-judgment any --case-name 'Hippocratic' --limit 3` returned FDA and Danco v. Alliance for Hippocratic Medicine, the paired petitions cited by Citibank.
  `ranged corpus reads: 120 GET(s), 31457280 byte(s)`
- Repeated `uv run fedcourts query --court scotus --merits-judgment any --case-name 'Hippocratic' --limit 3` with local output filtering to check dates and counts. Nos. 23-235 and 23-236 from Fifth Circuit 23-10362 each showed one distribution, grant December 13, 2023 and merits decision June 13, 2024.
  `ranged corpus reads: 117 GET(s), 30670848 byte(s)`

## CourtListener MCP

The following list includes unsuccessful attempts and retries. Searches were opinion searches unless marked RECAP.

1. Search SCOTUS for Department of Education v. California after January 1, 2025. Two records, including combined opinion 11243445.
2. Search SCOTUS for National Institutes of Health v. American Public Health after January 1, 2025. No results.
3. Search Fourth Circuit for Solutions in Hometown Connections. Found lead opinion 11588628.
4. Search D.D.C. for Climate United Fund v. Citibank before April 20, 2025. No results.
5. Search SCOTUS for American Public Health in August 2025. No results.
6. Search D.D.C. for Climate United before May 1, 2025 with published and unpublished results. Eight hits, no usable match among the three returned.
7. Search Fourth Circuit for Sustainability Institute after January 1, 2026. Found combined opinion 11244704 and lead opinion 11587193.
8. Read document 11243445. HTTP 429.
9. Read document 11588628. HTTP 429.
10. Read document 11244704. HTTP 429.
11. Search SCOTUS for “grants” with August 20–23, 2025 date bounds to locate NIH. HTTP 429.
12. Search D.D.C. for Citibank with April 14–21, 2025 date bounds. HTTP 429.
13. Retry read of 11243445. HTTP 429.
14. Retry read of 11243445. Retrieved *Department of Education v. California*, including the reasons for staying the payment order at 650–52.
15. Retry D.D.C. Citibank search as in item 12. HTTP 429.
16. Retry SCOTUS grants search as in item 11. HTTP 429.
17. Search documents 11588628 and 11244704 for “payments” in one call. The first returned the freeze notice excerpt, the second had no text.
18. Read 11588628. *Solutions* addressed a request to restore reimbursement funding and affirmed denial of preliminary relief.
19. Read 11587193. *Sustainability Institute* discussed continued grant payments and vacated injunctive relief.
20. Retry D.D.C. Citibank search as in item 12. No results.
21. Retry SCOTUS grants search as in item 11. No results.
22. Search RECAP for D.D.C. 1:25-cv-00698, entry dates April 15–17, 2025. Matched the docket with minute entries.
23. Repeat that RECAP search with available documents only. Returned documents 75–77.
24. Repeat the date and docket search with description “memorandum opinion”. Returned documents 80, 82 and 89, including the 39-page memorandum.
25. Read RECAP document 436668118, ECF 89, April 16, 2025. Checked the jurisdictional distinction, analysis of the bank's obligations and equitable findings missing from the capped appendix.

No web searches.
