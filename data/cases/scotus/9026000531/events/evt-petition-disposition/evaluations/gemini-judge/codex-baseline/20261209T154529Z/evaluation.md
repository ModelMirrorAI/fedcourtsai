# Evaluation of `codex-baseline` — `scotus/9026000531` (`evt-petition-disposition`)

## Outcome and Quantitative Scoring

On December 7, 2026, following a single distribution for the December 4, 2026 conference and a prior waiver of response by the United States, the Supreme Court denied the petition for a writ of certiorari in *John O. Green v. United States*, No. 26-531 (`actual_disposition = "denied"`, `actual_granted = 0`, `disposition_basis = "standard"`, `signals.distribution_count = 1`, `signals.cvsg_date = null`, `noted_dissent_from_denial = false`).

- **Categorical accuracy (`correct`):** `1` (`codex-baseline` predicted `denied`, matching `actual_disposition = "denied"`).
- **Brier score (`brier_score`):** `0.0001` (`(0.01 - 0)^2` from `probability = 0.01` against `actual_granted = 0`).
- **Base-rate skill fields:** `segment_base_rate`, `brier_skill_score`, and `base_rate_basis` are left `null` for the harness stamp (`stamp-cell --role evaluator`) to populate deterministically against the stamped segment base rate. Rebuilding the prediction-time statpack via `fedcourts statpack-at` (`build_sha: f0d231f812c5c41c88854f52d9aadad4e2769682`) confirmed that every historical statpack count and marginal cut `codex-baseline` cited in `reasoning.md` accurately matched the build in force on November 6, 2026.

## Reasoning Quality (`reasoning.md` — `0.93`)

`codex-baseline` delivered a thorough, methodologically disciplined legal and statistical analysis grounded in a complete reading of the provisioned 42-page `petition.txt` (including Appendices A–D):

- **Statistical rigor:** `codex-baseline` properly anchored on the frozen `cert_anchor` rather than substituting terminal-band figures, and explicitly articulated why overlapping marginal statpack cuts (zero relists, no CVSG, zero amici, Fifth Circuit origin) cannot be multiplied together as independent likelihood ratios and why terminal relist/amicus tables describe terminal states rather than forward transition probabilities from a first distribution.
- **Close record inspection:** Unlike a superficial scan of the petition body, `codex-baseline` read all four bound appendices and caught two telling details: (1) although the petition body asserted that the Fifth Circuit denied a certificate of appealability (COA) "without explanation," Judge Jones's unpublished two-page order in Appendix A (pp. 1a–2a) explicitly recited the *Slack v. McDaniel*, 529 U.S. 473, 484 (2000), two-prong procedural COA standard and held that Green failed to make the required showing; and (2) Appendix B (pp. 11a–14a) also rejected an alternative § 2255(f)(2) attorney-confidentiality impediment theory not renewed in the questions presented. `codex-baseline` also accurately qualified *Clay v. United States*, 537 U.S. 522, 527 (2003), recognizing that *Clay*'s specific holding addressed unpetitioned judgments while its defendant-specific finality statement left Green's co-defendant theory without textual or appellate support.
- **Minor weakness:** Conditional on a grant, `codex-baseline` placed `summary-disposition-route` at `0.65` largely because the petition's conclusion asked in the alternative for a remand directing issuance of a COA. Where no intervening precedent exists and the underlying timeliness rule is contested as *res nova*, summary vacatur of a circuit COA denial is less dominant relative to plenary review than `0.65` suggests—though at `0.01` overall grant probability `codex-baseline` transparently noted this represented only `0.0065` unconditional mass.

## Forecast Document Quality (`predicted_reasoning.md` — `0.78`)

Every observable commitment in `codex-baseline`'s `predicted_reasoning.md` was borne out by the December 7, 2026 order and final docket snapshot:

1. **Unexplained denial following the December 4, 2026 conference** — borne out (`actual_disposition = "denied"` on December 7, 2026).
2. **Zero further distributions or relists** — borne out (`signals.distribution_count = 1`, no call for response or relist).
3. **No CVSG** (correctly distinguishing a call for response when the United States is already the respondent) — borne out (`signals.cvsg_date = null`).
4. **No dissent or statement respecting denial** — borne out (`noted_dissent_from_denial = false`).

Its conditional grant discussion (predicting focus on a narrowed Question 2 and summary disposition) went untested because certiorari was denied (`status = "unresolved"`), earning neither credit nor penalty. Under the forecast-document rubric, `0.78` reflects clean, unhedged accuracy across all observable procedural and disposition axes, bounded below the top anchor because an unexplained first-conference denial on a waived, splitless petition was already the overwhelming modal expectation from the pre-decision record and slightly more of the document's space was devoted to untested conditional grant framing without pinpointing the Monday, December 7 order-list date.

## Leakage Audit

Clean forward run (`mode = "forward"`, `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`). The prediction ran on `2026-11-06`, 31 days before the `2026-12-07` denial order. Audit of all 35 calls in `retrieval_log.json` (`result_capture_coverage = 0.8857`) shows only reads of provisioned files and `metrics/statpack.md`, one historical corpus query (`--citation '537 U.S. 522' --decided-before 2026`), four captured CourtListener MCP reads of *Clay* (2003) and *Slack* (2000), and four unobserved provider web searches querying those same 2000/2003 precedents. The 2023 certiorari denials referenced in `reasoning.md` are the prior direct-review petitions (`22-508` and `22-729`) bound in Appendices C–D, not the disposition of No. 26-531, and no `data/qp-topics/` path was accessed.

## Big-Case Assessment

`evaluator_score = 0.05`. *Green v. United States* presents a narrow, fact-bound § 2255(f)(1) timeliness question arising from an unpublished single-judge Fifth Circuit COA denial for an individual petitioner who had already completed his six-month custodial sentence, with no circuit conflict, a Solicitor General waiver, zero amicus participation, and a routine first-conference denial without separate writing.
