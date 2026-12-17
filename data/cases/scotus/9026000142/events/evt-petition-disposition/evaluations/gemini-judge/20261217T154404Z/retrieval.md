# Evaluator Retrieval Log (`gemini-judge`, `20261217T154404Z`)

Beyond the provisioned case artifacts under `data/cases/scotus/9026000142/` (`events/evt-petition-disposition/event.yaml`, `events/evt-petition-disposition/outcome.json`, `record/context.json`, `record/snapshots/2026-12-17.json`, `record/documents/*`, and `record/blinded/candidate-{a,b,c}/*`) and the committed `metrics/statpack.md` and `metrics/amicus-line.json`, the following historical statpack reconstructions, corpus comparator checks, and CourtListener citation verifications were performed (strictly for base-rate build verification and cited comparator/authority verification, never for new case facts on No. 26-142 or companion No. 26-141):

## 1. Historical Statpack Reconstructions (`fedcourts statpack-at`)

- `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> resolved `build_sha: 7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`digest: sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, landed `2026-11-16T06:03:46+00:00`).
- `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> resolved `build_sha: 7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`digest: sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`).
- `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts statpack-at data/cases/scotus/9026000142/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> resolved `build_sha: 7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`digest: sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`).

## 2. Corpus Comparator Lookups (`uv run fedcourts query`)

1. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts query --court scotus --docket-number 25-573`
   - Stderr: `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
   - Purpose/Result: Verified claude-baseline and gemini-baseline's descriptions of prior related petition *Donald J. Trump v. E. Jean Carroll*, No. 25-573 (`scotus/73279019`, filed `2025-11-13`, `distribution_count: 16`, `disposition: "denied"` on `2026-06-29`, `has_opinion: false`, four institutional/state-coalition amici plus David Boyle).
2. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts query --court scotus --salience-band federal --term 2025 --limit 40`
   - Stderr: CLI usage error (`No such option: --salience-band`); no corpus transfer performed.
3. `UV_NO_CACHE=1 UV_NO_SYNC=1 uv run fedcourts query --court scotus --docket-number 26-210`
   - Stderr: `ranged corpus reads: 1 GET(s), 262144 byte(s)`
   - Purpose/Result: Verified gemini-baseline's description of comparator *Donald J. Trump, President of the United States, et al. v. Neeta Thakur, et al.*, No. 26-210 (`scotus/9026000210`, filed `2026-08-19` by SG D. John Sauer from `ca9`, `distribution_count: 1`, `disposition: "denied"` on `2026-11-16`, `salience_score: 0.0248`).

## 3. CourtListener MCP Lookups

1. `mcp_courtlistener_analyze_citations` (Job ID `88d7f68f`): Verified 20 of 20 unique case citations referenced across the candidates' reasoning documents (`Will v. Hallock, 546 U.S. 345`; `Osborn v. Haley, 549 U.S. 225`; `Gutierrez de Martinez v. Lamagno, 515 U.S. 417`; `United States v. Smith, 499 U.S. 160`; `Trump v. United States, 603 U.S. 593`; `Nixon v. Fitzgerald, 457 U.S. 731`; `Clinton v. Jones, 520 U.S. 681`; `Cheney v. United States District Court, 542 U.S. 367`; `United States v. Helstoski, 442 U.S. 477`; `Fowler v. Guerin, 899 F.3d 1112`; `Pelletier v. Federal Home Loan Bank of San Francisco, 968 F.2d 865`; `Jamison v. Wiley, 14 F.3d 222`; `Lyons v. Pathak, 158 F.3d 605`; `Melo v. Hafer, 13 F.3d 736`; `Sullivan v. United States, 21 F.3d 198`; `Sowell v. American Cyanamid Co., 888 F.2d 802`; `Council on American-Islamic Relations v. Ballenger, 444 F.3d 659`; `Wasserman v. Rodacker, 557 F.3d 635`; `Trump v. Mazars USA, LLP, 591 U.S. 848`; `Dietz v. Bouldin, 579 U.S. 40`).

## 4. Web Searches

None performed.
