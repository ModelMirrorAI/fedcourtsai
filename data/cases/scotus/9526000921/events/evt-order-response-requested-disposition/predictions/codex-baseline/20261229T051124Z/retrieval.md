# Retrieval record

## Local and corpus tools

- `uv run fedcourts paths --court scotus --docket 9526000921 --event evt-order-response-requested-disposition --role predictor` confirmed the case and event paths.
- Read the interim applications and applicant class tables in `metrics/statpack.md` and summed OT2016–25 finer and request counts in `metrics/statpack.json`.
- `uv run fedcourts query --help` returned the available structured filters.
- `uv run fedcourts query --court scotus --docket-number 24A910` returned two rows for the same Department of Education v. California application, treated as one prior. Filed and response requested March 26, 2025, referred, one amicus, granted April 4.
  - `ranged corpus reads: 22 GET(s), 5767168 byte(s)`

## CourtListener MCP

Each numbered item is one call. Dates are the after and before filters for opinions or RECAP entries. The lower-court materials concern the proceedings before HUD applied here.

1. Opinion search, rid, National Alliance to End Homelessness, November 17–December 15, 2026. No results.
2. Opinion search, ca1, National Alliance, 26-2354, before December 25, 2026. No results.
3. Opinion search, scotus, League of Women Voters, after January 1, 2026. Two versions of DHS v. League of Women Voters, 26A308.
4. Opinion search, scotus, Department of Education v. California, 24A910. Two versions of the April 4, 2025 decision.
5. `read_document` opinion 12141032. League stay opinion and dissent, including treatment of review and irreparable harm.
6. `read_document` opinion 11243445. Education grant payment stay and separate writings.
7. RECAP search, rid, 26-cv-436, November 18–December 7, 2026. Docket 73568402, appeal number and interim scheduling orders.
8. RECAP search, ca1, 26-2354, before December 24, 2026. Docket 75244401, opening entries and emergency motion.
9. Opinion search, rid, `"Tier 2" AND "CoC"`, November 15–December 15, 2026. No results.
10. RECAP search, rid, 26-cv-436, November 19–21. Notices and judgment entry referencing the memorandum.
11. RECAP search, rid, 26-cv-436, December 3–5, available only. Waiver of reply, counsel motion and enforcement response.
12. RECAP search, ca1, 26-2354, December 20–22. Cicero Institute coalition amicus entry, expedited schedule and stay order.
13. RECAP search, ca1, 26-2355, December 8–20, available only. States’ supplemental response.
14. RECAP search, rid, 26-cv-436, November 20–21, description ORDER, available only. Located ECF 50.
15. RECAP search, rid, 26-cv-436, December 4–5, description ORDER, available only. Located ECF 65.
16. `read_document` RECAP 505972610. First Circuit December 21 order denying a stay and expediting argument.
17. `read_document` RECAP 505628692. States’ December 16 supplement on first-quarter protection and later risks.
18. RECAP search, ca1, 26-2354, December 2–16, description response, available only. December 7, 11 and 16 responses.
19. `read_document` RECAP 502340632. November 20 district court ruling, especially pp. 9–18, 29–31, 40–43 and 57–59.
20. `read_document` RECAP 503912384. December 4 stay denial, modified deadlines and reports.
21. `read_document` RECAP 505429076. NAEH December 16 supplement on renewals and conditional awards.
22. Opinion search, scotus, Brown, October 13–15, 2026. Two copies of FCC v. Brown, 26A476.
23. `read_document` RECAP 505001850. December 11 NAEH opposition in the First Circuit, especially pp. 10–14 and 17–23.
24. `read_document` opinion 12105603. FCC v. Brown on the 48-hour agency deadline and absence of a statutory timetable.
25. RECAP search, rid, 26-cv-436, December 21–27. No results. Drew no inference about compliance.
26. Opinion search, scotus, National Institutes of Health, August 1–September 1, 2025. HTTP 429 rate limit. No material used from this search.

No web searches.
