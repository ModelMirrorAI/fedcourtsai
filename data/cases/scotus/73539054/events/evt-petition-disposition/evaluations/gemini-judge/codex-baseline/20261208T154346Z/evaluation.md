# Evaluation — `codex-baseline`

## Outcome and quantitative summary

On December 7, 2026, the Supreme Court denied certiorari in *Sprint Corporation, nka Sprint LLC, et al. v. Federal Communications Commission, et al.* (No. 25-1422) without noted dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `noted_dissent_from_denial: false`), following two relists after its initial October 14, 2026 distribution (`distribution_count: 3`, `cvsg_date: null`).

`codex-baseline` predicted `"denied"` (`correct = 1`) with `P(grant) = 0.18`, yielding `brier_score = 0.0324`. Because the committed statpack migrated salience versions after this October 19, 2026 run (`20261019T142611Z`), `codex-baseline`'s base-rate citations were checked against historical statpack build `eb6830084a18` (and checkout-slack alternative `886549a3ac32`) reconstructed via `fedcourts statpack-at`. Skill over the anchor is evaluated by the harness against the stamped segment base rate.

## Reasoning quality (`0.82`)

`codex-baseline` produced a thorough, accurate, and methodologically disciplined analysis in `reasoning.md`:

- **Base-rate discipline:** Audited against prediction-time statpack build `eb6830084a18` (and `886549a3ac32`), `codex-baseline` pooled the exact `sal-v4` `baseline` reached-rate counts strictly prior to Term 2025 (OT2017–OT2024) and properly distinguished that forward risk-set anchor from terminal relist cuts in the modern-cert tables.
- **Record command and legal accuracy:** Unlike superficial summaries of the filings, `codex-baseline` engaged the petition, brief in opposition, cert reply, and relevant sections of the D.C. Circuit's opinion in the appendix. It pinpointed the single strongest substantive barrier to a GVR on Question 1: the D.C. Circuit had already assumed a full de novo jury trial on law and fact was available under 47 U.S.C. § 504(a) before compulsory payment and rested on waiver (App. 17a–21a), so *FCC v. AT&T, Inc.*, 608 U.S. 531 (2026), did not undermine a load-bearing premise below. It also accurately weighed *AT&T*'s express reservation of the "misled into paying" theory (608 U.S. at 548 n.5), the preservation objection below, *McLaughlin Chiropractic Associates, Inc. v. McKesson Corp.*, 606 U.S. 146 (2025), and the August 2026 denial of Verizon's parallel rehearing request—while fairly crediting petitioners' reply distinction between rehearing after plenary affirmance and an initial cert petition.
- **Statutory questions (QPs 2 and 3):** `codex-baseline` accurately noted that the Second Circuit agreed with the D.C. Circuit on CPNI in *Verizon* (leaving no circuit split while the underlying location-data programs had been discontinued) and carefully parsed the tension on Question 3 between the D.C. Circuit's footnote finding part of the "single act or failure to act" phrasing forfeited (App. 37a n.6) and its merits sentence calling the FCC's per-relationship counting "reasonable" (App. 37a).
- **Where the rationale lost ground:** After laying out formidable preservation, vehicle, and parity barriers to even a low-cost GVR, `codex-baseline` adjusted upward more than threefold above the stamped segment base rate to `P(grant) = 0.18`. While the two subsequent relists confirm that `codex-baseline` was right to treat the GVR request as drawing more conference scrutiny than a perfunctory denial, `0.18` overweighted the probability that the Court would actually grant and vacate over the Solicitor General's opposition after refusing Verizon similar relief.

## Predicted reasoning (`0.62`)

In `predicted_reasoning.md`, `codex-baseline` led with four central commitments:

1. **Denial without separate writing (`borne-out`):** Correctly forecast that the Court would deny certiorari with no explanatory opinion, noted dissent, or statement respecting denial.
2. **Disposition window and relist path (`not-borne-out` on modal relist call):** Correctly forecast disposition in the November–December 2026 window (resolved December 7, 2026) and specifically noted that if further consideration occurred, "one or two additional distributions are the most likely course," which matched the two relists that materialized. However, its primary baseline commitment—"ordinarily without another distribution" (`P = 0.28`)—did not hold once the petition was relisted on November 9 and November 30 (`distribution_count: 3`).
3. **No CVSG (`borne-out`, low discriminating weight):** Correctly forecast no CVSG given that federal respondents had already filed a substantive opposition through the Solicitor General.
4. **Conditional grant route (`unresolved`):** Its detailed conditional forecast (cert-order GVR on Question 1 rather than plenary review, with Question 3 stronger than Question 2 if set for argument) was never tested because certiorari was denied, earning neither credit nor penalty.

Overall, the forecast document got the disposition, timing window, and silence of the denial order right, and hedged sensibly toward a one-to-two-relist secondary path, but missed on its modal zero-relist call.

## Leakage audit

Clean forward cell (`mode: "forward"`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`). All 32 logged calls ran on October 19, 2026, nearly seven weeks before the December 7, 2026 order; captured commands touched only local prompts/schemas, `metrics/statpack`, and provisioned `scotus/73539054` artifacts, and the three unobserved `web-search` calls queried only Supreme Court Rule 10 (`2023RulesoftheCourt.pdf`), as disclosed in `retrieval.md`.
