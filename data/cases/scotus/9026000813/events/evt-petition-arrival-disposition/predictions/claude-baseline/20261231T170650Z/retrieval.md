# Retrieval log

Corpus:
- `uv run fedcourts query --help` (interface read).
- `uv run fedcourts query --docket-number 25-1219` — usage error (needs `--court`).
- `uv run fedcourts query --court scotus --disposition gvr --era roberts` — usage error (unknown era).
- `uv run fedcourts query --court scotus --docket-number 25-1219` — United States v. Hembree: denied 2026-10-05, one distribution. `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --disposition gvr --era 2020s --limit 5` — five recent GVR rows (skimmed captions only; not used). `ranged corpus reads: 35 GET(s), 8978432 byte(s)`
- `metrics/statpack.md` — salience band table (baseline column) read.

CourtListener MCP:
- `search` (type o, case_name "United States v. Hemani", court scotus) — confirmed the decision exists (June 18, 2026, 608 U.S. 772). Opinion text not read.

Web search (`websearch` server), 5 searches:
1. "Supreme Court 922(g)(1) Second Amendment as-applied certiorari granted felon in possession 2026" — other petitions; snippet noting Zherka cert. denied Jan. 20, 2026.
2. "Supreme Court grants certiorari felon-in-possession 922(g)(1) Second Amendment after Hemani decision" — government hold-for-Hemani petitions (Hembree, Doucet).
3. "United States v. Hembree 25-1219 Supreme Court certiorari 922(g)(1) order after Hemani" — Hembree BIO snippet (Hemani declined to address § 922(g)(1)); report that cert was denied Oct. 5, 2026 with no noted dissent.
4. "Supreme Court agrees to decide whether felon gun ban 922(g)(1) violates Second Amendment cert granted October Term 2026" — no grant found.
5. "Supreme Court felon-in-possession 922(g)(1) petitions denied after Hemani October November 2026 relist cert" — CRS sidebar (updated Oct. 2026): split persists after Hembree denial.

No result stated this case's disposition or anyone's forecast of it.
