# Evaluation of `codex-baseline` — *Sessanga v. City of DeSoto Police Department, et al.* (`scotus/9026000378`, `evt-petition-disposition`)

## Quantitative Summary

- **Stage / Axis:** Certiorari disposition (`stage: cert`, `moment: distribution`)
- **Predicted vs. Actual:** Predicted `denied` at `P(grant) = 0.01`; actual outcome `denied` (`actual_granted = 0`) on December 7, 2026
- **Accuracy (`correct`):** `1`
- **Brier Score (`brier_score`):** `0.0001` (skill is computed by the harness against the stamped segment base rate)
- **Reasoning Quality (`reasoning_quality`):** `0.94`
- **Predicted Reasoning Quality (`predicted_reasoning_quality`):** `0.83`
- **Evaluator Big-Case Read (`big_case.evaluator_score`):** `0.04`

## Rationale Assessment (`reasoning.md`)

`codex-baseline` produced an exceptionally rigorous, primary-source-verified analysis (`reasoning_quality = 0.94`).

1. **Base-rate verification and methodology:** Checked via `fedcourts statpack-at` against the statpack build in force when `codex-baseline` ran (`build_sha` `f0a8cabd41e643e9a1441db9518d722d427a1768`, digest `sha256:b122cc43052b1328321031e3615601101a1b85c7dcdc87d23e5436373b03f133`), every cited figure—the frozen `sal-v8` `baseline` reached prior, OT2025 (`4.0%`, `n = 1,289`) and OT2024 (`6.0%`, `n = 1,243`) reached examples, the overall modern-cert grant-family share (`~2.8%`), Fifth Circuit grant-family shares (`3.7%` / `5.1%`), paid `relist_bucket = 0` (`1.8%` grant-family, `n = 10,204`), paid CVSG (`34.8%`, `n = 164` vs. `6.4%`, `n = 13,549`), and `cert_amicus = 0` (`3.8%`, `n = 11,109`)—matches that build. More importantly, `codex-baseline` explicitly distinguished the forward risk-set prior from terminal post-selection cuts (relists and final amicus count at disposition) and refused to multiply correlated marginal cuts.
2. **Independent legal verification and subtle issue-spotting:** Rather than taking either the petition or surface summaries at face value, `codex-baseline` verified *McLin v. Ard*, 866 F.3d 682, 689–90 (5th Cir. 2017), via CourtListener, checked the text of 28 U.S.C. § 1915(e)(2)(B) (showing why *Neitzke*'s pre-PLRA frivolousness holding does not bar failure-to-state-a-claim screening), and checked *Chiaverini v. City of Napoleon*, 602 U.S. 556 (2024). Notably, `codex-baseline` caught a genuine doctrinal detail in the Magistrate Judge's FCR (App-18)—its recitation of an any-charge probable-cause bar in tension with *Chiaverini*—and correctly explained why that tension did *not* create a substantial GVR or summary-reversal vehicle (because *Chiaverini* predated both lower-court rulings, the Fifth Circuit affirmed solely on the independent-intermediary pleading ground without reaching probable cause, and the petition framed no charge-specific probable-cause challenge).
3. **Record audit:** `codex-baseline` traced the amendment and objection history across App-6 and App-23–App-26, noticed the non-pipeline Clerk's Office omission note at App-27, and spotted the internal date discrepancy between the February 6, 2026 filing entry, the April 2026 cover / April 16 extension recital in the petition body, and the September 21, 2026 docketing date—prudently declining to speculate on a timeliness dismissal. The only minor blemishes in `reasoning.md` are two raw tool-citation tokens left in the prose and a somewhat generous framing of the case's potential national significance in its closing big-case paragraph relative to the petition's severe vehicle limits.

## Predicted reasoning

`codex-baseline`'s forecast document (`predicted_reasoning.md`) receives **`0.83`**.

The central claims of `predicted_reasoning.md`, in the order weighted by the document, were:
1. **Unexplained denial, most likely on the orders list following the December 4, 2026 conference** (`borne-out`: denied without comment on Monday, December 7, 2026).
2. **Modal forecast of zero additional distributions before disposition (4.5% probability of at least one further distribution)** (`borne-out`: `distribution_count = 1`).
3. **No Call for the Views of the Solicitor General** (`borne-out`: `cvsg_date = null`).
4. **Conditional on a grant, narrowing to a combined QP1/QP2 pleading-and-amendment issue with plenary review (75%) favored over summary disposition (25%)** (`unresolved`: certiorari was denied, so conditional grant scope and route were not tested).
5. **No separate writing or noted dissent from denial** (`borne-out`: `noted_dissent_from_denial = false`, bare `"Petition DENIED."` entry).

All testable forecasts held cleanly. Compared against the `0.75` and `1.0` rubric anchors, `predicted_reasoning.md` sits at `0.83`: slightly softer in phrasing ("most likely on the orders list following the December 4, 2026 conference") and without explicitly tying zero further distributions to the absence of a Call for a Response on an unopposed petition, while—as across this cell—calling a first-conference silent denial on an unopposed *pro se* unpublished-opinion petition reflects moderate rather than maximal pre-decision discriminating difficulty.

## Leakage Assessment

- **Mode:** `forward` (run `20261108T010928Z` on November 8, 2026; event resolved December 7, 2026)
- **Verdict:** `retrieved_outcome_material = false`, `influenced_prediction = "not_applicable"`, `leakage_suspected = false`
- **Evidence:** `retrieval_log.json` (`result_capture_coverage = 0.9231`, 36 of 39 calls captured) shows local reads of the prompt, schemas, `metrics/statpack.md`, and provisioned November 8, 2026 record, one prior-Term corpus query (`--decided-before 2026 --limit 3`), two captured CourtListener lookups of *McLin v. Ard* (`866 F.3d 682`), and three `unobserved` web calls whose logged queries targeted `28 U.S.C. § 1915` on Cornell LII and the June 2024 *Chiaverini* slip opinion (`23-50_n648.pdf`) on `supremecourt.gov`. No reads touched `data/qp-topics/` and no outcome material existed or was retrieved.
