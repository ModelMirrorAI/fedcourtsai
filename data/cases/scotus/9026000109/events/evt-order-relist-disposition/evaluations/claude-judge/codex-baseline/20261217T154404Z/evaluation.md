# Evaluation — codex-baseline — scotus/9026000109 / evt-order-relist-disposition

**Outcome.** Cert-stage cell (moment: relist). On December 16, 2026 the Court granted the petition, granted the companion petition in No. 26-96, and consolidated the two with one hour for argument (`actual_disposition: granted`, route `plenary`, no CVSG, two distributions in all).

**Scores.** Predicted `granted` at P = 0.67 → `correct` = 1, `brier_score` = 0.1089. The segment base rate, skill score and claim scores are the harness's and are left unset; no votes are scored on a cert cell and no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.72)

The call (granted, P=0.67) was right. The reasoning is compact and legally careful: it correctly makes the agency's own petition from the same judgment the main reason to leave the band and amicus anchors behind, treats those anchors as overlapping comparisons rather than stacking them, and gives the most even-handed read of the merits of the cert case of the three — it concedes that the Tribes have a persuasive answer to the asserted D.C. Circuit conflict while explaining why the acreage affected still gives the Court a reason to intervene, and it engages the § 1292(b) / unresolved-remedy objection and Simplot's reply to it. It also found the SG's suggestion of a short deferral pending the NDAA rider. Where it went wrong is in how much weight that suggestion got: it drove a 59% further-distribution estimate and a 31% summary-route estimate, neither of which the outcome supports, and the reasoning gives little account of how 67% was assembled from its parts or how the grant-26-96-only risk was sized. Sound but under-quantified, and over-weighted on the hold scenario: 0.72.

## Predicted reasoning (`predicted_reasoning_quality` = 0.6)

Central claims: grant and joint hearing with 26-96, one more distribution likely in January, no CVSG, and plenary review on a Fort Hall-framed question. The disposition and its route held: the Court granted both petitions and consolidated them for argument, and no CVSG issued. But the document's one affirmative timing commitment — "I expect one more distribution, likely in January" — failed: the Court granted on December 16 with no further distribution. That is a secondary claim, though a stated one, and the rest of the document is brief and commits to little beyond the outcome and the obvious absence of a CVSG. The denial-branch and mootness content is conditional and earns nothing either way. Central call right, one stated secondary call wrong, otherwise fairly generic: 0.60.

## Leakage

Forward cell, predicted on 2026-12-07, nine days before the event resolved. Forward cell: prediction created 2026-12-07, event resolved 2026-12-16. Log (78 calls, 28% captured; legible doc dates 2020-04 and 2026-07-21, all before resolution) shows corpus queries on 26-96 and the Prometheus pair, fetches of the government's petition and reply in 26-96 from supremecourt.gov, and congressional bill-status/text pages for the NDAA rider - pre-resolution forward signal, disclosed in retrieval.md. No sign of this petition's disposition surfacing as already decided; the reasoning treats the outcome as open. Graded `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.55: a statutory public-lands and Indian-law question with reach across other cession statutes and real stakes for the Tribes, the agency and a domestic phosphate producer, backed by an SG petition and state and industry amici, but statute-specific rather than a nationwide constitutional question.
