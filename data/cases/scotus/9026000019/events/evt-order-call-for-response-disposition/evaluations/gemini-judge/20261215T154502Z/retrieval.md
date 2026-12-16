# Evaluator Retrieval Log (`gemini-judge`, `20261215T154502Z`)

## Corpus CLI and Statpack History Lookups

- `uv run fedcourts query --help` (inspected structured query flags; no corpus read)
- `uv run fedcourts query --court scotus --citation "489 U.S. 538" --limit 5`
  - `ranged corpus reads: 10 GET(s), 2621440 byte(s)` (returned 0 rows; sparse parallel-citations column note)
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline`
  - Reconstructed statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`)
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline`
  - Reconstructed statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`)
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline`
  - Reconstructed statpack build `7bcde3b105cb212283905eda17b827efc188e80c` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`)
- `uv run fedcourts statpack-at data/cases/scotus/9026000019/record/blinded/codex-baseline/ --ref origin/main --out-dir /home/runner/.gemini/tmp/fedcourtsai/statpack-at`
  - Same statpack build `7bcde3b105cb212283905eda17b827efc188e80c` written to the session scratch directory so `read_file` could inspect `statpack.md`

## CourtListener MCP Lookups

- `courtlistener.search` (`type="o"`, `citation="307 So. 3d 322"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — located *State of Louisiana v. Marvin S. Acevedo*, 307 So. 3d 322 (`opinion_id=11670250`, `cluster_id=10146226`)
- `courtlistener.search` (`type="o"`, `citation="448 P.3d 1120"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — verified *Andersen v. Eighth Judicial District Court*, 448 P.3d 1120 (`opinion_id=11924663`, `cluster_id=5304871`)
- `courtlistener.search` (`type="o"`, `citation="115 N.E.3d 590"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — checked North Eastern Reporter citation string
- `courtlistener.read_document` (`opinion_id=11670250`, `chunk_index=[0, 1]`) — read full text of *State v. Acevedo*, 307 So. 3d 322 (La. App. 5 Cir. 6/30/20), verifying it was a *Ramos v. Louisiana* remand in a felony cocaine prosecution (`La. R.S. 40:967(F)`) rather than a misdemeanor domestic-abuse firearm jury-trial decision
- `courtlistener.search` (`type="o"`, `citation="32 N.Y.3d 491"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — located *People v. Suazo*, 32 N.Y.3d 491 (`opinion_id=11155132`, `cluster_id=10688545`)
- `courtlistener.search` (`type="o"`, `citation="204 F.3d 1305"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — verified *United States v. Chavez*, 204 F.3d 1305 (11th Cir. 2000) (`opinion_id=74350`, `cluster_id=74350`)
- `courtlistener.search` (`type="o"`, `citation="308 A.3d 1242"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — located *Medhin v. United States*, 308 A.3d 1242 (D.C. 2024) (`opinion_id=11927316`, `cluster_id=9473207`)
- `courtlistener.search` (`type="o"`, `citation="945 P.2d 1251"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — verified *State ex rel. McDougall v. Strohson*, 190 Ariz. 120, 945 P.2d 1251 (1997) (`opinion_id=9559363`, `cluster_id=1198152`)
- `courtlistener.search` (`type="o"`, `citation="903 F.2d 1202"`, `fields=["caseName", "citation", "dateFiled", "court", "cluster_id", "opinions"]`) — verified *Richter v. Fairbanks*, 903 F.2d 1202 (8th Cir. 1990) (`opinion_id=9480362`, `cluster_id=542000`)
- `courtlistener.read_document` (`opinion_id=5133431`, `chunk_index=0`) — checked opinion ID referenced in candidate logs (no text available on that duplicate record)
- `courtlistener.read_document` (`opinion_id=7125493`, `chunk_index=0`) — checked Kansas Court of Appeals petty-offense opinion referenced in `gemini-baseline`'s log
- `courtlistener.read_document` (`opinion_id=11927316`, `chunk_index=0`) — verified holding and five-year D.C. firearm-ban posture of *Medhin v. United States*, 308 A.3d 1242 (D.C. 2024)
- `courtlistener.read_document` (`opinion_id=11155132`, `chunk_index=0`) — verified holding of *People v. Suazo*, 32 N.Y.3d 491 (2018)
- `courtlistener.get_endpoint_item` (`endpoint_id="clusters"`, `item_id=10688545`, `fields=["case_name", "citations", "date_filed"]`) — checked parallel citations stored for *People v. Suazo*
- `courtlistener.get_endpoint_item` (`endpoint_id="opinions"`, `item_id=7125493`, `fields=["id", "cluster_id"]`) — checked cluster linkage for `opinion_id=7125493`

## Web Searches

- None.
