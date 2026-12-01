All lookups used the CourtListener MCP server.

1. Dockets endpoint, Northern District of California, 3:26-cv-03701. Identified master docket 73260511, *In re Tumbler Ridge Shooting Litigation*.
2. Docket-entries endpoint, docket 73260511, through November 19, 2026. Returned the entries and embedded RECAP text. I used the forum motion (ECF 29), master-docket order (58), individual plaintiffs’ forum opposition (74), related-case entry (77), scheduling order (80, also M.L. ECF 18), and Rule 12(b)(6) motion (85).
3. Docket-entries endpoint, same docket, November 19 through December 1, with a description filter for a reply. The endpoint rejected the filter.
4. Opinion search for *Jackson v. Tesla* in N.D. Cal. with the phrase “forum non conveniens.” No results.
5. Opinion search for Judge Corley in N.D. Cal. on forum non conveniens and Canada or British Columbia before 2026. No results.
6. RECAP search for a forum reply on 3:26-cv-03701 between November 18 and December 2. Returned the case, but the requested nested document fields were unavailable.
7. Opinion search for *Lueck*, 236 F.3d 1137. Returned two records for the Ninth Circuit decision.
8. Opinion search for *Carijano*, 643 F.3d 1216. Returned cluster 8440963.
9. Repeated the RECAP reply search with the full document field. The match was ECF 85, the opening merits motion with a reply deadline.
10. Opinions endpoint, *Lueck* cluster 771679. Read the opinion affirming dismissal in favor of New Zealand and its discussion of third-party evidence.
11. Opinions endpoint, *Carijano* cluster 8440963, one result. Returned a separate opinion.
12. Repeated the *Carijano* opinions lookup for all opinions. Read the lead opinion, ID 8411983, on forum deference, witnesses and California’s interest.
13. Opinion search for 686 F.3d 1027. Returned the *Carijano* rehearing record and an unrelated citation match.
