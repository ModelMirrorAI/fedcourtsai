I consulted the committed `metrics/statpack.md` for modern cert petitions, originating circuit, the paid-segment relist, CVSG and amicus cuts, and the prior-Term salience bands. Both corpus inquiries concerned other petitions cited by VIP.

- `uv run fedcourts paths --court scotus --docket 9026000637 --event evt-petition-disposition --role predictor` identified the event path. `uv run fedcourts query --help` listed the structured filters. Neither command returned a prior or a transfer line.
- `uv run fedcourts query --court scotus --docket-number 25-627 --limit 1` returned *Macy’s Inc. v. NLRB*, denied June 15, 2026 after two distributions. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 25-1192 --limit 1` returned *PG Publishing Co. v. NLRB*, denied October 5, 2026 after one distribution. `ranged corpus reads: 1 GET(s), 262144 byte(s)`

CourtListener opinion lookups, including unsuccessful text searches, were as follows.

- `search` in `ca9` for citation `155 F.4th 1023` returned *International Union of Operating Engineers v. NLRB*, including lead opinion 11853328 and the dissent from denial of rehearing en banc. [Case](https://www.courtlistener.com/opinion/11244571/international-union-of-operating-engineers-v-national-labor-relations/)
- `search` in `ca6` for citation `159 F.4th 455` returned *NLRB v. Starbucks*, including lead opinion 11592746. [Case](https://www.courtlistener.com/opinion/10731378/nlrb-v-starbucks-corp/)
- Two `search_document` calls on 11592746, one for `preserved` and one for `equitable relief`, each returned “No text is available for this document.”
- `search_document` on 11853328 for `pecuniary harms` returned the same no-text message.
- `search` for `"Thryv" "pecuniary" NOT "Vermont Information Processing"`, filed after 2026-11-10 and before 2026-12-10, found zero opinions. This did not establish the current state of Board policy.
- `search` in `ca9` for case name `International Union of Operating Engineers` and `"direct or foreseeable" "abuse of discretion"` in 2025 returned the same amended opinion, with an introductory snippet. `search` in `ca6` for case name `NLRB v. Starbucks` and `"authority" "consequential damages" "preservation"` between November 4 and 6, 2025 returned zero results.
- `search` in `ca3` for citation `125 F.4th 78` returned *NLRB v. Starbucks*, lead opinion 11553696. [Case](https://www.courtlistener.com/opinion/10305019/nlrb-v-starbucks-corp/)
- `search` in `ca5` for case name `Hiran Management` in 2025 returned *Hiran Management v. NLRB*, lead opinion 11571141. [Case](https://www.courtlistener.com/opinion/10715657/hiran-management-v-nlrb/)
- `search` in `ca9` for docket `23-150` between January 20 and 22, 2025 returned the same *Operating Engineers* cluster.
- One `search_document` call on opinions 11553696 and 11571141 for `pecuniary harms` returned the no-text message for both.

Two `websearch.web_search` calls were cancelled because interactive approval was unavailable in headless mode. Neither returned results.

- `site:nlrb.gov 2026 Thryv "pecuniary harms" reconsider overrule November December 2026 Board make-whole`
- `site:justice.gov 25-627 Macy's NLRB federal respondent Thryv prospective overruling vacate 2026`
