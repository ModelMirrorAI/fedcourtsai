# Evaluation of `codex-baseline` — `scotus/9026000455` (`evt-petition-disposition`)

## Outcome and Quantitative Summary

On December 7, 2026, the Supreme Court denied certiorari in *Leanda Chaffins v. Shannon Sharp, et al.*, No. 26-455 (`actual_disposition: "denied"`, `actual_granted: 0`), following respondent waivers filed November 2–4, 2026, a single petition distribution on November 17, 2026 for the December 4, 2026 conference (`signals.distribution_count: 1`), no CVSG (`signals.cvsg_date: null`), and no noted dissent (`noted_dissent_from_denial: false`).

`codex-baseline` predicted `denied` with `P(grant) = 0.025`, yielding `correct = 1` and `brier_score = 0.000625`, improving over the stamped segment base rate. Because this is a `cert` cell, `segment_base_rate`, `brier_skill_score`, `base_rate_basis`, and `claim_scores` are left to the harness stamp, and `vote_accuracy` and `semantic_grades` are omitted.

## Reasoning Quality (`0.80`)

`codex-baseline`'s `reasoning.md` is methodologically disciplined, thorough, and grounded in primary filings:

1. **Accurate base-rate pooling and statistical discipline.** Checked against the statpack build in force at prediction time (`1c4f550b7b75`, `sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`), `codex-baseline` correctly pooled the `sal-v4` `baseline` bracketed `reached` risk-set rates across all displayed strictly-prior Terms (2017–2025) weighted by their resolved denominators, excluded Term 2026, and explicitly explained why terminal relist and circuit cuts are descriptive population slices rather than independent prospective multipliers.
2. **Exact procedural parsing.** `codex-baseline` cleanly distinguished the pre-docketing conference distribution and October 5, 2026 grant of motion 26M8 (leave to file a supplemental appendix under seal) from a cert distribution or disposition, noted the November 4, 2026 response deadline, and correctly reasoned that a frozen `distribution_count` of zero meant an ordinary first-conference denial would add one petition distribution without involving a multi-conference relist.
3. **Careful extraction of vehicle defects from the petition.** Despite `record/documents/` not yet being provisioned on October 6, 2026, `codex-baseline` extracted the snapshot-linked petition and public appendix PDFs in memory and identified the core vehicle problems: the Eighth Circuit decision was unpublished and absent from the public appendix (which held only the February 25, 2026 rehearing denial while the district court opinion was sealed); the complaint had coupled its damages request with custody-directed relief seeking return of the child (with petitioner complaining she lacked time to amend); and the petition's citations to Second and Ninth Circuit child-removal decisions (*Tenenbaum* and *Wallis*) did not establish opposing holdings on *Younger* or *Rooker-Feldman*.

Two omissions keep `reasoning_quality` at `0.80` rather than the very top of the scale:

- **Omission of *pro se* posture.** `reasoning.md` never notes that petitioner is proceeding *pro se* (`IsCounselofRecord: true` for petitioner herself on the docket), which is one of the strongest empirical drivers pushing a paid private petition far below the stamped segment base rate and helps explain why `codex-baseline` stopped at a comparatively generous `0.025` (roughly half the risk-set anchor).
- **Unverified split and appellate opinion.** After CourtListener returned HTTP 429, `codex-baseline` left both the Eighth Circuit's unpublished Rule 47B opinion and the *Wallis*/*Tenenbaum* holdings unverified; checking either the Eighth Circuit's public opinion directory or the full text of *Wallis* and *Tenenbaum* confirms that the Eighth Circuit gave an unreasoned "any basis in the record" affirmance and that neither *Wallis* nor *Tenenbaum* addresses *Younger* or *Rooker-Feldman* at all.

## Predicted reasoning

`predicted_reasoning_quality`: **`0.78`**.

The central claims in `predicted_reasoning.md` were:

1. **Certiorari denied without a separate writing** (`borne-out`): denied December 7, 2026 with `noted_dissent_from_denial = false`.
2. **From zero petition distributions (separating motion 26M8), one first distribution after the November 4, 2026 response deadline followed by denial with no relist** (`borne-out`): the petition received its sole distribution on November 17, 2026 (after the November 4 deadline) for the December 4 conference (`signals.distribution_count = 1`) and was denied at that first conference.
3. **No CVSG** (`borne-out`): `signals.cvsg_date` is `null`, consistent with the absence of any federal institutional or statutory stake.
4. **If granted, focus on a narrowed *Rooker-Feldman* independent-damages question with a slight lean toward plenary review over summary disposition** (`unresolved`): conditional on a grant that did not occur.

`codex-baseline`'s forecast document earned a solid `0.78` by specifically and accurately separating motion 26M8 from the petition's conference trajectory and calling the post-November-4 single-distribution denial path without relist, CVSG, or separate writing. It sits just below the highest tier because it made no forecast about respondent waivers versus an opposition brief, whether the Court would request a response, or when the order list would issue.

## Leakage Assessment

`mode: "forward"`, `retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`. The prediction ran on October 6, 2026, two months before the December 7, 2026 cert denial (`result_capture_coverage: 0.93`, 25 of 27 calls captured). All external fetches targeted the two pre-decision Supreme Court PDFs linked in the October 6 snapshot and a throttled pre-petition CourtListener query (`filed_before="2026-04-16"`), and `data/qp-topics/` was explicitly excluded via `find ... -not -path 'data/qp-topics/*'`.
