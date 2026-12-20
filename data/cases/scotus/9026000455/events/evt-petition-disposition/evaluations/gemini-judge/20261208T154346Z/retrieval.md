# Retrieval log — `scotus/9026000455` (`evt-petition-disposition`)

## Statpack reconstruction (`fedcourts statpack-at`)

- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
- `UV_CACHE_DIR=/tmp/uv-cache uv run fedcourts statpack-at data/cases/scotus/9026000455/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  Resolved all three candidates (`run_id: 20261006T142731Z`) to statpack build `1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`, landed `2026-09-28T08:12:04-04:00`, `alternative_sha: null`), used to check the candidates' `sal-v4` and modern-cert base-rate figures.

## Corpus (`fedcourts`)

- No `fedcourts query` or `fedcourts open-events` lookups were needed.

## CourtListener MCP

- `mcp_courtlistener_search` (`type="o"`, `citation="202 F.3d 1126"`, `num_results=2`) — located *Wallis ex rel. Wallis v. Spencer*, 202 F.3d 1126 (9th Cir. 2000) (`opinion_id=767557`) to verify the petition's claimed circuit split.
- `mcp_courtlistener_search_document` (`opinion_id=767557`, `query="Rooker"`) — 0 matches across 84,427 characters.
- `mcp_courtlistener_search_document` (`opinion_id=767557`, `query="Younger"`) — 0 matches across 84,427 characters.
- `mcp_courtlistener_search` (`type="o"`, `court="ca8"`, `docket_number="25-2049"`, `num_results=3`) — 0 indexed opinion results for the unpublished Eighth Circuit per curiam below.
- `mcp_courtlistener_search` (`type="o"`, `citation="193 F.3d 581"`, `num_results=2`) — located *Tenenbaum v. Williams*, 193 F.3d 581 (2d Cir. 1999) (`opinion_id=766396`) to verify the petition's second claimed split authority.
- `mcp_courtlistener_search` (`type="r"`, `court=["ca8", "ndd"]`, `q="Chaffins Sharp"`, `num_results=5`) — returned District of North Dakota docket metadata (`Chaffins v. Sharp`, `1:24-cv-00233`, filed `2024-11-19`).
- `mcp_courtlistener_search_document` (`opinion_id=766396`, `query="Rooker"`) — 0 matches across 154,477 characters.
- `mcp_courtlistener_search_document` (`opinion_id=766396`, `query="Younger"`) — 1 match (`"her younger brother"`, factual narrative only; 0 doctrinal mentions).

## Web

- None.
