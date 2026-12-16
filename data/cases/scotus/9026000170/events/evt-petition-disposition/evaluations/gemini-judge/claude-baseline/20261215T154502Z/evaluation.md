# Evaluation of `claude-baseline` (`scotus/9026000170`, `evt-petition-disposition`)

## Outcome and Quantitative Summary

- **Stage:** `cert` (`moment: distribution`, `mode: forward`)
- **Predicted / Actual Disposition:** `denied` / `denied` (`correct = 1`)
- **Predicted Grant Probability:** `0.08` against `actual_granted = 0` (`brier_score = 0.0064`, evaluated for skill against the stamped segment base rate)
- **Reasoning Quality:** `0.91`
- **Predicted Reasoning Quality:** `0.90`

## Assessment of `reasoning.md`

`claude-baseline` delivered an exemplary cert-stage legal and quantitative analysis that anticipated every decisive feature of how No. 26-170 played out:

1. **Base-rate methodology (checked against reconstructed statpack build `1c4f550b7b75`):** Because the committed statpack refreshed after `claude-baseline` ran on October 6, 2026, `claude-baseline`'s base-rate citations were verified against reconstructed build `1c4f550b7b75` (`sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`). Against that build, `claude-baseline` properly respected its frozen `sal-v4` `baseline` band, pooled the risk-set (`reached`) column across strictly prior Terms (OT2017–OT2025), and refused to double-count or substitute terminal relist-count cuts. (The cell's own skill score is anchored by the harness on the stamped segment base rate.)
2. **Doctrinal and vehicle synthesis:** `claude-baseline` gave appropriate upward weight to the August 28 Call for Response (CFR) following dual waivers and the clean optics of the USPTO's § 312(a)(2) concession below, while explaining persuasively why those factors were outweighed by: (a) the absence of any circuit split; (b) the Supreme Court's recent June 22, 2026 denial in *Dolby Laboratories Licensing Corp. v. Unified Patents, LLC* (No. 25-1011) and 2020 denial in *ESIP Series 2* on closely aligned § 312(a)(2)/§ 314(d) questions; (c) the USPTO's late-2025 de-designation of *SharkNinja*, which eliminated recurring prospective harm; (d) the strong expectation that the Solicitor General would oppose certiorari rather than confess error on § 314(d); and (e) narrow remand relief alongside unappealed companion Federal Circuit judgments (`2024-1235` and `2024-1237`).
3. **Secondary claims and minor factual blemish:** The auxiliary probabilities (`relist-increment: 0.96`, `cvsg-increment: 0.01`, `summary-disposition-route: 0.30`, `dissent-from-denial: 0.12`) were each grounded in sound procedural logic—particularly recognizing that post-CFR briefing past the initial September 28 conference virtually guaranteed at least one new distribution entry while making a CVSG to a party respondent practically impossible. The one minor factual slip in `reasoning.md` was treating VLSI Technology LLC as an amicus "already on file" as an upward factor, whereas the September 29, 2026 docket entry present on the October 6 snapshot recorded that VLSI's amicus brief was *not accepted for filing*. Aside from that small oversight, the legal reasoning was thorough, transparent about CourtListener HTTP 429 limits, and exceptionally well calibrated (`0.91`).

## Predicted reasoning

`claude-baseline`'s forecast document (`predicted_reasoning.md`) receives `0.90`. Rather than offering generic boilerplate around a denial call, `claude-baseline` committed before October 28 to five specific, falsifiable propositions that the staged record bore out across the board:

- **Disposition (`borne-out`):** Unambiguously predicted that the petition would be denied (`Petition DENIED` on December 14, 2026).
- **Redistribution timing and conference window (`borne-out`):** Specifically forecast that after the October 28 federal BIO and petitioner's reply landed, the petition would be redistributed in mid-to-late November for a conference in the first half of December 2026 and resolved either at that conference or after at most one further relist/redistribution. In reality, FedEx replied November 12, the petition was distributed November 17 for the December 4 conference, rescheduled December 3, redistributed December 7 for the December 11 conference (`distribution_count: 3`), and denied December 14.
- **No CVSG (`borne-out`):** Correctly explained that no CVSG would occur because the PTO Director was already a party respondent scheduled to file a BIO (`cvsg_date: null`).
- **Solicitor General's BIO posture and three core arguments (`borne-out`):** Before the government's brief existed, `claude-baseline` accurately forecast both that the SG would oppose certiorari (putting a confession-of-error vacatur route below 10%) and the exact three-pillar structure of the staged October 28 federal BIO (`brief-in-opposition.txt`, pp. 9–14): (i) *Cuozzo* and *Thryv* bar § 312(a)(2) challenges tied to institution, (ii) de-designation of *SharkNinja* makes the dispute non-recurring, and (iii) FedEx's challenge seeks only to unwind institution.
- **No separate writing on denial (`borne-out`):** Forecast no separate writing upon denial (~88%), while identifying Justice Gorsuch (author of the *Thryv* dissent) as the main tail possibility; the December 14 denial carried no noted dissent or statement (`noted_dissent_from_denial: false`).

The remaining paragraphs addressing which question would be taken, plenary vs. summary route, and merits reasoning were explicitly conditional on a grant that did not occur, so they neither add credit nor incur penalty. The slight hedge between immediate December conference resolution and one further relist keeps the document just shy of `1.0`, earning `0.90`.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`):** Forward prediction (`2026-10-06T14:45:32Z`) made over two months prior to the December 14, 2026 disposition, with 100% captured tool results in `retrieval_log.json`. Web searches and fetches targeted only the already-decided June 2026 *Dolby* docket (`25-1011`), and `data/qp-topics/` was never read.
- **Big-case read (`0.24`):** Independent case-level stakes assessment reflecting a clean doctrinal question on the outer boundary of 35 U.S.C. § 314(d) tempered by the USPTO's prior rescission of *SharkNinja*, zero accepted cert-stage amicus briefs, lack of time-bar or estoppel stakes below, and an unremarked denial.
