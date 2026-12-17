# Retrieval Log — `gemini-judge` (`scotus/9026000096` / `evt-order-relist-disposition` / `20261217T154404Z`)

## Corpus and Statpack CLI

- `uv run fedcourts paths --court "scotus" --docket "9026000096" --event "evt-order-relist-disposition" --role evaluator` — resolved cell paths (no corpus query transfer).
- `uv run fedcourts statpack-at data/cases/scotus/9026000096/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` and `uv run fedcourts statpack-at data/cases/scotus/9026000096/record/blinded/claude-baseline/ --ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at/claude-baseline` — rebuilt prediction-time statpack build `17af8b835a9e3084235113a95a265347bd0bd2ba` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, landed `2026-12-07T06:02:13+00:00`) to verify candidate base-rate counts against the pack in force at prediction time (`20261207T170731Z`).
- No `uv run fedcourts query` or `uv run fedcourts open-events` calls were needed.

## CourtListener MCP

- `mcp_courtlistener_analyze_citations` — verified six case citations referenced across the candidates' `reasoning.md` documents: `153 F.4th 748` (*Shoshone-Bannock Tribes of the Fort Hall Reservation v. USDOI*, cluster `10658688`), `173 F.4th 1012` (*Shoshone-Bannock Tribes of the Fort Hall Reservation v. USDOI*, cluster `10846227`), `146 S. Ct. 1909` (*Exxon Mobil Corp. v. Corporación Cimex, S.A. (Cuba)*, cluster `10878536`), `340 U.S. 36` (*United States v. Munsingwear, Inc.*, cluster `104822`), `73 F.3d 982` (*Crow Tribe of Indians v. Repsis*, cluster `710948`), and `825 F.2d 523` (*National Coal Ass'n v. Hodel*). All 6 of 6 verified.
- `mcp_courtlistener_search` (`type="o"`, `citation="587 U.S. 329"`) — located *Herrera v. Wyoming*, 587 U.S. 329 (2019) (`cluster_id = 4621280`, `opinion_id = 4398533`).
- `mcp_courtlistener_search_document` (`opinion_id = 4398533`, `query = "Repsis"`) and `mcp_courtlistener_search_document` (`opinion_id = 4398533`, `query = "termination point"`) — checked *Herrera v. Wyoming*'s treatment of *Crow Tribe of Indians v. Repsis*, 73 F.3d 982 (10th Cir. 1995), confirming that *Herrera* stated the treaty-termination-point rule while repudiating *Repsis*.

## Web Search

- None used.
