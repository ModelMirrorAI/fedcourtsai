# Retrieval log

Corpus:
- `uv run fedcourts query --help` (read the surface).
- `uv run fedcourts query --court scotus --disposition gvr --era modern --limit 8` — usage error (`--era` takes a decade label); nothing returned.
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 6` — six recent GVR rows (mostly federal criminal petitions, GVR'd 16 Nov and 7 Dec 2026). `ranged corpus reads: 38 GET(s), 9895936 byte(s)`. Shape only; not decisive.
- `uv run fedcourts query --court scotus --docket-number 26-8` — this docket's own corpus row (open; nothing beyond the snapshot used). `ranged corpus reads: 17 GET(s), 4456448 byte(s)`.
- `metrics/statpack.md`: salience-band table, relist-count, CVSG and amicus-count cuts.

Web (`websearch` MCP, 3 searches):
- "Polk v. Montgomery County Public Schools 26-8 certiorari pronouns substitute teacher Supreme Court relist" — returned the filings themselves (petition, BIO, reply, amicus briefs), the Fourth Circuit opinion, an amicus's case page showing "Pending Review", and a June 2026 local news item on the filing. No disposition claimed.
- "Supreme Court certiorari granted teacher preferred pronouns Garcetti compelled speech 2026" — law-review articles and amicus briefs; one commentary-site post about this case surfaced by title only (not opened).
- "Supreme Court order list December 7 2026 certiorari granted" — nothing about this case. One result was a forecasting-agent page about an unrelated question; its snippet carried no forecast of this petition and I did not open it.

CourtListener MCP: not used.

I also read the pipeline's `summaries/2026-12-07.md` for this case (a neutral case summary, no forecast).
