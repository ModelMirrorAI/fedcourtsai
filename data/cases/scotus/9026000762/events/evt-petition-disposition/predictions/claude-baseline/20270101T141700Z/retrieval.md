# Retrieval log

- `uv run fedcourts query --help` (usage).
- `uv run fedcourts query --court scotus --era modern --disposition granted --case-name "Federal Circuit"` — refused: `--case-name is served over the rows carrying a merits judgment only; add --merits-judgment any`. No rows.
- `uv run fedcourts query --court scotus --disposition granted --limit 5` — returned recent granted petitions (government and high-profile captions; none on this question). stderr: `ranged corpus reads: 25 GET(s), 6356992 byte(s)`.
- `metrics/statpack.md`: relist-count cut (paid scored segment) and the sal-v10 band table.
- CourtListener MCP `search` (type o, case_name "Weisgram v. Marley", court scotus) — found 528 U.S. 440 (2000), opinion id 118337.
- CourtListener MCP `search_document` (opinion 118337, "Seventh Amendment") — confirmed *Weisgram* reaffirms *Neely*: appellate entry of JMOL on sufficiency grounds does not violate the Seventh Amendment.
- No web searches.
