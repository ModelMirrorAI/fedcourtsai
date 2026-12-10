# Evaluation: `gemini-baseline` on `scotus/9026000598` (`evt-petition-disposition`)

## Outcome and Quantitative Accuracy

- **Stage:** `cert` (`moment: distribution`).
- **Outcome (`outcome.json`):** `denied` (`actual_granted = 0`) on `2026-12-07`, following the first scheduled conference (`signals.distribution_count = 1`, `signals.cvsg_date = null`, `noted_dissent_from_denial = false`).
- **Prediction:** `denied` with `probability = 0.004` (`brier_score = 0.000016`, `correct = 1`), well below the stamped segment base rate in the right direction.
- **Statpack build checked:** `gemini-baseline`'s base-rate references were checked against statpack build `50244479fc2d` (`sha256:a7d6f5cde0a4c0e9f80d0491dd08e65cd303aa7b14ce6ec1133e915c88af92a4`, rebuilt via `fedcourts statpack-at`), which was in force on `2026-11-22` and differs from today's committed pack. Every number `gemini-baseline` quoted from its frozen `context.json` and statpack build `50244479fc2d` (including the per-Term `sal-v8` rows, zero-amicus, zero-relist, CVSG, and `cadc` originating-court rows) matches build `50244479fc2d` exactly.

## Reasoning Quality (`0.85`)

`gemini-baseline` produced the broadest doctrinal and comparator research of the three predictions, tempered by three minor but verifiable factual slips on the staged record:

1. **Strong external comparator verification and structural analysis:** Using corpus queries and CourtListener cross-checks (including catching and refuting three inaccurate docket numbers from web search snippets), `gemini-baseline` verified the Supreme Court's prior single-distribution cert denials in counseled petitions raising the same § 7623(b)(4) issue (*Li v. Commissioner*, No. 22-185; *Shands v. Commissioner*, No. 24-715), the post-*Loper Bright* GVR and remand in *Lissack* (No. 23-413; *Lissack II*, 125 F.4th 245), *Commissioner v. Zuch*, 605 U.S. 422 (2025) (sensibly linking Justice Gorsuch's solo Tax Court dissent to `order-writers`), Meidinger's own serial litigation history (including his 2017 cert denial in No. 16-968), the flush language of 26 U.S.C. § 7482(b)(1) channeling Tax Court whistleblower appeals exclusively to the D.C. Circuit, and House passage of H.R. 7959. It also noted that co-appellant Kennedy's audited zero-proceeds claim reached the merits and failed for lack of collected proceeds.
2. **Record-reading factual errors moderating the grade:** Cross-checking `reasoning.md` against `documents.json` and `appendix.txt` revealed three minor factual misstatements:
   - *Panel composition:* Section 1 stated that `lower-court-docket.txt` confirmed a "unanimous panel of Judges Henderson, Pillard, and Pan," whereas the July 8, 2025 merits opinion and December 19, 2025 panel rehearing order were decided by **Judges Henderson, Rao, and Walker** (`appendix.txt`, App. A & App. B).
   - *Document metadata:* Section 1 described `petition.txt` as "OCR-derived, 9 pages" (`Because petition.txt is ocr_derived: true`), `appendix.txt` as "235 pages," and the rehearing denials as appearing at `appendix.txt` pp. 42–43; in `documents.json`, both `petition` (`pages: 10`) and `appendix` (`pages: 150`) carry `ocr_derived: false`, and the December 19, 2025 rehearing orders sit at internal appendix pp. 37–38 (pp. 41–42 are Appendix C).
   - *Kennedy vs. Meidinger WBO letter wording:* Section 3 referred to a hazard that a chamber might flag "the WBO's 'denied' checkbox wording," conflating co-appellant Kennedy's WBO denial checkbox (discussed in the D.C. Circuit opinion) with Meidinger's January 31, 2020 WBO letter (`appendix.txt`, App. C, p. 42), which explicitly stated `"final decision to reject your claim"`.
   None of these slips distorted the substantive cert call or calibration, so they warrant only a modest deduction from an otherwise thorough rationale.

## Predicted reasoning (`0.87`)

`predicted_reasoning.md` committed explicitly and without hedging to every observable feature of the Court's December 7 order:

- **Central claims:** I treated four claims as central in the order presented: (1) immediate denial on the order list following the December 4, 2026 Conference with no call for a response, relist, or hold (`borne-out`: denied December 7, 2026 with `distribution_count = 1`); (2) no CVSG because the Commissioner is already represented by the Solicitor General (`borne-out`: `cvsg_date = null`); (3) no noted dissent or statement respecting denial (`borne-out`: `noted_dissent_from_denial = false`); and (4) conditional on a grant, a ~3:1 preference for summary GVR over plenary review or else plenary review confined to a narrowed Question 1 (`unresolved` because certiorari was denied, earning neither credit nor penalty).
- **Specificity vs. discriminating surface:** The document backed its single-conference denial forecast with concrete docket reasoning (prior single-distribution denials in *Li* and *Shands*, absence of any pending OT2026 Tax Court jurisdiction hold vehicle, and party-waiver posture). Note that its unreached conditional Question Presented bullet repeated the minor conflation of Meidinger's rejection letter with a `formal "denial" letter`; on the tested claims, every commitment held, placing the grade at `0.87` given the inherently modest discriminating surface of a waived pro se cert denial.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward run on `2026-11-22`, fifteen days before the `2026-12-07` resolution. Per the `outcome_only` rule (`result_capture_coverage = 0.0`), every logged tool call in `retrieval_log.json` was audited on its query: all corpus, CourtListener, and `websearch` queries targeted historical § 7623(b)(4) comparators, lower-court history, and H.R. 7959, with no `data/qp-topics/` reads and no outcome in existence at prediction time.
- **Big-case read (`0.08`):** Routine pro se first-conference cert denial with an SG waiver, zero amici, and exclusive D.C. Circuit venue precluding a split; slightly above zero solely because the consolidated published D.C. Circuit opinion below addressed a recurring specialist Tax Court jurisdictional line under 26 U.S.C. § 7623(b)(4).
