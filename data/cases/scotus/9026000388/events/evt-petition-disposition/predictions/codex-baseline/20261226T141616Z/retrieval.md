# Retrieval

## Local references and corpus

Read the prediction and tooling schemas and the cert tables in `metrics/statpack.md` and `metrics/statpack.json`. Used the latter for prior-Term fee classes and the reached-band counts.

- `uv run fedcourts paths --court scotus --docket 9026000388 --event evt-petition-disposition --role predictor` returned the case, corpus and event paths.
- `uv run fedcourts query --help` returned the structured filter options.
- `uv run fedcourts query --court scotus --era 2020s --merits-judgment any --case-name 'Navajo' --limit 3` returned the paired Arizona and Interior petitions, 21-1484 and 22-51, both granted after two distributions. Their government parties and common underlying case make them poor quantitative comparisons.
  - `ranged corpus reads: 120 GET(s), 31457280 byte(s)`

## CourtListener MCP

Each row records two calls, an opinions search by court and case name and a separate `read_document` for the selected opinion ID. Year filters cover January 1 through December 31 of the year shown. I consulted the passages bearing on the question presented.

| search (type o) | read_document opinion_id | Result |
| --- | --- | --- |
| ca10, Nahno-Lopez | 3062029 | Two records for the 2010 decision. The court construed a federal claim and affirmed summary judgment against plaintiffs. |
| ca10, Davilla Enable | 4357831 | Pipeline trespass liability upheld, injunction reversed. Footnote 2 reserves formal recognition of the claim. |
| ca9, Milner, 2009 | 1266833 | Selected United States v. Milner among three hits. The Lummi tidelands case applied federal trespass law. |
| ca9, Pinkham Lewiston | 514835 | Flooding, allotment jurisdiction and takings allegations. |
| ca9, Agua Caliente Riverside, 1971 | 296735 | Two records. Independent protection of trust interests in a tax dispute. |
| scotus, Oneida, 1985 | 111362 | Among three hits, the text of 470 U.S. 226 sustained the Oneidas' federal action. |
| scotus, Oneida, 1974 | 108914 | Federal jurisdiction over a present possessory claim. |
| scotus, Poafpybitty, 1968 | 107635 | Individual enforcement of an approved oil and gas lease. |
| scotus, Wilson Omaha, 1979 | 110115 | Selected the June opinion on reservation boundaries and retained federal title. |
| scotus, Heckman, 1912 | 97616 | Federal representation and duplicative suits to cancel prohibited transfers. |

Three further CourtListener calls checked the split and the parallel case.

- `search` type o, courts ca10 and ca9, query `"Nahno-Lopez" AND trespass`, filed after 2019-01-11, returned zero hits. This does not establish the absence of later authority.
- `search` type r, ndd, case name `Tesoro High Plains`, docket number `1:21-cv-00090`, returned Tesoro High Plains Pipeline Company v. United States, docket 59852290.
- `call_endpoint` on `docket-entries` for docket 59852290, ordered by `-date_filed`, six results of 139. The latest was a June 18, 2026 correction. Coverage did not reach the later briefing discussed by respondents.

No web searches.
