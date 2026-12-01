## Corpus and calibration

- `uv run fedcourts paths --court scotus --docket 9026000688 --event evt-petition-arrival-disposition --role predictor` initially failed to open the read-only default uv cache. Retrying with `UV_NO_CACHE=1` returned the predictor paths. All subsequent uv commands used that setting.
- `uv run fedcourts query --help` returned the filter definitions.
- `uv run fedcourts query --court scotus --citation '546 U.S. 164' --limit 1` returned no rows. The CLI reported sparse coverage of reporter citations. Transfer was `ranged corpus reads: 10 GET(s), 2621440 byte(s)`.
- `uv run fedcourts query --court scotus --docket-number 04-905 --limit 1` returned a row for the docket number with no caption, disposition or opinion. I used the CourtListener opinion for the holding. Transfer was `ranged corpus reads: 771 GET(s), 202113024 byte(s)`.
- Read the committed `metrics/statpack.md` tables for modern cert dispositions, circuit of origin, paid-petition relists, CVSGs, amicus briefs and prior-Term salience bands.

## CourtListener MCP

1. Opinion search in the Second Circuit by citation `799 F.3d 202` found *Cash & Henderson Drugs v. Johnson & Johnson*, opinion 8413630.
2. Opinion search in the Eighth Circuit by citation `799 F.2d 415` found *Richard Short Oil v. Texaco*, opinion 475295.
3. Supreme Court opinion search by citation `546 U.S. 164` returned *Reames v. Oklahoma* as the first result. I disregarded it.
4. `search_document` for “de minimis” across opinions 8413630 and 475295 returned twelve matches in *Cash & Henderson*, including the customer-matching evidence and the court’s explanation of the statutory threshold, and none in *Richard Short Oil*.
5. Supreme Court opinion search by docket `04-905` and case name “Volvo Trucks” found *Volvo Trucks North America v. Reeder-Simco GMC*, including lead opinion 9434993.
6. `search_document` for “differentials” in opinion 475295 returned the Eighth Circuit’s discussion of the evidence needed to show sustained price discrimination and injury to competition.
7. `search_document` for “let alone” in opinion 9434993 returned the Supreme Court’s discussion of the few head-to-head sales and the evidence missing from the dealer’s claim.
