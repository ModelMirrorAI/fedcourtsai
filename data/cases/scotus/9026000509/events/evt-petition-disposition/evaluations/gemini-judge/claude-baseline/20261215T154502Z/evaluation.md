# Evaluation: `claude-baseline` (`scotus/9026000509`, `evt-petition-disposition`)

## Outcome & Quantitative Summary

On December 14, 2026, the Supreme Court denied certiorari (`actual_disposition = "denied"`, `actual_granted = 0`) on the first conference distribution (`distribution_count = 1`, `cvsg_date = null`, `noted_dissent_from_denial = false`).

`claude-baseline` predicted `denied` (`granted = 0`) with grant probability `0.004`, earning `correct = 1` and `brier_score = 0.000016`, substantially outperforming the stamped segment base rate.

## Reasoning Quality (`0.76`)

`claude-baseline`'s `reasoning.md` is concise, well-calibrated, and transparent about both its anchors and what it chose not to read, though its decision to skip the petition body and district court orders left the only plausible legal hook unverified:

- **Base-rate discipline:** Checked against the prediction-time statpack build (`a0d62ae61654`, digest `sha256:43224abac2bb0f0345ecf1f208a4c5c1229f4514030d2604ba6ab51a139bed19`), `claude-baseline` properly started from the frozen `cert_anchor` and zero-amicus reference line (`cert_amicus_line`), noted the `sal-v8` versus `sal-v9` rendered-heading mismatch without improvising a manual re-pool, and accurately quoted the Fifth Circuit originating-court GVR-versus-plenary-grant split (`2.3%` vs. `1.6%` across `5,394` resolved rows in build `a0d62ae61654`).
- **Structural cert-stage signals:** The rationale cleanly identified the decisive structural downward adjustments: petitioner's self-represented posture on a paid docket, pure error-correction framing across all four questions presented with no alleged circuit conflict, a summary Fifth Circuit disposition without an en banc poll, Local 745's waiver and TForce Freight's silence, zero amicus briefs, and distribution without a call for a response.
- **Record gap on the limitations issue:** Because `claude-baseline` read only `questions-presented.txt` and the opening header pages of `appendix.txt`, it treated Question Presented 4 (two-year versus four-year limitations under 42 U.S.C. § 1981 and 28 U.S.C. § 1658) as an unexamined residual error-correction risk (`"I did not read the district court's limitations analysis, so I cannot rule that out; this is the main place to discount me"`). Reading Appendix D and Appendix I would have shown that even though the district court cited pre-*Jones v. R.R. Donnelley* Fifth Circuit authority for a two-year period, the August 15, 2022 complaint was filed nearly five years after petitioner's 2017 discharge (untimely even under four years), involved a sex/physical-limitation grievance outside § 1981's race-only scope, and was superseded by a Title VII-only Second Amended Complaint. Candidly flagging the omission prevents overstatement, so the deduction is moderate rather than severe.

## Predicted reasoning

`predicted_reasoning.md` (`0.78`) commits unconditionally and specifically to every procedural fact the December 14, 2026 denial resolved: denial at the December 11, 2026 conference on the order list immediately following it without calling for a response from TForce Freight (`borne-out`), zero further distributions (`borne-out`), no CVSG (`borne-out`), and no separate writing on the denial (`borne-out`). Its discussion of Question Presented 4 and a summary-disposition route was explicitly framed conditionally (`"if there were a grant"`) and is therefore `unresolved`, earning neither credit nor penalty. Because every testable procedural commitment was clear, unhedged, and borne out—while the underlying first-distribution denial of an unopposed *pro se* petition offered limited room to call against a plausible rival reading of the pre-decision record—the document sits solidly above the generic midpoint at `0.78`.

## Leakage Check

Forward-mode prediction (`run_id = 20261125T011516Z`, snapshot `2026-11-25.json`) placed nineteen days before the December 14, 2026 denial. All 8 tool calls in `retrieval_log.json` were captured (`result_capture_coverage = 1.0`) and touched only provisioned pre-decision case files, the statpack, and five unrelated corpus rows; no outcome material existed or was retrieved (`leakage_suspected = false`).
