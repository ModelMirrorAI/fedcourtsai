## Corpus and base rates

I consulted the modern cert, circuit, paid relist, CVSG, amicus, Term and sal-v10 tables in `metrics/statpack.md` and the Term, fee and reached counts in `metrics/statpack.json`. I ran `uv run fedcourts paths --court scotus --docket 9026000463 --event evt-petition-disposition --role predictor` to locate the event and `uv run fedcourts query --help` for filter syntax. Neither printed a transfer count.

- `uv run fedcourts query --court scotus --docket-number 25-6911` returned *Gregory W. Pheasant v. United States*, seven distributions, denied December 7, 2026.
  `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-7141` returned *Thomas Keller v. United States*, seven distributions, denied December 7, 2026.
  `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## CourtListener MCP

All searches used the opinions collection. Numbers below identify opinions.

1. `search` for Amirnazmi in ca3 found *United States v. Amirnazmi*, 216684.
2. `search` for Shih in ca9 in 2023 found *United States v. Yi-Chi Shih*, 11673171.
3. `search` for Learning Resources in scotus returned the preliminary print 12141096, a revision and the parallel reporter version including lead opinion 12133738.
4. `search` for Consumers' Research in scotus in June 2025 returned two rehearing entries and *FCC v. Consumers' Research*, 11243407.
5. `search_document` for “intelligible principle” in 216684 and 11673171 found *Amirnazmi*'s discussion of criminal delegation and no literal match in *Shih*.
6. `search_document` for “does not authorize” in 12141096 reported no text available.
7. `search_document` for “boundaries” in 11243407 returned the Court's formulation and application of the delegation test.
8. `search_document` for “every Circuit” in 11673171 found *Shih*'s account of statutory constraints and circuit agreement.
9. `search_document` for “does not authorize” in 12133738 returned the holding on tariffs.
10. `search` for Pheasant in scotus between December 1 and 10, 2026, published and relating-to orders, found 11946374.
11. `read_document` on 11946374 returned Justice Gorsuch's dissent from denial in full, including the discussion of criminal penalties and *Touby*.
12. `search` for Touby in scotus in the first half of 1991 located *Touby v. United States*, lead opinion 9102693.
13. `search` for Arch Trading in ca4 found *United States v. Arch Trading Company*, 601808.
14. `search_document` for “criminal sanctions” in 9102693 and 601808 located the question of heightened scrutiny in both opinions.
15. `search_document` for “greater” in 9102693 and 601808 returned the passage reserving that question in *Touby* and its quotation in *Arch Trading*.
16. `search` for Keller in scotus between December 1 and 10, 2026, published and relating-to orders, returned no matching opinion.
17. `search_document` for “unconstitutional delegation” in 601808 returned no literal match.
18. `read_document` on 601808, chunks 2 and 3 of size 8000, returned the Fourth Circuit's analysis of IEEPA's safeguards under *Touby*.

No web searches.
