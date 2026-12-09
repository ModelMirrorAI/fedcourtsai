# Evaluation of `codex-baseline` — *John O. Green v. United States* (`scotus/9026000531`, `evt-petition-arrival-disposition`)

## Outcome and Quantitative Summary

- **Stage / Moment:** `cert` / `arrival` (`opened_at`: `2026-10-21`, `resolved_at`: `2026-12-07`)
- **Outcome:** `actual_disposition = "denied"`, `actual_granted = 0`, `distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`
- **Prediction:** `predicted_disposition = "denied"`, `granted = 0`, `probability = 0.008`
- **Disposition Accuracy (`correct`):** `1`
- **Brier Score (`brier_score`):** `(0.008 - 0)^2 = 0.000064` (substantially outperforming the stamped segment base rate)

## Reasoning Quality (`reasoning_quality = 0.92`)

`codex-baseline` presented a rigorous, record-grounded arrival analysis that examined the full provisioned petition and appendices, verified governing Supreme Court precedents directly, and maintained strict statistical discipline:

1. **Base-rate anchoring and forward-hazard discipline:** Because `codex-baseline` ran on `2026-10-21` (`run_id = 20261021T211131Z`), its base-rate calculations were verified against historical statpack build `eb6830084a18` (`sha256:f6c3af155898c161beb3ba174781949a02784094085267d79a074680a859b1ba`) reconstructed via `fedcourts statpack-at`, rather than the currently committed statpack. Against `eb6830084a18`, `codex-baseline`'s unrounded prior-Term (OT2017–OT2025) `sal-v4` `baseline` reached calculation (properly excluding OT2026) was exact, its distinction between terminal relist/CVSG table cuts and forward arrival hazards was methodologically sound, and its downward adjustment to `0.008` relative to the stamped segment base rate was well-calibrated.
2. **Close reading of Appendices A–D and precedent verification:** `codex-baseline` read the complete 42-page `petition.txt`, carefully distinguishing the antecedent 2023 direct-review certiorari denials in Appendices C and D from the target collateral-review petition and even noting the district court's unappealed rejection of Green's alternative 28 U.S.C. § 2255(f)(2) governmental-impediment theory in Appendix B (correctly declining to treat an unpresented alternative theory as an independent vehicle bar). Using CourtListener MCP, it verified *Clay v. United States*, 537 U.S. 522, 527 (2003), and *Slack v. McDaniel*, 529 U.S. 473, 484 (2000), explaining clearly why Green's own certiorari denial fixed individual finality, why Supreme Court Rule 13.3's common rehearing window does not reopen a denied separate petition, and why Appendix A's express reliance on *Slack* plus the petition's failure to develop an underlying constitutional claim left Question Presented 2 with little standalone force.
3. **Minor internal tension on conditional summary disposition and stakes:** Two secondary judgments slightly temper an otherwise top-tier rationale. First, `codex-baseline` assigned a `0.60` conditional probability to `summary-disposition-route` premised primarily on *"a limited corrective remand concerning the COA threshold under Slack,"* which sits in mild tension with its own demonstration two paragraphs earlier that the Fifth Circuit order in Appendix A expressly cited *Slack* and that the petition failed to develop the debatable constitutional claim required by *Slack*'s second prong. Second, its `big_case_score` of `0.18` modestly overstated the generalizability of a rare two-separate-petitions timing quirk arising from unpublished orders.

## Predicted reasoning

**Grade: `predicted_reasoning_quality = 0.85`**

`codex-baseline`'s `predicted_reasoning.md` makes four clear unconditional commitments regarding the petition's disposition and docket trajectory, all four of which were borne out by `outcome.json` and the `2026-12-07.json` docket snapshot:

1. **Unexplained denial of certiorari without accompanying opinion, noted dissent, or separate statement (`1.5%` dissent probability)** — Borne out (`actual_disposition = "denied"`, `noted_dissent_from_denial = false`, unexplained `Petition DENIED.` order on December 7, 2026).
2. **One conference distribution beyond the zero-distribution baseline (`98%` probability of `>= 1`), with denial at first consideration and no relist** — Borne out (single distribution on November 4, 2026 for the December 4, 2026 conference and denial on December 7, 2026; `distribution_count = 1`).
3. **Disposition after November 20, 2026, within a December 2026 to February 2027 window** — Borne out (denied December 7, 2026).
4. **No CVSG (`0.2%` probability), distinguishing ordinary Solicitor General participation for respondent United States from an invited brief** — Borne out (`cvsg_date = null`).

Its conditional-on-grant paragraphs (predicting a `60%` chance of a cert-order corrective COA remand under *Slack* or, on plenary review, retention of an individual-judgment finality rule) were untested due to the denial and carry neither credit nor penalty. `codex-baseline` earned `0.85`—above `0.75` and slightly ahead of `gemini-baseline` because it committed to an accurate December 2026–February 2027 disposition window alongside first-conference unexplained denial, and slightly below `claude-baseline` because it left the Solicitor General's response step open ("including any opposition or requested response" / "or a response extension") rather than calling the SG waiver and absence of a CFR.

## Leakage and Big-Case Assessment

- **Leakage (`not_applicable`, `leakage_suspected = false`):** `retrieval_log.json` (`mode = "forward"`, `result_capture_coverage = 0.946`) confirms execution on `2026-10-21T21:16Z–21:19Z`, 47 days before the December 7, 2026 denial. The only external queries were precedent lookups for *Clay v. United States* (`537 U.S. 522`, 2003) and *Slack v. McDaniel* (`529 U.S. 473`, 2000); no outcome material existed or was retrieved.
- **Evaluator `big_case` read (`0.06`):** Routine, splitless § 2255 timeliness/COA dispute from an unpublished single-judge order for a petitioner who had already served his six-month custodial sentence, resolved on an SG waiver at a single conference with zero amici and no separate writing.
