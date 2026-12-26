# Retrieval log

- `metrics/statpack.md` — relist-count, CVSG-status, amicus-count cuts and the sal-v10 salience band table.
- `uv run fedcourts query --help` (usage read).
- `uv run fedcourts query --court scotus --disposition granted --era modern` — usage error (printed help); re-issued as
  `uv run fedcourts query --court scotus --disposition granted --limit 5` → 5 recent granted priors
  (unrelated subject matter); stderr: `ranged corpus reads: 24 GET(s), 6291456 byte(s)`.
- CourtListener MCP `search` (opinions): `"Nahno-Lopez" federal common law trespass allotment` → found
  *Nahno-Lopez v. Houser* (10th Cir. 2010, cluster 179008), *Davilla v. Enable Midstream* (10th Cir. 2019),
  and the earlier *Chase v. Andeavor* decisions (8th Cir. 2021; D.N.D. 2023), all predating the petition.
- CourtListener MCP `search_document` on opinions 179008 and 4357831 for "common-law trespass" → confirmed
  *Nahno-Lopez* construes allottees' complaint as a federal common-law trespass claim (7 matches); no matches
  for that exact phrase in *Davilla*.
- No web searches.
