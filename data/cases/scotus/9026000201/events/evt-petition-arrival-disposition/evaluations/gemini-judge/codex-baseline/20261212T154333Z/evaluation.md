# Evaluation of `codex-baseline`

## Outcome and Accuracy

On December 11, 2026, the Supreme Court granted certiorari (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`), consolidated No. 26-201 with the Authority's companion petition in No. 26-199, and allotted one hour for oral argument on the facial constitutionality of HISA's enforcement provisions under the private-nondelegation doctrine (`2026-12-12.json`). Prior to the grant, the petition was distributed twice — for the December 4, 2026 and December 11, 2026 conferences (`signals.distribution_count: 2`, `cvsg_date: null`).

`codex-baseline` predicted `granted` (`granted: 1`) at `probability: 0.9`, earning `correct = 1` and `brier_score = 0.01`, clearly outperforming the stamped segment base rate.

## Reasoning Quality (`0.90`)

`codex-baseline`'s `reasoning.md` delivers a thorough, disciplined arrival-moment analysis grounded in a complete read of `petition.txt` and `statpack.json`. Because the prediction ran under `sal-v3` while the currently committed statpack uses `sal-v10`, base-rate usage was verified against the prediction-time statpack reconstructed via `fedcourts statpack-at` (`build_sha: 02dd6a20fccc232651e3e13cdea3da3066e41c5b`, digest `sha256:5b70d73d2cadac0dff2091d5aa32536fb116a3366f76592493006ca63337d0cc`). Against that build, `codex-baseline` accurately pooled the `federal` band's risk-set (`reached`) rate across strictly-prior Terms (OT2017–OT2025), contrasted it cleanly against the whole-paid-arrival population, and respected the zero-distribution arrival design.

The upward and downward adjustments in `reasoning.md` were well-grounded in the record:
1. **Core grant drivers:** Highlighted the Solicitor General's challenge to a facial invalidation of federal statutory enforcement provisions, the acknowledged outcome-determinative conflict between the Fifth and Sixth Circuits, and the Fifth Circuit's adherence to its constitutional holding on remand after the Supreme Court's prior GVR in light of *FCC v. Consumers' Research*.
2. **Procedural and vehicle nuances:** Identified the parallel Authority petition in No. 26-199 and the docket-specific risk that the Court could grant No. 26-199 alone while denying or otherwise disposing of No. 26-201, as well as accurately pinpointing that the truncation flag on `petition.txt` affected only the appended district-court material after the full petition and Fifth Circuit opinion.
3. **Auxiliary procedural reasoning:** Properly explained why `0` distributions at arrival means `relist-increment` measures reaching at least one future conference distribution rather than a repeat conference, why a CVSG is redundant with the United States and FTC as petitioners, why plenary review dominates summary disposition after an unsuccessful GVR, and why companion-petition routing makes a noted dissent from any denial on this docket unlikely.

The minor gap keeping `reasoning_quality` at `0.90` rather than higher is that `codex-baseline` omitted the Supreme Court's prior October 2024 stay of the Fifth Circuit's mandate (No. 24A287) — a strong additional signal of Court engagement — and gave slightly too much downward weight (trimming `probability` to `0.90`) to the notion that the FTC's December 2025 enforcement rule or facial posture might make review seem "premature" despite an active circuit invalidation petitioned by the Solicitor General.

## Predicted reasoning (`0.92`)

`codex-baseline`'s `predicted_reasoning.md` was outstanding — specific, discriminating, and borne out across every cert-stage commitment the December 11, 2026 record resolved:

- **Held past first conference for relist coordination with No. 26-199 (`borne-out`):** Specifically forecast that the petition was "unlikely to be disposed of at its first conference; expect one or two further distributions while the Court coordinates this petition with the Authority's related petition in No. 26-199." That matched the docket trajectory almost verbatim: No. 26-201 was distributed for the December 4, 2026 conference, held over and distributed once more on December 7 for the December 11, 2026 conference (`signals.distribution_count: 2`, i.e., one further distribution after initial distribution), and disposed of together with No. 26-199 without committing to an overly early calendar date.
- **No CVSG (`borne-out`):** Correctly called no CVSG because the Solicitor General and FTC are already petitioners.
- **Joint plenary grant with No. 26-199 over summary disposition (`borne-out`):** Forecast that the Court would grant certiorari in both No. 26-201 and No. 26-199 together for plenary briefing and argument rather than issuing another GVR or summary disposition — matching the December 11, 2026 consolidated plenary grant order (`disposition_route: "plenary"`, one hour of oral argument allotted).
- **Question presented substantially as written with minor reformulation allowance (`borne-out`):** Forecast that the Court would take the single question "substantially as written: whether HISA's enforcement provisions facially violate the private nondelegation doctrine," leaving open minor reformulation. Indeed, the December 11, 2026 order granted review on a reformulated single question that matches `codex-baseline`'s phrasing almost word for word (`"Whether the enforcement provisions of the Horseracing Integrity and Safety Act are facially unconstitutional under the private-nondelegation doctrine"`), though the reformulation simply trimmed the SG's `"to assist"` clause rather than enumerating specific enforcement powers.
- **Conditional merits ground (`unresolved`):** The closing paragraph conditionally forecast reversal on the merits based on FTC oversight and de novo review; because this event resolved at the cert grant stage with no merits decision yet, that conditional claim is unresolved and neither lifts nor penalizes the grade.

With every resolved cert-stage commitment specific and borne out — including the discriminating call of a post-first-conference relist to coordinate consolidation with No. 26-199 — tempered only slightly by modest hedging ("most likely", "if any") and the minor divergence on what the QP reformulation clarified, the forecast document earns `0.92`.

## Leakage

`mode: "forward"`, `retrieved_outcome_material: false`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`. The prediction ran on August 20, 2026 (`result_capture_coverage: 1.0`), nearly four months before the December 11, 2026 grant order, reading only provisioned arrival files and `metrics/statpack.json` with zero external lookups.
