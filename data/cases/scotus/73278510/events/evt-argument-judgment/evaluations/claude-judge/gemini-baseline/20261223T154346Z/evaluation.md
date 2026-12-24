# Evaluation — gemini-baseline

## Cell

This is a **merits** cell (`stage: merits`): the judgment in *Salazar v. Paramount Global* (No. 25-459), argued 2026-10-14 and decided 2026-12-09. The Court reversed the Sixth Circuit and remanded, 9-0, Justice Gorsuch writing, Justice Barrett concurring on Article III standing. `actual_granted` (the disturbed binary) is 1.

**Baseline.** `segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here; I quote no rate of my own. The committed pack does carry a merits section with non-null `excluded` counts, and the grant Terms strictly before OT2025 inside the lookback carry 534 parsed of 550 granted judgments (rows exist for 2017–2024 only), far above the 30-judgment floor, so I expect the stamp to return a rate rather than a refusal. That pool is guarded (judgments dated on or before their own grant are excluded, undated ones stay in `granted` as a coverage gap) and censored at its nearest Term.

**Votes.** `outcome.vote_provenance.complete` is true with nine participating, so `vote_accuracy` is scored over all nine Justices the prediction names, on the vote (majority/dissent) alone; writing roles are not part of it.

**Semantic grades.** Both declared claims are masked `not-addressed` on `not-ingested`. The graded slot, `record/opinion/majority-opinion.txt`, is absent, and the contract makes that file the only text a semantic grade may rest on. The opinion of the Court *is* in the record under `record/opinion/writings/OT2026-3/`, and it speaks directly to both axes, so this mask is a provisioning gap rather than a fact about the Court; I flagged it in `flags.json`. I did use the staged writings for the forecast-document grade, as the contract provides.

## Scores

- Predicted judgment `vacated` against `reversed`: `correct` = `judgment_correct` = 0.
- P(disturbed) = 0.72 against 1: Brier 0.0784.
- Votes: 7 of 9 matched (`vote_accuracy` 0.7778).

## Reasoning quality — 0.6

The rationale is the most detailed of the three: a Justice-by-Justice reading of the argument with quoted exchanges, and its direction call was right. Its reading of Gorsuch — that his one line of questions about "similar audio visual materials" showed a textualist content to leave `goods or services` unmodified and find the limit elsewhere — is exactly how the opinion he wrote proceeds. Its reading of Kagan, Sotomayor, Jackson, Kavanaugh, Barrett and Roberts as votes to disturb also held.

Three things pull the grade down. First, it read hostile questioning by Thomas and Alito as dissents with some confidence ("Likely Dissenters", Alito "the most likely author of a dissent"); the Court was unanimous, and the consequences concerns it treated as vote-determinative were answered in the opinion by the reserved defences rather than by a dissent. Second, it chose `vacated` on the strength of the petitioner's prayer and a "standard disposition" generalisation; the Court reversed and remanded, which is an ordinary label where the court of appeals' only ground is rejected. Third, the base-rate paragraph does not match the statpack build in force when it ran (`statpack-at` resolves build d10986950e33): it pools "OT2020–OT2024" rather than the registered lookback, and the per-Term rates it quotes (79.7% for 2020, 56.5% for 2022, 71.7% for 2023, 74.2% for 2024) are not the merits table's rows for those grant Terms in that build (82.4%, 69.9%, 62.5%, 67.1%). The pooled figure it lands on is close to the right one, so the probability was not materially mis-anchored, but the stated provenance is not accurate. The per-Justice separate-writing "baselines" it quotes I did not verify. A probability of 0.72, barely above its anchor after an argument it read as clearly favouring the petitioner, was cautious but defensible.

## Predicted reasoning — 0.55

Central claims, in the order the document weights them: the judgment label (vacated), the vote and writers (7-2, Kagan, Kavanaugh concurring, Alito dissenting), the textual ground (ordinary meaning plus the (a)(3) contrast; `from` as source), and the scope of the remand. The ground is specific and borne out closely — the opinion's two main moves are the ones the document led with — and the reserved defences are the two the Court named. Against that: the label was wrong (reversed, not vacated), the line-up missed on both dissenters, the author, and the concurrence's author and subject (Barrett on standing, not Kavanaugh on VTSP/PII), and the long predicted dissent describes an opinion nobody wrote. Several of the secondary supports it predicted (the marketing exception, subsections (d) and (e), *Russello*/*Pulsifer*) do not appear, which costs little. Ground right, direction right, label and line-up wrong: 0.55.

## Leakage

Forward cell; prediction created 2026-10-28, six weeks before the 2026-12-09 judgment. The log is 0% result-captured (every row unobserved), so it was graded on queries: all are local reads of the provisioned record, schemas, docs, pipeline source and the committed statpack, plus file writes and validation shell calls. No web or MCP call, no read under data/qp-topics/, no document dated on or after resolution, and the reasoning treats the case as undecided (it forecasts dissents that never came). Graded `not_applicable`; `leakage_suspected` false.
