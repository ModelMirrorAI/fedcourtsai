# Evaluation of `codex-baseline` (`scotus/9026000110`, `evt-petition-disposition`)

## Outcome and Quantitative Accuracy

On December 14, 2026, the Supreme Court denied certiorari (`actual_disposition = "denied"`, `actual_granted = 0`, `disposition_basis = "standard"`), following a single post-opposition distribution on November 24, 2026 for the December 11, 2026 conference (`distribution_count = 2`), with no CVSG (`cvsg_date = null`) and no noted dissent or separate statement (`noted_dissent_from_denial = false`).

`codex-baseline` predicted `denied` with `probability = 0.025` (2.5% chance of grant), yielding `correct = 1` and `brier_score = 0.000625`, comfortably outperforming the stamped segment base rate.

## Reasoning Quality (`reasoning_quality = 0.88`)

`codex-baseline`'s `reasoning.md` delivers a concise, accurate, and well-prioritized cert-stage vehicle analysis:

- **Dispositive alternative merits holding identified first.** `codex-baseline` rightly leads with the strongest reason for denial in the Appellate Division, First Department's decision (`appendix.txt` 1a–3a): in addition to holding the takings claim unripe for failure to seek a DHCR hardship rent increase, the court unanimously affirmed dismissal on the substantive merits under both *Lucas* (ongoing residential and commercial rental income) and *Penn Central* (post-RSL acquisition in 2006). Because neither question presented challenged that independent merits ground — and petitioner's footnote suggestion that it might amend on remand (`petition.txt` 13 n.15) leaves the affirmance intact — any ruling on ripeness risked being non-dispositive.
- **Balanced assessment of both questions presented.** The rationale fairly steel-mans petitioner's strongest argument under *Pakdel v. City & County of San Francisco*, 594 U.S. 474 (2021) (alleged statutory ineligibility due to pending tax challenges and a hardship cap allegedly unable to cure operating losses), before detailing the fatal forum, preservation, and state-law factual obstacles raised in both the City and State oppositions: the First Department never characterized ripeness as jurisdictional versus prudential, Article III does not govern New York state courts, respondents contended the distinction was unpreserved below, and petitioner's statutory eligibility for hardship relief was sharply contested under New York law.
- **Exact base-rate verification and calibration.** Every quantitative base-rate figure cited in `reasoning.md` was verified against reconstructed statpack build `7ea07eba62d3` (matching `context.statpack_digest`, distinct from the later `sal-v10` committed pack), including the `amicus-line-v2` `some` arm, the `2+` amicus bucket, the `0/52` grant record for petitions directly from the Appellate Division, First Department in `statpack.json`, the distinction between a routine post-CFR first briefed distribution and a true conference relist, and the CVSG cut. `codex-baseline` also effectively incorporates the November 9, 2026 post-CFR denial of companion petition *Walls v. Prince George's County* (No. 26-107, sharing PLF counsel and four vided amici) and the February 2024 denial of *74 Pinehurst LLC v. New York* (No. 22-1130).
- **Minor limitations.** Unlike a deeper dive into the Fourth Circuit opinion in *Walls* or the statutory interplay between New York's comparative and alternative hardship tracks, `reasoning.md` stays comparatively high-level on why *Walls* was an even cleaner vehicle and leaves a slightly conservative `2.5%` residual grant probability given the compounding state-court vehicle defects. None of its factual or statistical citations err.

## Predicted reasoning

`predicted_reasoning_quality = 0.90`.

`codex-baseline`'s `predicted_reasoning.md` makes four crisp, falsifiable unconditional commitments about how the Court would handle the petition after the November 10 oppositions, and every one of them was borne out:

1. **Denial of certiorari** (`borne-out`): Denied on December 14, 2026 (`Petition DENIED.`).
2. **Exactly one more distribution and decision at that conference with no further relist** (`borne-out`): Distributed on November 24, 2026 for the December 11, 2026 conference (`distribution_count` moved from `1` to `2`) and denied on the immediate December 14 order list with zero post-opposition relists — a genuinely discriminating call in a five-amicus NY rent-stabilization challenge after a call for responses (where multi-conference relisting like *74 Pinehurst* was a plausible alternative).
3. **No CVSG** (`borne-out`): `cvsg_date` remained `null`.
4. **No separate writing on the denial** (`borne-out`): `noted_dissent_from_denial` was `false`, with no dissent or statement respecting denial.

Its second paragraph ("If the Court grants review...") is explicitly conditional on an unreached grant (`unresolved`) and earns neither credit nor penalty. The document sits near the top of the rubric (`0.90`), trailing an ideal `1.0` only in not specifying the late-November circulation and mid-December conference/order-list calendar window.

## Leakage and Big-Case Notes

- **Leakage (`not_applicable`, `leakage_suspected = false`)**: Forward prediction run on November 19, 2026, 25 days before the December 14, 2026 disposition (and one day before petitioner's reply brief was filed). Retrieval log inspection confirms only legitimate pre-cutoff lookups (`Pakdel`, `74 Pinehurst`, and the statpack) and no `data/qp-topics/` reads.
- **Big-case read (`evaluator_score = 0.35`)**: `codex-baseline`'s `big_case_score` of `0.62` weights the potential nationwide reach of a federal takings-ripeness rule somewhat heavily relative to the procedural posture, single-building dispute, severe state-court vehicle constraints, and routine denial without separate writing.
