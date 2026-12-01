# Retrieval log

Corpus:
- `uv run fedcourts query --help` (flag reference).
- `uv run fedcourts query --court scotus --docket-number 25-1415` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. Putra v. Lopez-Campos (CA6): pending, distributed once for 9/28/2026, no disposition.
- `uv run fedcourts query --court scotus --docket-number 26-104` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`. Rhoney v. Barbosa da Cunha (CA2): cert granted 2026-10-01.
- `metrics/statpack.md`: salience-band table (sal-v9) and relist-count cut.

Web:
- WebSearch: cert grant on § 1225(b)(2)(A) "seeking admission" — surfaced Bloomberg Government piece on the circuit split and the SG's Lopez-Campos petition PDF; no grant confirmed.
- WebSearch: "Guerrero Orellana" Supreme Court petition — only district-court/clearinghouse background and a CS Monitor article on the split; no petition text found.
- WebSearch (extended): Lopez-Campos cert grant — identified No. 25-1415 and No. 26-104; an SG filing asking to hold another petition pending Lopez-Campos.
- WebFetch: justice.gov Lopez-Campos petition PDF — failed (unreadable binary PDF); nothing used.
- WebFetch: supremecourt.gov docket 25-1415 — entries through Sept 25, 2026; no action after the 9/28 conference.
- WebFetch: supremecourt.gov docket 26-104 — "Petition GRANTED" Oct 1, 2026; merits briefing extended (respondent's brief due Jan 13, 2027); no argument date.
- WebSearch: Barbosa da Cunha grant coverage — AP report of the Oct 1 grant, describing the question and the split.

CourtListener MCP: not used.

No forecast of this case by anyone else surfaced.
