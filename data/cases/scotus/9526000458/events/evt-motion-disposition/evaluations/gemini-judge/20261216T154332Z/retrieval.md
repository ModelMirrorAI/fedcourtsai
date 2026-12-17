# Retrieval log — `gemini-judge` (`20261216T154332Z`)

## Statpack rebuild (`statpack-at`)

- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/gemini-baseline/ --ref origin/main --out-dir /tmp/statpack-at/gemini-baseline` -> resolved `build_sha = 1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5` (`digest = sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`, landed `2026-09-28T08:12:04-04:00`).
- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/claude-baseline/ --ref origin/main --out-dir /tmp/statpack-at/claude-baseline` -> resolved `build_sha = 1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`.
- `uv run fedcourts statpack-at data/cases/scotus/9526000458/record/blinded/codex-baseline/ --ref origin/main --out-dir /tmp/statpack-at/codex-baseline` -> resolved `build_sha = 1c4f550b7b758c0f5dbb4d505b8159cd8e93fee5`.

## Corpus CLI lookups

- `uv run fedcourts paths --court scotus --docket 9526000458 --event evt-motion-disposition --role evaluator` (no corpus reads; initial invocation with `--actor`/`--run-id` exited with CLI usage error and was re-issued cleanly).
- `uv run fedcourts query --citation "146 S. Ct. 2356"`
  - `ranged corpus reads: 10 GET(s), 2621440 byte(s)`
  - Verified `gemini-baseline`'s logged corpus query against *West Virginia v. B.P.J.* (`146 S. Ct. 2356`), confirming zero corpus rows matched on `--citation` because only 195 rows carry parallel reporter citations.

## CourtListener MCP lookups

1. `call_endpoint(endpoint_id="clusters", query={"id": 10802600, "fields": ["id", "case_name", "date_filed", "judges", "citations"]})` — verified *Mirabelli v. Bonta*, `146 S. Ct. 797`, decided `2026-03-02` (`Per Curiam`).
2. `call_endpoint(endpoint_id="clusters", query={"id": 10882186, "fields": ["id", "case_name", "date_filed", "judges", "citations"]})` — verified *West Virginia v. B. P. J.*, `146 S. Ct. 2356`, decided `2026-06-30` (opinion by Justice Kavanaugh).
3. `call_endpoint(endpoint_id="clusters", query={"id": 137724, "fields": ["id", "case_name", "date_filed", "judges", "citations"]})` — verified *Wisconsin Right to Life, Inc. v. Federal Election Commission*, `542 U.S. 1305` (decided `2004-09-14`).
4. `call_endpoint(endpoint_id="opinions", query={"cluster": 10802600, "fields": ["id", "type", "author_str", "per_curiam"]})` — verified *Mirabelli v. Bonta* sub-opinions (`11554598` Per Curiam lead; `11554599` Barrett concurrence; `11554600` Kagan dissent).
5. `search_document(opinion_id=[11554598, 11554599], query="parents")` — verified *Mirabelli*'s partial disposition (`"granted as to the parents"` vacating the Ninth Circuit stay of a permanent injunction) and Justice Barrett's concurrence language cited by `claude-baseline`.
6. `read_document(opinion_id=137724)` — verified Chief Justice Rehnquist's in-chambers All Writs Act standard at `542 U.S. 1305, 1306` cited by `codex-baseline`.

## Web searches

- None.
