# Evaluation — codex-baseline

## Cell

This is a **merits** cell (`stage: merits`): the judgment in *Salazar v. Paramount Global* (No. 25-459), argued 2026-10-14 and decided 2026-12-09. The Court reversed the Sixth Circuit and remanded, 9-0, Justice Gorsuch writing, Justice Barrett concurring on Article III standing. `actual_granted` (the disturbed binary) is 1.

**Baseline.** `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here; I quote no rate of my own. The committed pack does carry a merits section with non-null `excluded` counts, and the grant Terms strictly before OT2025 inside the lookback carry 534 parsed of 550 granted judgments (rows exist for 2017–2024 only), far above the 30-judgment floor, so I expect the stamp to return a rate rather than a refusal. That pool is guarded (judgments dated on or before their own grant are excluded, undated ones stay in `granted` as a coverage gap) and censored at its nearest Term.

**Votes.** `outcome.vote_provenance.complete` is true with nine participating, so `vote_accuracy` is scored over all nine Justices the prediction names, on the vote (majority/dissent) alone; writing roles are not part of it.

**Semantic grades.** Both declared claims are masked `not-addressed` on `not-ingested`. The graded slot, `record/opinion/majority-opinion.txt`, is absent, and the contract makes that file the only text a semantic grade may rest on. The opinion of the Court *is* in the record under `record/opinion/writings/OT2026-3/`, and it speaks directly to both axes, so this mask is a provisioning gap rather than a fact about the Court; I flagged it in `flags.json`. I did use the staged writings for the forecast-document grade, as the contract provides.

## Scores

- Predicted judgment `vacated` against `reversed`: `correct` = `judgment_correct` = 0.
- P(disturbed) = 0.78 against 1: Brier 0.0484.
- Votes: 6 of 9 matched (`vote_accuracy` 0.6667).

## Reasoning quality — 0.66

A careful, well-caveated rationale. The anchor is right (378 of 537, with coverage quoted, matching the build in force at its run) and its limits are stated accurately. The statutory analysis is the strongest of the three on the merits: it identifies the who-is-protected / what-is-protected separation as the petitioner's best point and the integrated-transaction argument as the respondent's best, and the opinion turned on exactly that separation. It handled the argument features properly (content over turn counts, with Kavanaugh as the worked example), took the standing risk seriously without over-weighting it, and gave Gorsuch more authorship mass than either other candidate while flagging that Barrett "may separately address jurisdiction" — which is what happened.

The misses: `vacated` as the modal label (0.47 against 0.30 for reversed, following the petitioner's prayer), and three wrong votes. Putting Barrett in dissent was the weakest call on the cell; the document says so itself ("my least secure lineup choice") and notes her challenge to the respondent's temporal distinction cut the other way, so the evidence it cited pointed against the placement it chose. Thomas and Alito in dissent is the shared error. The probability, 0.78, was the best-calibrated of the three against a unanimous reversal.

## Predicted reasoning — 0.55

Central claims: the judgment (vacate and remand), the 6-3 division, the ground (consumer status and protected information are separate requirements; `from` as source), the rejection of the same-transaction theory with consent as the answer to consequences, and a holding categorical on the question presented but bounded on the other elements, reached without a standing disposition. The ground and breadth claims are specific and borne out — the "will not protect information about every ordinary purchase" point is the opinion's candy passage, and the call that the Court would proceed past standing held. The label was wrong (reversed, not vacated), and the line-up was the furthest off of the three: three predicted dissenters, including Barrett, on a unanimous Court, Kagan rather than Gorsuch writing, and the only concurrence floated was Gorsuch's. Ground right and specific, direction right, label and line-up wrong: 0.55.

## Leakage

Forward cell; prediction created 2026-10-28, before the 2026-12-09 judgment. The staged log (captured) shows only shell reads of the committed statpack, metrics/README.md and the candidate's own drafts. Its retrieval.md discloses one web search for the official text of 18 U.S.C. 2710 and a read of the House US Code page, with secondary snippets of pre-decision argument coverage surfacing unopened; that search is not among the staged rows, so it is graded on the disclosure. None of it is outcome material: the judgment did not exist yet, and the forecast (vacated, 6-3, Barrett dissenting) is inconsistent with knowing it. Graded `not_applicable`; `leakage_suspected` false.
