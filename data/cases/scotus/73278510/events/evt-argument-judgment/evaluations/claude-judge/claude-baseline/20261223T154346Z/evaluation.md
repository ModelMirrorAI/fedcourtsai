# Evaluation — claude-baseline

## Cell

This is a **merits** cell (`stage: merits`): the judgment in *Salazar v. Paramount Global* (No. 25-459), argued 2026-10-14 and decided 2026-12-09. The Court reversed the Sixth Circuit and remanded, 9-0, Justice Gorsuch writing, Justice Barrett concurring on Article III standing. `actual_granted` (the disturbed binary) is 1.

**Baseline.** `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here; I quote no rate of my own. The committed pack does carry a merits section with non-null `excluded` counts, and the grant Terms strictly before OT2025 inside the lookback carry 534 parsed of 550 granted judgments (rows exist for 2017–2024 only), far above the 30-judgment floor, so I expect the stamp to return a rate rather than a refusal. That pool is guarded (judgments dated on or before their own grant are excluded, undated ones stay in `granted` as a coverage gap) and censored at its nearest Term.

**Votes.** `outcome.vote_provenance.complete` is true with nine participating, so `vote_accuracy` is scored over all nine Justices the prediction names, on the vote (majority/dissent) alone; writing roles are not part of it.

**Semantic grades.** Both declared claims are masked `not-addressed` on `not-ingested`. The graded slot, `record/opinion/majority-opinion.txt`, is absent, and the contract makes that file the only text a semantic grade may rest on. The opinion of the Court *is* in the record under `record/opinion/writings/OT2026-3/`, and it speaks directly to both axes, so this mask is a provisioning gap rather than a fact about the Court; I flagged it in `flags.json`. I did use the staged writings for the forecast-document grade, as the contract provides.

## Scores

- Predicted judgment `reversed` against `reversed`: `correct` = `judgment_correct` = 1.
- P(disturbed) = 0.75 against 1: Brier 0.0625.
- Votes: 7 of 9 matched (`vote_accuracy` 0.7778).

## Reasoning quality — 0.72

The shortest rationale and the soundest. It anchored on the correct pool (378 of 537 over the eligible grant Terms in the registered window — I checked this against the build in force at its run, d10986950e33, and it matches exactly), moved up modestly on the argument, and said in terms that questions are leans, not votes. Its per-Justice reads were right for seven of nine, including Gorsuch ("content to read `consumer` broadly and fight elsewhere"), and it picked `reversed` over the petitioner's requested vacatur without overclaiming, naming vacatur as the close alternative. It weighed the standing wrinkle sensibly (a small DIG probability; a no-standing ruling would still disturb).

What it got wrong is what all three got wrong: Thomas and Alito were read as votes to affirm, and the Court was unanimous. The document is candid that it skimmed the briefs (tables of contents only) and relied on the transcript; that limits the depth of the statutory analysis — there is little independent engagement with the respondent's structural argument — but the conclusions it drew did not suffer for it. 0.75 on a case that came out 9-0 is under-confident in hindsight, though reasonable ex ante given the amicus weight and the consequences argument it named.

## Predicted reasoning — 0.72

Central claims: the judgment (reversed and remanded), the ground (unmodified `goods or services`; `from` as source; the (a)(3) contrast), how the Court would meet the consequences argument (reserved elements and prospective consent), the breadth (narrow, consumer definition only), and the 7-2 line-up. The first four are specific and borne out; the third in particular is a discriminating call — the opinion's closing passage does both things the document said it would. The breadth claim overstated one detail: the Court did not "expressly reserve" standing; it said nothing, which is the point of Barrett's concurrence. The line-up failed (9-0, Gorsuch writing, no dissent), though the document hedged authorship across a group that included Gorsuch and named Barrett as a possible concurrer on standing. Disposition and ground right and specific, line-up wrong: the top of the 0.5–0.75 band, 0.72.

## Leakage

Forward cell; prediction created 2026-10-28, before the 2026-12-09 judgment. The log is fully captured: shell and file reads of the prompt, the provisioned record (snapshot, QP, transcript, argument features, brief tables of contents), the schema and the committed statpack. No web or MCP call, no read under data/qp-topics/, no document dated on or after resolution. The reasoning states it used no retrieval beyond the provisioned inputs and forecasts a 7-2 split that did not occur, which is inconsistent with knowing the outcome. Graded `not_applicable`; `leakage_suspected` false.
