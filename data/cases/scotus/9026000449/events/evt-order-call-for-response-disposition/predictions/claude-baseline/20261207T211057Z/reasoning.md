# Reasoning — No. 26-449, JenKings v. White-Jenkins (response-requested moment)

**P(any grant) = 0.25; label `denied`.** Nearly all of the grant mass is a GVR, not plenary review.

## What I read
- Snapshot `2026-11-20.json`: paid petition, pro se petitioner, from an unelaborated per curiam affirmance of Florida's Second DCA (2D2025-2821, June 3, 2026; rehearing denied June 26). Petition filed Sep 23; petitioner's supplemental brief Nov 2; distributed Nov 17 for the Dec 4 conference; **response requested Nov 19** (due Dec 21). One distribution, no CVSG, no amici, no response on the record (I do not infer its content).
- `questions-presented.txt`, `petition.txt` (front matter, structure and split section), `supplemental-brief.txt`, `appendix.txt` (opening items). QP1: whether the USFSPA lets a State enforce, as contract, an indemnification provision replacing military-retirement value federal law excludes from division (the Howell v. Howell contract-exception question). QP2: whether 38 U.S.C. § 5301(a)(1) allows a payment order directed at the veteran personally.
- Corpus lookup of No. 25-1349, Marschner v. Marschner: the corpus row confirms what the supplemental brief asserts — certiorari **granted 2026-10-01**, from the North Dakota Supreme Court, the former spouse as petitioner. This predates my snapshot and is legitimate forward signal; it is the decisive fact in this forecast.

## Anchor and adjustment
- Band `baseline`; frozen `cert_anchor.rate` = 0.052; the amicus-line `none` arm reads 0.027. For a pro se petition from a state intermediate court's opinionless affirmance in a divorce case, I would normally sit well below both (around 1%).
- I move far above the anchor for one reason: QP1 is, on the petition's account and on the Marschner QP quoted in the supplemental brief, essentially the question the Court has already agreed to decide. The response request came two days after distribution and after the petitioner asked for a hold; the natural reading is that the Court wants the respondent's view (she waived or was silent; she did not appear in the DCA either) before holding. No committed table conditions on a called-for response, so this step is my judgement.
- Decomposition: P(petition is held for Marschner rather than denied outright) ≈ 0.8. P(Marschner comes out for the veteran, i.e., affirms North Dakota's preemption rule) ≈ 0.40 — the Court granted the former spouse's petition against a pro-veteran ruling and it reverses more often than not, and the majority of state courts permit contractual indemnification; against that, Mansell and Howell both read the statute strictly for the veteran, Howell unanimously and "regardless of form". P(GVR | held and veteran wins) ≈ 0.8, discounted for vehicle issues the response may raise (pro se filings stricken and re-filed below, an opinionless affirmance, possible state-law grounds such as the unappealed 2022 consent judgment). 0.8 × 0.40 × 0.8 ≈ 0.26, less a little for outright denial paths, plus a sliver for a GVR on a mixed Marschner ruling. Independent plenary grant: negligible.
- Label is `denied` because that remains the more likely single outcome (the veteran losing in Marschner, or the Court not holding).

## Where to discount me
- The 0.40 on Marschner's direction is the soft number; I have not read the Marschner briefs and it dominates the result.
- I read the petition's body selectively; I did not verify preservation of the federal questions beyond the petition's own table of contents and appendix index.
- The decision below gives no reasons, so whether it rests on a federal ground is unknowable from the record; the trial court's October 3, 2025 order (as quoted in the supplemental brief) did decide the contract-versus-Howell issue directly, which helps the hold case.
- The corpus `query` priors returned by a plain GVR filter were unrelated (recent criminal GVRs) and did not inform the number.
