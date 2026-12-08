# Retrieval log

Provisioned inputs read: snapshot `2026-12-03.json`, `context.json`, `event.yaml`, `documents.json`, `decision-below.txt` (opening pages, dissent heading, keyword scan), `lower-court-docket.txt`, case summary `summaries/2026-12-01.md`, `metrics/statpack.md` (salience-band tables).

## websearch MCP (`web_search`)
1. `Supreme Court certiorari granted 1225(b)(2)(A) "seeking admission" mandatory detention entered without inspection bond hearing` — found reports that cert was granted Oct 1, 2026 in Rhoney v. Barbosa da Cunha, No. 26-104, and circuit-split summaries.
2. `Guerrero Orellana Supreme Court petition certiorari Solicitor General First Circuit class bond hearings` — coverage of the First Circuit decision and class; nothing on the petition itself.
3. `Mullin v. Guerrero Orellana 26-630 petition for certiorari question presented class 1252(f)(1) hold Barbosa da Cunha` — other circuits' opinions and Rhoney filings; the petition was not found.
4. `Rhoney v. Barbosa da Cunha 26-104 oral argument date Supreme Court mandatory detention` — no argument date set; briefing into February 2027.
5. `Solicitor General petition Guerrero Orellana v. Moniz Supreme Court "Guerrero Orellana" certiorari November 2026 class declaratory judgment` — district-court history (class-wide declaratory judgment; government's § 1252(f)(1) objection); petition not found.

No result claimed a disposition of No. 26-630 and no forecast of it surfaced.

## Corpus (`uv run fedcourts query`)
- `--court scotus --docket-number 26-104` — `ranged corpus reads: 21 GET(s), 5505024 byte(s)`; Rhoney row: granted 2026-10-01.
- `--court scotus --docket-number 25-1415` — `ranged corpus reads: 1 GET(s), 262144 byte(s)`; Putra v. Lopez-Campos: distributed 2026-09-28, no disposition (open).
- `--court scotus --disposition gvr --limit 3` — `ranged corpus reads: 24 GET(s), 6291456 byte(s)`; three recent IFP GVRs, not used.
- `uv run fedcourts query --help` (flags).

## CourtListener MCP
No calls.
