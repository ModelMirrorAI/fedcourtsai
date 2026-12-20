# Evaluation — `gemini-baseline`

## Outcome and quantitative summary

On December 7, 2026, the Supreme Court denied certiorari in *Sprint Corporation, nka Sprint LLC, et al. v. Federal Communications Commission, et al.* (No. 25-1422) without noted dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `noted_dissent_from_denial: false`), after two relists beyond its initial distribution (`distribution_count: 3`, `cvsg_date: null`).

`gemini-baseline` predicted `"denied"` (`correct = 1`) with `P(grant) = 0.01`, producing `brier_score = 0.0001`. Candidate base-rate references were checked against prediction-time statpack build `eb6830084a18` (and checkout-slack alternative `886549a3ac32`) reconstructed via `fedcourts statpack-at` for run `20261019T142611Z`. Skill over the baseline is computed by the harness against the stamped segment base rate.

## Reasoning quality (`0.42`)

Although `gemini-baseline`'s `0.01` probability achieved a near-zero Brier score on the eventual denial, `reasoning.md` exhibits superficial record engagement and two clear factual/legal misstatements of the staged filings:

- **Valid core insight:** `gemini-baseline` rightly identified the Solicitor General's strongest point against a GVR—that the Court had already denied Verizon's rehearing and remand request advancing a parallel "misled into paying" theory in August 2026—along with the lack of a circuit split on CPNI and the impossibility of a CVSG with the federal government already opposing as respondent.
- **Fabricated quotation from the petition:** `gemini-baseline` asserts that *"the petition admits that the Second Circuit (in Verizon) 'followed suit' with the D.C. Circuit's decision below."* The quoted phrase `"followed suit"` does not appear anywhere in `petition.txt` (or in any other staged document); the capture log shows `gemini-baseline` ran only narrow `grep` slices for `"split"` and `"conflict"` on `petition.txt` and never read `cert-reply.txt` or `appendix.txt`.
- **Misstatement of *FCC v. AT&T*'s scope:** `gemini-baseline` claims that on Questions 2 and 3 (the statutory scope of CPNI under 47 U.S.C. § 222 and "continuing violations" under § 503(b)(2)(B)), *"the legal questions were effectively resolved by the Court's disposition of the parallel cases."* That is legally incorrect: *FCC v. AT&T, Inc.*, 608 U.S. 531 (2026), resolved only the Seventh Amendment and § 504(a) jury-trial framework; as `petition.txt` (p. 3 n.3), `brief-in-opposition.txt`, and `cert-reply.txt` (p. 8) make clear, neither statutory CPNI scope nor § 503(b) penalty-unit counting was presented or decided in *AT&T*.
- **Imprecise base-rate framing and omitted counterarguments:** Audited against statpack build `eb6830084a18` (and `886549a3ac32`), `gemini-baseline` conflated two distinct tables by describing its anchor as the *"salience band for a baseline, 0-relist paid petition"*—the `sal-v4` `baseline` reached-rate column does not condition on zero relists, whereas the zero-relist paid-segment cut in `eb6830084a18` is a separate terminal figure. Skipping `cert-reply.txt` and `appendix.txt` also left `gemini-baseline` unaware of petitioners' procedural distinction between post-merits rehearing in *Verizon* and an initial cert petition, the CTIA and Chamber amicus briefs, and the D.C. Circuit's actual waiver and § 503(b) holdings—leading it to treat a petition that subsequently drew two relists as an effortless one-and-done cleanup.

## Predicted reasoning (`0.52`)

In `predicted_reasoning.md`, `gemini-baseline` made four concrete commitments alongside one conditional grant-route claim:

1. **Denial (`borne-out`):** Correctly called denial of certiorari.
2. **No further relists (`not-borne-out`):** Flatly stated *"expect no further relists before a decision on the petition,"* framing the case as an immediate cleanup denial. In fact, the Court relisted the petition twice (November 9 and November 30, `distribution_count: 3`) before denying it on December 7.
3. **No CVSG (`borne-out`, low discriminating weight):** Correctly noted no CVSG would issue because the federal government is a party and the Solicitor General had already filed a Brief in Opposition.
4. **No separate writing (`borne-out`):** Correctly forecast no dissent or separate statement upon denial (`noted_dissent_from_denial: false`).
5. **Conditional GVR route (`unresolved`):** Its conditional call that any grant would take the form of a summary GVR on *AT&T* leaving Questions 2 and 3 behind was untested given the denial.

Because the document is brief and generic beyond the denial and flatly missed its specific procedural call of zero further relists, it sits just above the `0.50` midpoint anchor.

## Leakage audit

Clean forward cell (`mode: "forward"`, `influenced_prediction: "not_applicable"`, `leakage_suspected: false`). All 29 tool calls executed on October 19, 2026, nearly seven weeks before the December 7, 2026 denial. Every row carries `result_capture: "unobserved"` (`result_capture_coverage: 0.0`, an engine telemetry shape); graded by query, every call touched only prompts, `metrics/statpack.md`, or provisioned `scotus/73539054` files, with no external lookups or `data/qp-topics/` reads.
