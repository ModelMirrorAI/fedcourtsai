# Evaluation of `codex-baseline` — `scotus/9026000201` (`evt-order-relist-disposition`)

## Outcome and Quantitative Summary

On December 11, 2026, the Supreme Court granted certiorari in No. 26-201 on the plenary track (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`, `signals.distribution_count: 2`), consolidating it with No. 26-199 for one hour of oral argument and specifying the neutral question presented (`"Whether the enforcement provisions of the Horseracing Integrity and Safety Act are facially unconstitutional under the private-nondelegation doctrine."`).

`codex-baseline` predicted `granted` at `probability: 0.94`, earning `correct: 1` and the strongest Brier score in the cell (`0.0036`), substantially outperforming the stamped segment base rate.

## Reasoning Quality (`0.90`)

`codex-baseline`'s `reasoning.md` is concise, tightly cited to the record, and well-calibrated at `0.94`:

- **Accurate synthesis of quantitative priors and post-remand doctrine.** `codex-baseline` integrated the frozen `federal` salience-band prior and within-band amicus reference (identifying Repole Stable's shared amicus brief), recognized that the paid-segment relist buckets mix petitioner classes and pre-conference reschedules, and grounded its move to `0.94` in the direct post-remand split between the Fifth Circuit's June 11, 2026 facial invalidation and the Sixth Circuit's *Oklahoma v. United States* (`163 F.4th 294, 312–16`) after the 2025 *FCC v. Consumers' Research* GVR (verified against `same-question.json` / No. 24-429).
- **Disciplined verification of circuit and brief details.** Unlike an unverified reading of the circuit split, `codex-baseline` checked CourtListener for post-GVR Eighth Circuit opinions in *Walmsley* and deliberately refrained from assuming a third post-remand circuit holding. It also pinpointed the key substantive friction in the filings (the FTC's December 2025 pre-approval rule for subpoenas and civil suits versus Texas's structural response that agency self-restraint cannot cure an unconstitutional statutory grant) as well as the specific positions of National Horsemen, Gulf Coast, and Texas and the § 1291 withdrawn-claims finality issue surrounding fallback vehicle *Oklahoma* (No. 25-1325).
- **Minor analytical gaps.** In accounting for its remaining `6%` non-grant tail and `8%` summary-route conditional probability, `codex-baseline` grouped "Selecting that case [*Oklahoma*] or the Authority's petition alone" without explaining why the Court would plausibly grant the private Authority's petition (No. 26-199) from the same Fifth Circuit judgment while leaving the Solicitor General's parallel petition (No. 26-201) behind, or breaking down how much of a hold behind *Oklahoma* resolves as a GVR versus a denial. It also omitted the sixth synchronized petition (No. 26-430) and the mandate-stay posture (the 2024 Supreme Court stay and the Fifth Circuit's July 2026 stay expiring on denial).

## Predicted reasoning (`0.95`)

`codex-baseline`'s `predicted_reasoning.md` is the strongest forecast document in the cell—concise, discriminating, and borne out on every single central commitment:

- **Every discriminating call held up.** In two crisp paragraphs, `codex-baseline` committed directly to: (1) a plenary grant for full briefing and oral argument consolidated with the Authority's No. 26-199; (2) action out of the December 11, 2026 conference with no further relist (and no CVSG); (3) adopting the enforcement question in the **neutral terms both sides accepted** rather than the government's contested `"assist"` phrasing; and (4) leaving the cross-petitions' rulemaking and Appointments Clause questions outside the grant.
- **Why `0.95`.** Calling the Court's explicit adoption of the neutral reformulated question presented—a genuinely discriminating pre-decision question on which competent readers of the record split—while also getting immediate December 11 action, zero further relists, plenary routing, and consolidation solely with No. 26-199 right earns near the very top of the rubric, shaded from `1.0` only for mild qualifiers (`"will likely consolidate"`, `"I expect"`). Its brief conditional-on-denial sentence was untested and does not affect the grade.

## Leakage Check

Clean (`mode: "forward"`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`). The prediction ran on December 7, 2026—four days before the December 11, 2026 conference and grant order—and its tool log (`0.29` result capture) and prose reflect strictly pre-decision record reads, corpus queries on Nos. 24-429 and 25-1325, and a CourtListener check on Eighth Circuit *Walmsley* opinions.
