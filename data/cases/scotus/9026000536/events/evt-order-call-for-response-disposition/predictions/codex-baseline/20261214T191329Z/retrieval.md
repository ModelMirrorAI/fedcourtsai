I consulted the committed `metrics/statpack.md` tables for modern cert petitions, circuit of origin, paid-petition relists, invitations to the Solicitor General, outside briefs, and prior-Term salience bands.

**Corpus CLI**

- `uv run fedcourts query --help` returned the supported filters and retrieval options.
- `uv run fedcourts query --court scotus --citation '597 U.S. 554' --limit 1` returned no row and reported sparse coverage of reporter citations. The CLI reported `ranged corpus reads: 10 GET(s), 2621440 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 22-30 --limit 1` returned *Ritter v. Migliori*, recorded as a grant, vacatur and remand on October 11, 2022. The staged opinion identifies mootness as the reason. The CLI reported `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.

**CourtListener MCP**

- Opinion search, Fifth Circuit, citation `89 F.4th 459`. Found cluster 9452782, indexed as *Vote.Org v. Paxton*, including lead opinion 11651655 and a dissent.
- Opinion search, Eleventh Circuit, docket `23-13727`. No results.
- RECAP search, Western District of Arkansas, docket `5:24-cv-05121`. Found *Get Loud Arkansas v. Thurston*, docket 68831574.
- Docket entries for 68831574 through December 10, 2026, latest ten. The latest result was October 23, and descriptions for several recent entries were empty.
- Two searches within opinion 11651655, for `solemn weight` and for `fax`. The first located the Fifth Circuit's discussion at 489. The second located the original-signature requirement for the paper follow-up to fax registration.
- RECAP document metadata for docket 68831574, June 1 through December 10. The first request was rejected for an unsupported field and ordering. A corrected request returned five document labels, including the filing of the cert petition, an extension, and counsel's withdrawal. The underlying texts were unavailable.
- Read chunk 16 (7,500-character chunks) of opinion 11651655. It described the Texas app screenshots, the warnings on the printed form, and the majority's materiality analysis at 487–89.
- RECAP search, Eleventh Circuit, `23-13727`. Found *Disability Rights Florida v. Secretary, State of Florida*, docket 68005296. A separate docket-entry lookup through December 10 returned April supplemental-authority filings as the latest four entries.
- RECAP search for *Mi Familia Vota* in the Supreme Court returned no dockets. Two opinion searches, Ninth Circuit citation `129 F.4th 691` and Fifth Circuit citation `148 F.4th 335`, identified the appellate dockets for *Mi Familia Vota v. Fontes* (75329452) and *United States v. Paxton* (68073175).
- Two docket-entry lookups through December 10, for 75329452 and 68073175. The first returned no entries. The second showed a September 2025 mandate. Neither established a lead Supreme Court case.

**Web search MCP**

- `site:supremecourt.gov "Mi Familia Vota" Fontes "materiality" Petersen petition birthplace disposition 2026`
- `site:supremecourt.gov "Paxton" "Materiality Provision" mail ballot identification 148 F.4th 335 docket petition`

Both searches were cancelled because interactive approval was unavailable. Neither returned any material.
