I used the committed aggregate tables in `metrics/statpack.md` and the prior-Term rows in `metrics/statpack.json`. The latter include the sal-v10 private-petitioner comparison. Local setup calls were `uv run fedcourts paths --court scotus --docket 9026000520 --event evt-petition-disposition --role predictor` and `uv run fedcourts query --help`.

**Corpus lookups**

- `uv run fedcourts query --court scotus --docket-number 18-719 --limit 1` returned *Uradnik v. Inter Faculty Organization*, an unrelated petition. I gave it no weight. Transfer report: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 13-1371 --limit 1` sought the *Inclusive Communities* fair-housing prior. The returned row identified the originating circuit but lacked a caption and disposition. I gave it no weight. Transfer report: `ranged corpus reads: 748 GET(s), 196018176 byte(s)`.

**CourtListener MCP lookups**

- `search` for “Wetzel v. Glen” in ca7 during 2018 returned the published *Wetzel* opinion, 901 F.3d 856, and another copy.
- `search` for “Francis v. Kings Park Manor” in ca2 between January 1 and May 1, 2021 returned the en banc decision, 992 F.3d 67.
- `search` for “Edstrom v St. Nicks” in nyappdiv between May 12 and May 15, 2021 returned two copies of the First Department decision.
- `read_document` on opinion 4687872 confirmed the New York court’s substantial-control holding and the separate habitability remand.
- `search_document` on opinion 4671577 for “Wetzel” returned the *Francis* majority’s factual distinction and its discussion of the dissent.
- `search_document` on opinion 8415085 for “control” returned the *Wetzel* liability standard and examples of the operator’s authority over common facilities.
