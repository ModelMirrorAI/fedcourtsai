# Evaluator Retrieval Log — `scotus/9526000753` (`evt-brief-response-disposition`, `gemini-judge`, `20261203T154745Z`)

## 1. Provisioned & Repository Inputs Read

- `.github/prompts/evaluate.md`
- `schemas/evaluation.schema.json`, `schemas/agent_tooling.schema.json`, `schemas/agent_flags.schema.json`
- `config/evaluators.yaml`
- `metrics/statpack.md`
- `data/cases/scotus/9526000753/events/evt-brief-response-disposition/event.yaml`
- `data/cases/scotus/9526000753/events/evt-brief-response-disposition/outcome.json`
- `data/cases/scotus/9526000753/record/context.json`
- `data/cases/scotus/9526000753/record/snapshots/2026-12-03.json`
- `data/cases/scotus/9526000753/record/documents/documents.json`, `application.txt`, `application-response.txt`, `application-reply.txt`
- `data/cases/scotus/9526000753/summaries/2026-12-03.md`
- `data/cases/scotus/9526000753/record/blinded/candidate-{a,b,c}/{prediction.json,reasoning.md,predicted_reasoning.md,retrieval.md,retrieval_log.json}`

## 2. Statpack Rebuild (`fedcourts statpack-at`)

- Ran `uv run fedcourts statpack-at data/cases/scotus/9526000753/record/blinded/<alias>/ --ref origin/main --out-dir /tmp/statpack-at/<alias>` for `codex-baseline`, `gemini-baseline`, and `claude-baseline`.
- All three resolved to `build_sha: b64a740008f6a35574b7704f8670eb9f3e72c3f4` (`digest: sha256:fd5663458ec5695c511036676871c8b9ac6fc89a4340e693042dbf8aa3372df7`), matching the committed `metrics/statpack.md` and `metrics/statpack.json`; verified `applicant_cuts` and the applicant-class table in that build to check `gemini-baseline`'s subgroup counts.

## 3. Corpus Queries (`fedcourts query`)

Used solely to verify docket metadata and comparator facts cited in the candidates' `reasoning.md`:

- `uv run fedcourts query --court scotus --docket-number 26-76 --limit 1` — verified *Michael James Jackson v. Florida* (`distribution_count: 3`, `distributed_for_conference: "2026-12-11"`). `ranged corpus reads: 21 GET(s), 5505024 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26-78 --limit 1` — verified *Michael H. Hunt v. Florida* (`distribution_count: 2`, `distributed_for_conference: "2026-12-11"`). `ranged corpus reads: 0 GET(s), 0 byte(s)`
- `uv run fedcourts query --court scotus --docket-number 26A686 --limit 1` — verified *Thomas M. Overton v. Florida, et al.* (`disposition: "denied"`, `date_decided: "2026-11-19"`, `referred_to_court: true`, `response_requested: false`, `amicus_briefs: 0`). `ranged corpus reads: 1 GET(s), 262144 byte(s)`

## 4. CourtListener MCP Lookups

Used solely to verify prior published opinions and lower-court filings cited in `gemini-baseline`'s `reasoning.md` (not used to grade `predicted_reasoning.md`, which was graded strictly against the staged record):

- `courtlistener.search` (`type="o"`, `citation="700 So. 2d 1217"`) and `courtlistener.read_document` (`opinion_id=1799545`, chunks `0` and `1`) — verified *Gonzalez v. State*, 700 So. 2d 1217 (Fla. 1997), to check `gemini-baseline`'s characterization of direct-appeal *Enmund*/*Tison* findings and robbery facts.
- `courtlistener.search` (`type="o"`, `citation="786 So. 2d 559"`), `courtlistener.search` (`type="o"`, `citation="990 So. 2d 1017"`), and `courtlistener.search` (`type="o"`, `citation="629 F.3d 1219"`), followed by `courtlistener.search_document` on `opinion_id=[1799545, 1689865, 1705778]` (queries `"retarded"`, `"malingering"`, `"Enmund"`) and `opinion_id=182097` (query `"retarded"`) — verified what prior published state and federal opinions recorded regarding Gonzalez's 1998 mental-health testimony.
- `courtlistener.call_endpoint` (`endpoint_id="docket-entries"`, `docket=12433250`, `entry_number__gte=48`) — checked S.D. Fla. Case No. `1:08-cv-22909` DE 57 (Nov. 29, 2026 order cited in `gemini-baseline`'s `retrieval.md`) to confirm whether `gemini-baseline`'s unverified 1992 malingering / verbatim quote claim had been misattributed from DE 57 rather than `Pet. App. 15a–16a` or `Resp. 5`.
