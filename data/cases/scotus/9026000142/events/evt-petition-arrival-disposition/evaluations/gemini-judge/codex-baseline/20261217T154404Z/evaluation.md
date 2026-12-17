# Evaluation of `codex-baseline` — `scotus/9026000142` (`evt-petition-arrival-disposition`)

## Outcome and Quantitative Accuracy

- **Stage / moment:** `cert` / `arrival`
- **Predicted:** `granted` at `P = 0.74`
- **Actual:** `granted` (`actual_granted = 1`, `disposition_route = plenary`, `resolved_at = 2026-12-16`, `distribution_count = 2`, `cvsg_date = null`)
- **Accuracy & Brier:** `correct = 1`, `brier_score = 0.0676`. The baseline comparison (`segment_base_rate`, `brier_skill_score`, and `base_rate_basis`) and mechanical `claim_scores` are computed and stamped by the harness against the stamped segment base rate.

## Reasoning Quality (`0.93`)

`codex-baseline`'s `reasoning.md` is a model arrival-moment legal and statistical analysis.

- **Exact base-rate and mechanical framing:** Verified against the prediction-time statpack build `ab6fb84c09a6` (reconstructed via `fedcourts statpack-at`), `codex-baseline` pooled the exact strictly-prior OT2017–OT2025 `federal`-band risk-set counts under its frozen `sal-v3` context, explained why the arrival population rather than the terminal zero-relist bucket governs, and likewise pooled the strictly-prior paid-petition cert-order share among grants before adjusting downward for the lack of any intervening GVR authority. It also drew the exact distinction between `relist-increment` from zero distributions (whether `distribution_count` rises above `0` at initial distribution) and actual post-conference relisting.
- **Precise statutory and procedural grasp:** `codex-baseline` zeroed in on the exact textual question in `petition.txt`—whether 28 U.S.C. § 2679(d)(2)'s words `"before trial"` constrain only certification for state-court removal or also bar post-trial recertification and substitution after timely pre-trial removal—and weighed all material certworthiness factors: the United States' institutional posture as petitioner, the sitting President's exposure to an $83.3 million judgment, the published Second Circuit ruling and three-judge en banc dissent, and the statutory off-ramp avoiding broader constitutional presidential-immunity questions.
- **Well-calibrated adjustment:** Equally important, `codex-baseline` identified the real pre-BIO vehicle risks—no square circuit conflict on a certify-decertify-recertify sequence, the Second Circuit's reliance on waiver and equitable finality alongside statutory timing, and the remaining fact-intensive scope-of-employment inquiry on remand—and used them to justify a disciplined modest upward adjustment above the stamped segment base rate to `0.74` rather than overconfident certainty. Both the direction and the magnitude of that adjustment proved sound when the Court granted plenary review.

## Predicted reasoning (`0.78`)

`codex-baseline`'s `predicted_reasoning.md` made sharp, specific commitments on conference path, timing, plenary disposition, and order scope, matching the `0.75` rubric anchor ("central claims are specific and mostly borne out; one secondary claim failed"):

1. **Initial distribution after response, one relist, and disposition in the first part of OT2026 (`borne-out`):** Nailed both the relist count and the timing window. Following the October 30 consolidated BIO (`VIDED` with No. 26-141) and November 16 reply, the petition was distributed on November 17, 2026 (for the December 4 Conference), relisted **once** on December 7, 2026 (for the December 11 Conference, `distribution_count = 2`), and decided on **December 16, 2026**—squarely in the first part of OT2026.
2. **Plenary grant over denial or cert-order summary disposition (`borne-out`):** Correctly forecast a plenary grant rather than denial or GVR/summary order (`actual_disposition = granted`, `disposition_route = plenary`).
3. **Grant-order narrowing or reformulation of the Question Presented (`not-borne-out`):** Specifically forecast that on grant the Court would "probably narrow or reformulate the question to ask whether, after an action begun in state court was timely certified and removed under 28 U.S.C. 2679(d)(2), the Attorney General may recertify and obtain substitution after a federal trial." In reality, the December 16, 2026 docket entry reads simply `"Petition GRANTED."`—an unqualified grant of the Solicitor General's Question Presented as written, with no narrowing or reformulation in the order.
4. **No CVSG (`borne-out`):** Correctly excluded a CVSG (`cvsg_date = null`), though virtually entailed by the United States being petitioner.
5. **Downstream merits scope and vacate-and-remand judgment (`unresolved`):** Predictions that the merits decision will avoid deciding substantive scope-of-office in the first instance and vacate and remand rather than terminate the suit cannot be settled by this cert-stage record.

The conditional dissent-from-denial forecast was untested. Because `codex-baseline` called the plenary grant, the exact one-relist conference sequence, and the December / early-OT2026 disposition window accurately, while missing on its specific prediction that the grant order would reformulate the Question Presented, it earns `0.78`.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward-mode prediction executed on August 16, 2026, four months before the December 16, 2026 grant order. Full result capture (`1.0`) confirms reads limited to provisioned arrival inputs, committed statpack files, local schema/validation code, and one pre-cutoff CourtListener search that returned HTTP 429.
- **Big-case read (`0.78`):** Plenary Supreme Court grant on a Solicitor General petition testing post-trial Westfall Act recertification in an $83.3 million defamation judgment against the sitting President; major national visibility and executive-liability stakes, tempered by the narrow procedural posture under 28 U.S.C. § 2679(d)(2).
