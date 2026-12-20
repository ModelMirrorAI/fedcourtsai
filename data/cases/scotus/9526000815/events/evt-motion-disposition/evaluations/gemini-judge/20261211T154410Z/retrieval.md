# Evaluator Retrieval Log (`scotus/9526000815` / `evt-motion-disposition` / `gemini-judge` / `20261211T154410Z`)

## Corpus CLI & Pipeline Helper Calls (`fedcourts`)

- `uv run fedcourts paths --court "scotus" --docket "9526000815" --event "evt-motion-disposition" --role evaluator`
  - Ranged corpus reads: *(none)*
  - Result: Confirmed `case_id` (`scotus/9526000815`), `event`, and `outcome` paths.
- `uv run fedcourts statpack-at data/cases/scotus/9526000815/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Ranged corpus reads: *(none — git history lookup only)*
  - Result: Reconstructed prediction-time statpack build `17af8b835a9e3084235113a95a265347bd0bd2ba` (`digest: sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, landed `2026-12-07T06:02:13+00:00`, identical across `gemini-baseline`, `claude-baseline`, and `codex-baseline`) to audit every candidate's quoted statpack counts against the build active when it ran.
- No `fedcourts query` / `open-events` corpus database queries were executed.

## CourtListener MCP Lookups

- `mcp:courtlistener:analyze_citations` (Job ID `dfc207b2`)
  - Input: Batch verification of the 14 unique case citations invoked across the three candidates' reasoning documents (`558 U.S. 183`, `968 F.3d 1261`, `119 F.4th 1336`, `146 S. Ct. 130`, `838 F.3d 673`, `894 So. 2d 59`, `490 U.S. 488`, `561 U.S. 320`, `933 F.3d 293`, `845 F.3d 294`, `605 U.S. 443`, `547 U.S. 573`, `587 U.S. 119`, `463 U.S. 880`).
  - Result: 14 of 14 verified against CourtListener clusters (`146 S. Ct. 130` verified as the October 6, 2025 certiorari denial order list containing *Theresa Batson v. Florida Department of Corrections*; the two name-similarity warnings on `968 F.3d 1261` and `119 F.4th 1336` reflected standard Bluebook abbreviations `Sec'y, Fla. Dep't of Corr.` versus spelled-out party names).

## Web Searches

- None.
