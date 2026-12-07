# Retrieval log

- `uv run fedcourts query --help` (twice) — read flags; no corpus read.
- `uv run fedcourts query --court scotus --era modern --disposition granted --limit 5` — usage error (era vocabulary); re-issued.
- `uv run fedcourts query --court scotus --era 2020s --disposition granted --limit 8` — 8 recent granted priors (none on this subject); stderr: `ranged corpus reads: 41 GET(s), 10682368 byte(s)`.
- `metrics/statpack.md` — salience-band table (sal-v10) and relist-count cut (paid scored segment).
- `websearch.web_search`: "border search cell phone certiorari petition Supreme Court circuit split Alisigwe Second Circuit 2026" — law-firm notes on *United States v. Alisigwe* (2d Cir. Sept. 17, 2026); general commentary that the Court may eventually take the issue (not weighed as a forecast).
- `websearch.web_search`: "Anibowei v. Blanche 26-208 Supreme Court border phone search certiorari response" — link to the government's brief in opposition in No. 26-208 (filed Nov. 30, 2026); notes that a response was called for Sept. 29, 2026; advocacy pieces by petitioner-side counsel.
- `WebFetch` https://www.supremecourt.gov/DocketPDF/26/26-208/434109/20261130190405001_26-208_Anibowei_Opp.pdf — returned the PDF binary; read with `uv run fedcourts pdf-text` (21 pages). Used for the government's position on the split and vehicle in the companion petition.
- Repository file `data/cases/scotus/9026000208/summaries/2026-10-29.md` (case summary of *Anibowei*, not a prediction) — docket posture.
- No CourtListener MCP lookups. No lookup of this case's own disposition.
