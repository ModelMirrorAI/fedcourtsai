# Evaluation of `claude-baseline`

## Outcome and Accuracy

On December 11, 2026, the Supreme Court granted the petition for a writ of certiorari (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`), consolidated it with the Horseracing Integrity and Safety Authority's companion petition in No. 26-199, and allotted one hour for oral argument on the facial constitutionality of HISA's enforcement provisions under the private-nondelegation doctrine (`2026-12-12.json`). Before granting, the Court distributed the petition twice — first on November 4, 2026 for the Conference of December 4, 2026, and again on December 7, 2026 for the Conference of December 11, 2026 (`signals.distribution_count: 2`, `cvsg_date: null`).

`claude-baseline` predicted `granted` (`granted: 1`) at `probability: 0.95`, earning `correct = 1` and `brier_score = 0.0025`, substantially outperforming the stamped segment base rate.

## Reasoning Quality (`0.95`)

`claude-baseline`'s `reasoning.md` is an exemplary arrival-moment analysis. Because the repository's currently committed statpack uses `sal-v10` whereas this prediction froze `band: federal` under `sal-v3`, base-rate usage was verified against the prediction-time statpack reconstructed via `fedcourts statpack-at` (`build_sha: 02dd6a20fccc232651e3e13cdea3da3066e41c5b`, digest `sha256:5b70d73d2cadac0dff2091d5aa32536fb116a3366f76592493006ca63337d0cc`). Against that build, `claude-baseline` properly pooled the `federal` band's risk-set (`reached`) rows strictly across prior Terms (OT2017–OT2025), correctly noted why the risk-set and terminal figures coincide in the top band, and rightly declined to apply any downward adjustment for `distribution_count == 0` because zero distributions define the arrival moment rather than an adverse docket signal.

From that anchor, `claude-baseline` marshaled every load-bearing case-specific factor disclosed by the full petition text:
1. **Facial invalidation of an Act of Congress** brought to the Court by the Solicitor General on behalf of the FTC.
2. **Acknowledged, direct circuit conflict** between the Fifth Circuit below and the Sixth Circuit in *Oklahoma v. United States* over the same enforcement provisions of the amended statute.
3. **Prior Supreme Court investment in this exact case**, specifically both the October 2024 stay of the Fifth Circuit's mandate (No. 24A287) and the August 2025 GVR in light of *FCC v. Consumers' Research*, after which the Fifth Circuit reissued its constitutional invalidation on remand — showing that non-plenary percolation and GVR off-ramps were already exhausted.
4. **Calibrated residual uncertainty**, correctly identifying companion-docket routing risk with No. 26-199 (the small chance that the Court might grant only the Authority's petition and hold or deny No. 26-201) and legislative re-amendment mootness as the primary reasons to stop at `0.95` rather than `0.99`.

The rationale for the auxiliary expectations in `reasoning.md` (whose quantitative `claims` rows are scored separately by the harness) was equally coherent, particularly in distinguishing arrival-moment forward conference survival from terminal zero-relist counts and recognizing why an administrative companion-routing denial would not draw a noted dissent. `claude-baseline` also transparently documented the truncation boundary in `petition.txt` and the absence of a brief in opposition at docketing.

## Predicted reasoning (`0.86`)

`claude-baseline`'s `predicted_reasoning.md` made concrete, discriminating commitments at docketing, most of which held up cleanly against the resolved record:

- **Consolidated plenary grant (`borne-out`):** Correctly called that the Court would grant No. 26-201, consolidate it with the Authority's companion petition in No. 26-199, and set the cases for plenary briefing and oral argument rather than issuing a second GVR or summary reversal.
- **Briefing sequence and distribution/relist count (`borne-out`):** Correctly anticipated mid-September briefs in opposition (filed September 11 and 16, 2026) and specifically forecast "one to two total distributions before the grant (the modern Court routinely relists once before granting)" with a grant within one to three conferences of first distribution — matching the realized two-distribution path (`12/4/2026` conference relisted once to `12/11/2026`, then granted).
- **Calendar timing of first distribution and grant (`not-borne-out`):** Specifically projected first distribution for the late-September or early-October conference and a grant order "by early November 2026." In reality, following the September 30 cert reply, first distribution did not occur until November 4, 2026 (for the December 4 conference), and the grant issued on December 11, 2026.
- **No CVSG (`borne-out`):** Correctly forecast that no CVSG would issue with the Solicitor General as petitioner.
- **Question presented verbatim adoption (`not-borne-out`):** Forecast that the Court would take the SG's single question presented "as written" with no modification needed. While the Court granted the single substantive question on whether HISA's enforcement provisions are facially unconstitutional under the private-nondelegation doctrine, the December 11, 2026 grant order explicitly reformulated the question to strip out the SG's contested `"—which authorize the Horseracing Integrity and Safety Authority, a private entity, to assist the Federal Trade Commission in enforcing the statute—"` parenthetical (adopting the neutral phrasing proposed in the National Horsemen BIO and accepted in the SG's cert reply). Its conditional merits prediction remains unresolved at the cert stage and neither lifts nor lowers the grade.

Because the forecast's central substantive and procedural commitments (plenary grant, consolidation with No. 26-199, two-distribution single-relist path, no CVSG, and single facial private-nondelegation issue) were specific and borne out, with misses confined to calendar month and the neutral wording trim on the granted question, it earns `0.86`.

## Leakage

`mode: "forward"`, `retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`. The prediction ran on August 20, 2026 (`result_capture_coverage: 1.0`), nearly four months before the December 11, 2026 disposition, and accessed only provisioned arrival inputs, the committed statpack, five unrelated OT2025 corpus priors, and two empty CourtListener docket searches.
