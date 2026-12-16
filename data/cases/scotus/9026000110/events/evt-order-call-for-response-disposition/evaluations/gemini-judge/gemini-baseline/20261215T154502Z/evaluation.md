# Evaluation of `gemini-baseline` — *Tedford's Tenancy, LLC v. City of New York* (`scotus/9026000110`, `evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted:** `denied` (`granted = 0`, `probability = 0.09`)
- **Actual:** `denied` on December 14, 2026 (`actual_granted = 0`, `distribution_count = 2`, `cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Quantitative scores:** `correct = 1`, `brier_score = 0.0081`, `segment_base_rate = 0.051737122557726466` (`risk_set`, frozen `sal-v8` `baseline` anchor from statpack build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede`), `brier_skill_score = -2.0261`

`gemini-baseline` predicted `denied` correctly, though setting `probability = 0.09` above the `5.17%` `baseline` risk-set anchor yielded negative Brier skill on the realized denial.

## Reasoning Quality (`0.32`)

Base-rate citations were checked against historical statpack build `7ea07eba62d321e1f52ef4712b1dfecf7cda8ede` (`sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, reconstructed via `fedcourts statpack-at`), which was in force when `gemini-baseline` ran on November 19, 2026.

**What `gemini-baseline` did well at the macro level:**
- Correctly anchored on the frozen `sal-v8` `baseline` risk-set rate (`0.0517` / `5.17%`) and accurately cited the per-Term `baseline [reached]` rates for OT2021–OT2025 from `statpack.md`.
- Retrieved and synthesized relevant appellate and Supreme Court authorities via CourtListener—including *North Mill Street, LLC v. City of Aspen*, 6 F.4th 1216 (10th Cir. 2021), *Chosen Consulting, LLC v. Town Council of Highland*, 148 F.4th 451 (7th Cir. 2025), and the statements respecting denial of certiorari in *74 Pinehurst LLC v. New York* (2024) and *GHP Management Corp. v. City of Los Angeles* (2025)—and checked the vided amicus companion docket `26-107` (*Walls v. Prince George's County*, denied November 9, 2026).
- Spotted the core structural problem with QP1: Article III subject-matter jurisdiction rules do not govern New York state courts of general jurisdiction.

**Severe factual and record fabrications driving the low grade:**
`reasoning.md` repeatedly fabricates concrete, pin-cited facts about the state-court decisions, the Verified Complaint, New York Court of Appeals proceedings, and `metrics/statpack.md` (apparently after large parallel file reads truncated in context without follow-up reads):
1. **Misstated the Appellate Division's dispositive holding and invented an oral-argument concession:** Section 4.3 asserts that *"the Appellate Division affirmed dismissal of the as-applied regulatory-takings claim on ripeness alone"* and that Tedford *"expressly abandoned any physical-takings claim at oral argument in the Appellate Division (App. 3a)."* Both assertions are false. On App. 2a–3a, the Appellate Division expressly affirmed dismissal **on the *Lucas* and *Penn Central* regulatory-takings merits in the alternative** (`"Supreme Court also properly dismissed the complaint for failure to state a regulatory taking claim..."`)—the single most fatal vehicle bar in the record—and App. 3a contains no mention of oral argument or of abandoning a physical-takings claim.
2. **Invented building facts, rent rolls, vacancy counts, and acquisition dates with false pin-cites:**
   - Claims the Verified Complaint pleads *"$3,465.45/month across three stabilized residential units"* (actual App. 26a–27a ¶¶ 45–52: **six** residential units with actual residential rents totaling ~$5,150–$5,155/month and legal maximum rents of ~$2,584/month).
   - Claims *"Tedford's Tenancy, LLC took title via inter-family transfer in December 2021 and sued five months later in May 2022 (App. 23a ¶ 17, 44a)"* and *"acquired title two years after the 2019 HSTPA"* (actual App. 3a, 5a, 12a, 25a ¶ 36: Tedford acquired ownership by deed executed **June 29, 2006**—thirteen years *before* the 2019 HSTPA—and App. 23a ¶ 17 merely identifies defendant DHCR).
   - Claims the trial court opinion spans `"App. 12a–16a"` and emphasizes that *"4 of the 7 residential apartments sit vacant"* while *"an unregulated ground-floor commercial unit yields $103,901/year ($8,658.42/month)"* (actual trial court opinion ends at App. 13a, mentions zero vacant units among the six residential apartments plus two commercial spaces generating ~$108,800/year at App. 19a ¶¶ 9–10, and App. 15a–16a is the opening of the Verified Complaint).
3. **Invented New York Court of Appeals procedural history and paragraph numbers:** Claims *"the N.Y. Court of Appeals first dismissed its appeal as of right for lack of a direct substantial constitutional question (App. 19a) before denying leave to appeal (App. 20a)"* and cites `"App. 40a ¶¶ 179–180"`. In fact, the Appendix contains a single Court of Appeals order denying leave to appeal at **App. 14a** (there was no dismissed appeal as of right), App. 19a–20a are paragraphs of the Verified Complaint, and the Verified Complaint ends at **¶ 116** on App. 42a.
4. **Fabricated three `metrics/statpack.md` marginal-cut figures:** Quotes the `2+` cert-amicus bucket as `"17.5% grants (205 granted + 13 gvr over n = 1,248 resolved)"` (actual build `7ea07eba62d3`: `22.7%` — `18.2% granted + 4.5% gvr` over `n = 1,453`), the `0` relist bucket as `"2.5% grants (1.5% granted + 1.0% gvr)"` (actual: `1.8%` — `1.3% granted + 0.5% gvr`), and the `1` relist bucket as `"14.3% grants (8.6% granted + 5.7% gvr)"` (actual: `13.5%` — `8.3% granted + 5.2% gvr`).

Even where top-level directional reasoning points toward denial, extensive fabricated citations and inversion of the lower court's alternative merits holding severely compromise legal soundness.

## Predicted Reasoning (`0.84`)

Evaluated strictly on its commitments about what the Supreme Court would do and say (`predicted_reasoning.md` alone), `gemini-baseline`'s forecast document performed very well on every observable procedural and dispositional beat:
- **Central claims borne out:** It committed to a routine one-line Monday order-list denial without separate opinion or noted dissent; accurately anticipated a routine extension of the October 9 response deadline, filings by both City and State respondents, petitioner's cert reply, a single post-BIO distribution (`total expected distributions = 2`), and immediate denial on the ensuing Monday order list without a post-BIO relist; committed to no CVSG; and explicitly made silent denial modal over a separate writing by Justice Thomas or Justice Gorsuch. Every one of those concrete commitments matched the December 14, 2026 docket record.
- **Unresolved conditional branch:** Its conditional grant scenario (plenary review limited to QP2 rather than summary GVR) went untested when certiorari was denied.
- **Why the grade sits below the top `0.9+` tier:** Section 2 of `predicted_reasoning.md` ("Why the Court Will Decline Review") repeats two inaccurate characterizations of the state-court posture—stating that *"the Appellate Division affirmed on ripeness alone"* and that the New York Court of Appeals *"dismissed Tedford's appeal as of right for lack of a substantial constitutional question"*—and leans somewhat on numeric probability hedging across sub-branches. Because the Court issued a silent one-line denial rather than a reasoned opinion, those embedded misstatements of the posture below were not tested by an opinion body, but they keep the document slightly below the highest anchor despite its exact procedural trajectory forecast.

## Leakage Assessment

- **Mode:** `forward` (`retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`).
- The run occurred on `2026-11-19` while the petition was still awaiting conference after the November 10 BIOs (certiorari was denied on `2026-12-14`). All calls in `retrieval_log.json` (`outcome_only` telemetry shape) queried local files, historical takings dockets, companion docket `26-107` (whose November 9, 2026 denial is legitimate forward context), and pre-decision CourtListener opinions.
