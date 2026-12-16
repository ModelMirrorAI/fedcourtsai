# Retrieval

I used the provisioned snapshot, context, same-question file, document manifest and all six staged texts. The following checks supplemented them.

## Statpack and corpus

- `metrics/statpack.md` and `metrics/statpack.json` supplied the modern cert, origin, fee, salience, relist, CVSG and amicus counts.
- `uv run fedcourts paths --court scotus --docket 73281042 --event evt-brief-sg-disposition --role predictor` resolved the event path. `uv run fedcourts query --help` listed the available filters.
- `uv run fedcourts query --court scotus --era 2020s --citation '598 U.S. 623' --limit 1` returned no match and warned about sparse citation coverage. `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 22-714` returned *Calcutt v. FDIC*, two distributions and a grant and reversal on May 22, 2023, with no CVSG. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`

## External checks

1. CourtListener MCP opinion search, SCOTUS, citation `530 U.S. 640`, returned *Boy Scouts of America v. Dale* (118384).
2. CourtListener MCP opinion search, SCOTUS, citation `547 U.S. 47`, was throttled (HTTP 429).
3. CourtListener MCP opinion search, CA11, case name `Fearless Fund`, after June 1 and before June 5, 2024, was throttled (HTTP 429).
4. Web search for `empirical study CVSG Solicitor General recommends grant percent Supreme Court cert petitions recommendations follow grant rate before:2025-01-01` was cancelled because interactive approval was unavailable. No results.
5. CourtListener MCP `search_document` for `deference` in 118384 returned HTTP 429.
6. Retrying the same `deference` search returned HTTP 429 again.
7. A further retry succeeded and returned *Dale* passages on deference to a group's account of impairment.
8. Repeating search 2 returned *Rumsfeld v. FAIR* (145672) and an unrelated hit.
9. Repeating search 3 returned the June 3 *Fearless Fund* decision (11623152, 11623151).
10. CourtListener MCP opinion search, SCOTUS, citation `592 U.S. 53`, returned *Carney v. Adams* (12067264, 12067263) and an unrelated hit.
11. CourtListener MCP `search_document` for `erect a shield` in 118384 and 145672 returned the limit on deference in *Dale* and its application to recruiter access in *FAIR*.
12. CourtListener MCP `search_document` for `the very act` in 11623152 and 11623151 returned two passages in the latter on race discrimination in access to a grant contest.
13. CourtListener MCP `search_document` for `general intent` in 12067264 and 12067263 returned the readiness analysis in the latter.
14. CourtListener MCP opinion search, CA4, case name `Diversity Officers`, after February 5 and before February 7, 2026, located *NADOHE v. Trump* (11556013, 11556015, 11556014).
15. CourtListener MCP opinion search, SCOTUS, citation `562 U.S. 1302`, returned *Ameziane* and *Newman*, neither the *Huber* writing cited in the opposition.
16. CourtListener MCP opinion search, SCOTUS, docket `23-170`, after February 18 and before February 22, 2024, returned no matches for the *Coalition for TJ* check.
17. CourtListener MCP `search_document` for `certify` in 11556013 returned HTTP 502. I used the parties' accounts of the certification dispute.
18. CourtListener MCP opinion search, SCOTUS, case name `Huber`, after March 18 and before March 24, 2011, returned no matches.
19. CourtListener MCP opinion search, SCOTUS, case name `Coalition for TJ`, after February 18 and before February 23, 2024, returned no matches.
