# Evaluation — `codex-baseline` (`scotus/9026000096` / `evt-order-relist-disposition`)

## Outcome and Quantitative Summary

On December 16, 2026, the Supreme Court entered a standard plenary grant order (`actual_disposition = "granted"`, `actual_granted = 1`, `disposition_route = "plenary"`, `disposition_basis = "standard"`) following the petition's second conference distribution (`signals.distribution_count = 2`, `cvsg_date = null`, `writing_roles = null`).

- **Predicted disposition**: `"granted"` (`correct = 1`)
- **Predicted grant probability**: `0.82` (`brier_score = 0.0324`, the lowest Brier error in the cell; beat the stamped segment base rate, with `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` stamped by the harness)
- **Reasoning quality (`reasoning.md`)**: `0.90`
- **Predicted reasoning quality (`predicted_reasoning.md`)**: `0.70`
- **Leakage**: `not_applicable` (`leakage_suspected = false`; genuine forward run on `2026-12-07T17:07:31Z`, nine days prior to the `2026-12-16` grant order)

## Assessment of `reasoning.md` (`0.90`)

`codex-baseline` produced the strongest and best-evidenced `reasoning.md` in the cell, pairing exact statistical discipline with primary-source congressional verification that neither peer matched. Candidate base-rate figures were verified against the prediction-time statpack build `17af8b835a9e` (`sha256:2b5675e96b1ab1ce0cc5be1239376484033d1384e31c6becac07bf2416bc3dd5`, rebuilt via `fedcourts statpack-at`).

**What worked well:**
1. **Primary-source legislative verification**: Rather than relying on secondary news or blog snippets to guess whether Congress was about to ratify the Pocatello land exchange and moot the petition, `codex-baseline` pulled the primary GovInfo bill-status and full-text XML for both Senate bill `S. 4784` and House-engrossed `H.R. 8800`, plus December 7 House Rules and Armed Services committee pages. It verified directly that while Senate-reported `S. 4784 § 1091(b)` ratified patent `No. 11-2021-0002`, `S. 4784` had not advanced past a July 27 motion to proceed, **and** House-passed `H.R. 8800` contained no parallel ratification provision at all—nor had any bicameral NDAA conference text been posted as of December 7. That primary-source finding grounded a concrete, well-calibrated assessment of why bicameral enactment could easily fail or slip past certiorari, directly supporting its `0.82` grant probability.
2. **Exact statpack literacy without double-counting**: Every numerator and denominator cited in `reasoning.md`—the `51 of 61` (`83.6%`) `cert_amicus_line` `some` arm, the paid relist tiers (`345 of 2,530` at one relist, `207 of 498` at two, `180 of 485` at three or more, pooling to `732 of 3,513 = 20.8%` conditional on reaching a first relist), and the paid `2+` amicus tier (`332 of 1,460`)—matches prediction-time statpack build `17af8b835a9e` to the integer. Even better, `codex-baseline` explained clearly *why* the pooled paid relist and amicus slices are diluted by non-federal petitions and pre-conference reschedules, treating the amicus-conditioned federal reference as contextual confirmation rather than an additive per-brief boost, and checking that shared amici across `26-96` and `26-109` were not double-counted.
3. **Crisp legal synthesis**: It distilled both sides' cert-stage arguments accurately and without doctrinal missteps, including why Simplot's proffered D.C. Circuit comparator (*National Coal Ass'n v. Hodel*) turned on an express statutory exchange exception rather than creating a square circuit conflict.

**Minor limitations:**
1. **Compressed statutory and arithmetic detail**: `reasoning.md` compressed the underlying statutory repeal mechanics (such as FLPMA's repeal of 251 statutes including the 1926 Fort Hall isolated-tracts Act) into a few sentences and left the exact arithmetic partition between plenary grant, *Munsingwear* GVR, and denial implicit rather than writing out the four-way probability table explicitly.

## Predicted reasoning (`0.70`)

`codex-baseline`'s three-paragraph forecast document (`predicted_reasoning.md`) led cleanly with the right substantive disposition and route, but missed its explicit call for a third distribution and committed to fewer specific order details than its peers:

1. **Plenary grant on Interior's single question presented before district-court remedy selection (`borne-out`)**: The opening paragraph committed directly to a grant for briefing and argument on Interior's single question as presented, rejecting the Tribes' interlocutory-remedy objection. The December 16 plenary grant order (`actual_disposition = "granted"`, `disposition_route = "plenary"`, `disposition_basis = "standard"`) bore this out cleanly.
2. **One further distribution after December 11 while tracking legislation (`not-borne-out`)**: Paragraph 2 stated: *"The petition has been distributed twice, for December 4 and December 11. I expect one further distribution, narrowly, while the Court tracks legislation that would ratify the exchange."* In fact, the Court granted certiorari directly out of the December 11 conference (`signals.distribution_count = 2`), without a third distribution.
3. **No CVSG (`borne-out`)**: Correctly ruled out because the Solicitor General filed Interior's petition and reply (`signals.cvsg_date = null`), though structural for a federal petitioner.
4. **Conditional *Munsingwear* GVR and conditional unsigned denial (`unresolved`)**: Neither pre-grant legislative ratification nor denial occurred (`unresolved`), and the remark that *"I expect the Court to consider Simplot's companion petition alongside Interior's"* did not commit specifically to consolidation versus a hold.

Under the rubric's `0.75` anchor (specific central claims mostly borne out, with one failed secondary/procedural call) and specificity rule, `0.70` reflects a clean plenary-grant call offset by the missed third-distribution forecast and lighter specificity on grant-order mechanics and companion-docket disposition.

## Leakage and Big-Case Notes

- **Leakage**: Clean forward run (`2026-12-07T17:07:31Z` vs. `resolved_at = 2026-12-16`). Retrieval log (36 calls, `result_capture_coverage = 0.3056`) shows only pre-resolution local statpack/corpus lookups and December 7 fetches of public legislative XML/HTML from `govinfo.gov`, `rules.house.gov`, and `armedservices.house.gov`.
- **Big-case read (`0.68`)**: Independent evaluator stakes score is `0.68`, reflecting a substantial Western public-lands and Indian cession-act plenary grant with Superfund-remediation and multi-state amicus stakes, below top-tier constitutional or nationwide structural blockbusters.
