# Retrieval record

I ran `uv run fedcourts paths --court scotus --docket 9526000921 --event evt-motion-disposition --role predictor` twice to resolve and confirm the event path. I read `uv run fedcourts query --help` for filter syntax and the interim sections of `metrics/statpack.md` and `metrics/statpack.json` for the OT2016–25 pool and applicant split.

`uv run fedcourts query --court scotus --docket-number 24A910`

`ranged corpus reads: 22 GET(s), 5767168 byte(s)`

Two rows represented the same Department of Education v. California application. Both showed a March 26, 2025 response request, referral, one amicus and an April 4 grant. I used it once.

## CourtListener MCP

Each row records one call. Dates in search descriptions are the supplied lower and upper date filters. Document numbers for reads are CourtListener IDs.

| Call | Query or document | Result used |
| --- | --- | --- |
| 1. Opinion search | rid, National Alliance to End Homelessness, 2026-11-16 to 2026-12-23 | No results |
| 2. RECAP search | rid, 26-cv-436, 2026-11-19 to 2026-11-21 | Docket 73568402, notice and judgment entry |
| 3. Opinion search | scotus, Department of Education v. California, 2025-04-01 to 2025-04-06 | Two versions of 24A910 |
| 4. Opinion search | scotus, League of Women Voters, 2026-01-01 to 2026-12-21 | Two results for DHS v. League of Women Voters |
| 5. Read opinion | 12141032 | Federal program stay, review prospects, harm and dissent |
| 6. Read opinion | 11243445 | Education grants, recoverability and separate writings |
| 7. RECAP search | rid, 26-cv-436, 2026-11-19 to 2026-11-21, available, set-aside | November 20 memorandum, ECF 50 |
| 8. RECAP search | rid, 26-cv-436, 2026-12-03 to 2026-12-06, available | Supplemental record and opposition to enforcement |
| 9. Read RECAP | 502340632 | November 20 judgment reasoning, tier rules and remedy |
| 10. RECAP search | rid, 26-cv-436, document 65 | December 4 order |
| 11. RECAP search | ca1, 26-2354, 2026-12-20 to 2026-12-23 | Joint order, expedited briefing and amicus filing |
| 12. Read RECAP | 503912384 | December 4 denial and revised deadlines |
| 13. Read RECAP | 505972610 | December 21 stay denial, argument date and leave for amici |
| 14. RECAP search | rid, 26-cv-436, 2026-12-21 to 2026-12-27 | No results |
| 15. Opinion search | scotus, Brown, 2026-10-13 to 2026-10-15 | Two results including FCC v. Brown |
| 16. RECAP search | ca1, 26-2354, 2026-12-07 to 2026-12-21, available, opposition | NAEH appellees’ December 11 brief |
| 17. Read opinion | 12105603 | FCC stay and absence of a statutory deadline |
| 18. Read RECAP | 505001850 | Appellees’ opposition on the set-aside, local rankings and timing |
| 19. RECAP search | ca1, 26-2354, 2026-12-12 to 2026-12-21, supplemental | Both December 16 supplements and an authority filing |
| 20. Read RECAP | 505429075 | HUD’s position on the statutory renewal provision |
| 21. Read RECAP | 505429076 | Appellees’ position on automatic renewals and funding gaps |

No web searches.
