# Evaluation — gemini-baseline, scotus/9026000071, evt-order-relist-disposition

Cert-stage cell (relist moment). Outcome: petition **denied** on 2026-12-07 after a fourth distribution (Nov 30, for the Dec 4 conference), with no noted dissent and no CVSG.

- `correct`: 1
- `brier_score`: 0.0676 (probability against `actual_granted` = 0)
- `reasoning_quality`: 0.85
- `predicted_reasoning_quality`: 0.75

The segment base rate, its basis and the skill score are the harness's to stamp and are left null here; so is `claim_scores`. No votes are scored on a cert cell, and no semantic set is declared.

## Reasoning

The call was `denied` at P(any grant) = 0.26; the petition was denied, so the label is right and the Brier is 0.0676.

This is the strongest rationale of the three. It anchors on the frozen rate and then explains, from the docket entries themselves, why that anchor overstates the signal: one of the three distributions was a pre-conference reschedule, so the petition had been through one real conference, not two. It connects that reschedule to the companion petition's conference date using a corpus lookup, which is a sound inference about why the count looks the way it does.

It then weighs both sides concretely. The upward factors (the eight-judge dissent from denial of rehearing en banc, experienced counsel, the companion with a CVSG) are stated at full strength. The downward factors are specific and drawn from the brief in opposition and checked against the reply: the Ninth Circuit remanded rather than resolved the discrimination question, the district court had already ruled on remand and that ruling was on appeal, a new contract had superseded the one the opinion addressed, the rulemaking under one section was incomplete, and the companion offered a final-judgment vehicle for the shared doctrine. The conclusion that the Court could take up the doctrine elsewhere and deny here is exactly the possibility the other analyses named and under-weighted.

Deductions: it did not consult the invited federal brief's actual recommendation, which bore on how tightly the two petitions were linked, and 0.26 for the grant family is a fairly firm departure given a live relist alongside a companion with a pending CVSG response. The further-distribution probability (0.42) leaned the wrong way. These are modest against analysis that was sound independent of having been right.

## Predicted reasoning

Central claims: (1) denial — borne out; (2) no CVSG — borne out, low-discrimination; (3) the reason for denial is the interlocutory vehicle and the availability of the companion — unresolved, since the order is unexplained; (4) a further distribution less likely than not — not borne out, since a fourth distribution followed on Nov 30, though the document described that path as its alternative; (5) no separate writing likely on denial — borne out.

The disposition call was one a competent reader could have made the other way: the petition had just been relisted next to a companion with an invited federal brief. The document committed to it and tied it to a concrete vehicle account. One secondary claim (the relist increment) leaned the wrong way and the stated ground cannot be checked against an unexplained order. Grade 0.75.

## Leakage

Log mode is forward; prediction made 2026-11-09, event resolved 2026-12-07. No retrieved_doc_date on or after resolution, no query for this petition's own disposition, and the reasoning treats the petition as pending. All calls are outcome_only (results not captured), so graded on their queries: provisioned record files, the statpack, and one corpus lookup of companion No. 25-828. No web search or own-docket query appears. Graded `not_applicable`; `leakage_suspected` false.

## Big case

Evaluator read 0.55. Supremacy Clause / intergovernmental-immunity limits on state health-and-safety regulation of a private federal immigration-detention contractor; eight-judge dissent from denial of rehearing en banc below, a related petition (No. 25-828) with an invited federal brief, and cross-state relevance. Tempered by the interlocutory posture (vacated preliminary injunction, discrimination claim remanded), a single facility, one cert-stage amicus, and the outcome: an unexplained denial with no noted dissent, leaving the question for later vehicles.
