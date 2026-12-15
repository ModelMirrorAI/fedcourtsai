# Retrieval log

Corpus (fedcourts CLI):
1. `uv run fedcourts query --help` — usage text.
2. `uv run fedcourts query --court scotus --disposition granted --era roberts --limit 5` — returned usage/help text only (flag rejected); no rows.
3. `uv run fedcourts query --court scotus --docket-number 25-1017` — one row, RNC v. Mi Familia Vota: granted 2026-06-29, originating ca9. stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`. (Run twice; the second time with stderr discarded.)
4. `uv run fedcourts query --court scotus --disposition granted --limit 5` — five recent granted priors (mostly federal-petitioner cases; not used in the number). stderr: `ranged corpus reads: 34 GET(s), 8847360 byte(s)`.
5. `metrics/statpack.md` — salience-band table (sal-v10), relist-count and amicus-count cuts.

Web search (`websearch` MCP):
1. "Get Loud Arkansas Jester Supreme Court wet signature materiality provision certiorari petition Eighth Circuit" — Justia/vLex/Arkansas Times pages on the Eighth Circuit decision; two third-party docket-tracker pages for 26-536 (snippets showed docket status only, no forecast; not opened).
2. "Supreme Court materiality provision certiorari 2026 Mi Familia Vota OR Vote.org ..." — LII page reporting cert granted in RNC v. Mi Familia Vota (25-1017) on June 29, 2026; DOJ briefs in the Ninth Circuit case.
3. "25-1017 Republican National Committee v. Mi Familia Vota questions presented ..." — cert reply and SG brief snippets showing the two questions presented are NVRA preemption and the consent decree (not the Materiality Provision); SCOTUSblog page showing argument Dec 8, 2026.

CourtListener MCP: no calls.
