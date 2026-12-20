# Evaluation of `codex-baseline` (`scotus/9026000424` / `evt-petition-arrival-disposition`)

## Outcome and quantitative summary

This is a `cert`-stage arrival evaluation (`mode: forward`) for *Beckie Boddie v. United States District Court for the District of Maryland*, No. 26-424. The petition was distributed once on November 10, 2026 for the December 4, 2026 conference and denied on December 7, 2026 without a CVSG or noted dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `distribution_count: 1`).

`codex-baseline` predicted `denied` with `probability = 0.01`, earning `correct = 1` and `brier_score = 0.0001`, improving clearly over the stamped segment base rate.

## Reasoning quality (`0.78`)

`codex-baseline`'s `reasoning.md` displays strong statistical discipline and epistemic restraint on an arrival record where `record/documents/` had not yet been ingested, though it left easily accessible lower-court docket context unretrieved.

- **Base-rate and hazard hygiene:** Checked against the reconstructed placement-time statpack build (`1c4f550b7b75`, `sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`, under `sal-v4`), `codex-baseline` computed the exact risk-set (`reached`) `baseline` pool from `statpack.json` across strictly prior Terms OT 2017–OT 2025 (`n = 12,720`). It accurately explained why Solicitor General representation of a federal-court respondent does not shift a private petitioner out of the `private` caption class, why terminal zero-relist and no-CVSG cuts are not forward transition hazards, and why `relist-increment` from `distribution_count = 0` (`0.97`) measures reaching an initial conference rather than being relisted for a second one.
- **Restraint on caption inference:** Notably, `codex-baseline` declined to assume from the District of Maryland respondent caption alone that the case was a mandamus petition ("Naming the district court as respondent suggests litigation about judicial action or procedure, but does not establish mandamus, jurisdictional defects, or the underlying issue"). The subsequently ingested petition and appendix vindicated that caution: the Fourth Circuit proceeding (No. 26-1130) was a direct appeal from a district court order striking a nonparty Rule 60(b)(4) motion in an FTC receivership, resolved on untimely-intervention and nonparty-standing grounds rather than mandamus.
- **Under-retrieval of lower-court docket records:** Where `codex-baseline` fell short was stopping its CourtListener search after a single opinion-collection lookup (`type=o`, `court=ca4`, `docket_number=26-1130`), which returned empty because unpublished per curiam orders are often absent from the opinion index. Had `codex-baseline` queried CourtListener's docket or RECAP collections (`type=d` or `type=r`) for Fourth Circuit No. 26-1130, it would have found the docket entry metadata linking the appeal to D. Md. No. 1:18-cv-03309 (*In re Sanctuary Belize Litigation*), confirming an unpublished per curiam affirmance after informal briefing of a pro se third-party claimant's grievance. Because it left that available lower-court docket context on the table, its downward adjustment to `0.01` rested solely on surface docket clues and it left `big_case_score` null.

## Predicted reasoning (`0.68`)

Every unconditional claim in `codex-baseline`'s `predicted_reasoning.md` held up cleanly against the staged record:

1. **Routine denial without opinion (`borne-out`):** Denied summarily on December 7, 2026.
2. **Exactly one conference distribution and no subsequent relist (`borne-out`):** Distributed once on November 10, 2026 (`distribution_count = 1`) and denied after the December 4, 2026 conference.
3. **Disposition after the October 28, 2026 response deadline, during November 2026–January 2027 (`borne-out`):** Unlike forecasts assuming an early pre-deadline waiver, `codex-baseline` anchored timing after the October 28, 2026 response due date (noting waiver or extensions as contingencies), matching the actual post-deadline November 10 distribution and December 7 denial.
4. **No CVSG (`borne-out`):** `cvsg_date = null`.
5. **No dissent or statement respecting denial (`borne-out`):** `noted_dissent_from_denial = false`.

On the forecast-document rubric, `codex-baseline` sits at `0.68` — comfortably above the `0.5` generic anchor because it committed accurately to the exact single-distribution count and post-October-28 November–January disposition window with zero failed claims, yet below `0.75` because its lack of lower-court docket retrieval prevented it from saying anything specific about the underlying case posture or questions presented. Its conditional plenary-versus-summary discussion was explicitly conditioned on a grant that did not occur and is neutral.

## Leakage and big-case assessment

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward prediction executed September 28, 2026 (`result_capture_coverage = 0.897`). The three unobserved tool calls were generic web requests for Supreme Court Rule 10 and rules-guidance pages; no post-docketing or outcome material existed or was accessed.
- **Big-case read (`0.06`):** Formed independently from the full case record and outcome, this petition sits at `0.06`: while arising out of the major Sanctuary Belize FTC receivership, attracting one lot-purchaser amicus brief, and invoking Fifth Amendment due process and FTC Act § 13(b), it is a pro se claimant's vehicle-defective challenge to an unpublished procedural ruling on belated intervention and nonparty appellate standing, denied on first conference without response or dissent.
