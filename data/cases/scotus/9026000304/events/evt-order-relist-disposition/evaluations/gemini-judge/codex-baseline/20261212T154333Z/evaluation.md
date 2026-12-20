# Evaluation of `codex-baseline` — *United States v. Devonte Devon Jackson, et al.* (`scotus/9026000304`, `evt-order-relist-disposition`)

## Quantitative summary

- **Stage & outcome:** Cert-stage relist disposition (`stage: cert`, `moment: relist`). On December 11, 2026, the Supreme Court granted plenary review (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`, `disposition_basis: "standard"`), granted companion petition *United States v. Office of the New York State Attorney General* (No. 26-348), and consolidated the two cases for one hour of oral argument (`distribution_count: 2`, `cvsg_date: null`).
- **Prediction:** `predicted_disposition: "granted"`, `probability: 0.90`.
- **Scores:** `correct = 1`, `brier_score = (0.90 - 1)^2 = 0.01`. Pushing confidently to `0.90` above the stamped segment base rate yielded an excellent `0.01` Brier score. (Base-rate and skill fields are harness-stamped from the committed statpack; `codex-baseline`'s cited statpack counts and percentages were checked against its prediction-time build `17af8b835a9e3084235113a95a265347bd0bd2ba`, which has moved on in `metrics/statpack.md`.)

## Reasoning quality (`0.91`)

`codex-baseline` delivered a rigorous, well-proportioned, and tightly calibrated analysis (`reasoning.md`) grounded directly in the primary filings and opinion below:

- **Disciplined base-rate calibration without double-counting:** `codex-baseline` explicitly noted that the frozen `federal` baseline already incorporates petitioner identity—avoiding double-counting Solicitor General authorship—and justified moving upward from the stamped segment base rate (and the zero-amicus federal reference arm) on concrete post-filing features: survival past the December 4 conference into a true post-conference relist, the Ninth Circuit's express refusal to follow the Federal Circuit's *Arthrex* delegation reasoning, and the multi-district operational disruption to U.S. Attorney's Offices.
- **Smart statistical use of relist counts:** Verification against statpack build `17af8b835a9e3084235113a95a265347bd0bd2ba` confirms every count cited (`345/2,530`, `207/498`, `180/485`). Rather than misapplying the private-dominated `20.8%` pooled relist grant rate to a federal petitioner, `codex-baseline` extracted the conditional progression ratio (`983/3,513 = 28.0%` reaching a second relist given at least one) to calibrate its `0.27` `relist-increment` probability.
- **Accurate primary-text and vehicle synthesis:** Having read `petition.txt`, `decision-below.txt`, `brief-in-opposition.txt`, and `cert-reply.txt`, `codex-baseline` cleanly distinguished Question 1 (`5 U.S.C. § 3345(a)(1)`, where the Second, Third, and Ninth Circuits agreed on the question left open in *SW General*) from Question 2 (`5 U.S.C. § 3347(a)`, where *Arthrex* created tension, while fairly crediting respondents' point that *Arthrex* involved a single patent-rehearing act rather than wholesale office supervision). It evaluated all three vehicle objections (*Midland Asphalt* interlocutory jurisdiction, expiration of the 210-day FVRA clock vs. the live `§§ 509, 510, 515` delegation, and the unconfirmed Nevada U.S. Attorney nomination) with sound legal judgment.
- **Minor limitation:** `reasoning.md` treated the pairing between *Jackson* (ongoing criminal prosecutions) and companion No. 26-348 (subpoena posture) strictly as a choice of lead vehicle + hold rather than considering consolidation of the two complementary postures, and gave only brief justification for its conditional `summary-disposition-route` and `dissent-from-denial` numbers.

## Predicted reasoning (`0.76`)

`codex-baseline`'s forecast document (`predicted_reasoning.md`) made crisp, unhedged commitments across four main points:

1. **Plenary grant after the December 11 conference, zero further distributions, no CVSG (`borne-out`):** All three elements matched the December 11, 2026 plenary grant (`resolved_at: "2026-12-11"`, `distribution_count: 2`, `cvsg_date: null`).
2. **Grant covering both questions as presented (`borne-out`):** The Court granted certiorari in full without limiting the questions under `§ 3345(a)(1)` or `§ 3347(a)`.
3. **Hold of companion petition No. 26-348 (`not-borne-out`):** `codex-baseline` committed squarely to *"I expect the Court to hold the New York petition, No. 26-348, while it hears Jackson."* Instead, the December 11 order granted certiorari in No. 26-348 as well and consolidated the two cases for one hour of oral argument (`VIDED`).
4. **Conditional denial without noted dissent (`unresolved`):** Untested given the grant (and unlike its peers, the forecast document made no explicit statement about separate writings accompanying a grant order).

Under the rubric's `0.75` anchor—specific central claims mostly borne out with one secondary claim failing—the clean hits on timing, relist count, plenary route, and full two-question scope coupled with the missed call on holding rather than consolidating No. 26-348 place `predicted_reasoning_quality` at `0.76`.

## Leakage and big-case notes

- **Leakage (`not_applicable`, `leakage_suspected: false`):** Forward cell executed on `2026-12-07` (four days before resolution). `result_capture_coverage` is `0.30` because engine sub-commands inside captured JS/shell wrappers log as `unobserved`; inspection of every query confirms only provisioned files, statpack build `17af8b835a9e`, pre-resolution corpus lookups (`26-348`, `580 U.S. 288`, `15-1251`), and a blocked Congress.gov nomination search were attempted.
- **Big-case read (`evaluator_score: 0.82`):** Consolidated plenary review governing acting PAS officer eligibility under § 3345(a)(1) and office-wide delegation limits under § 3347(a) carries major separation-of-powers and Executive Branch staffing consequences across U.S. Attorney's Offices and federal agencies, bounded by its statutory scope.
