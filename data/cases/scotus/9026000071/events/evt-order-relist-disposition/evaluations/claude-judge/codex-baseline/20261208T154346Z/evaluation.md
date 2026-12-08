# Evaluation — codex-baseline, scotus/9026000071, evt-order-relist-disposition

Cert-stage cell (relist moment). Outcome: petition **denied** on 2026-12-07 after a fourth distribution (Nov 30, for the Dec 4 conference), with no noted dissent and no CVSG.

- `correct`: 0
- `brier_score`: 0.3844 (probability against `actual_granted` = 0)
- `reasoning_quality`: 0.5
- `predicted_reasoning_quality`: 0.2

The segment base rate, its basis and the skill score are the harness's to stamp and are left null here; so is `claim_scores`. No votes are scored on a cert cell, and no semantic set is declared.

## Reasoning

The call was `gvr` at P(any grant) = 0.62; the petition was denied, so the label is wrong and the Brier is 0.3844.

The rationale is careful work. It starts from the frozen anchor, correctly decomposes the three distributions into one pre-conference reschedule and one genuine relist, declines to multiply overlapping statpack cuts, and gives the brief in opposition's vehicle objections (interlocutory remand, pending second appeal, contract compliance clause, disputed split) a fair hearing. It went and read the invited federal brief in the companion case rather than relying on the reply's description of it, and it states honestly that its GVR forecast depended on a future companion ruling rather than any existing one.

The weakness is in the weighing. Having listed the reasons the Court might take the companion and still deny this petition — the two cases raise different controversies, and this one is interlocutory with the discrimination question remanded — it nonetheless put 0.40 on a GVR alone and nearly doubled the anchor. A hold-then-GVR requires a chain (companion granted, petitioner wins, holding reaches this health-and-safety dispute, Court vacates despite the remand already under way) that the rationale's own caveats undercut. The analysis identified the right considerations and then leaned the wrong way on them, with a confident number. That is why the score is 0.5 rather than higher.

## Predicted reasoning

Central claims, in the order the document weights them: (1) hold behind the companion, then GVR — the lead claim, and it failed: the petition was denied outright four weeks later; (2) at least one further distribution — borne out by the Nov 30 distribution; (3) no CVSG here — borne out, though low-discrimination; (4) if denied, unexplained and without writing — borne out; (5) the conditional plenary-grant focus — untested.

The document was specific about its lead claim, and that claim is what the Court's order contradicts. The secondary procedural calls held, and the document did sketch the denial alternative accurately, which keeps it off the floor. Grade 0.2: a specific central call that failed, with the rest correct but secondary.

## Leakage

Log mode is forward; prediction made 2026-11-09, event resolved 2026-12-07. No retrieved_doc_date on or after resolution, no query for this petition's own disposition, and the reasoning treats the petition as pending. Web calls (result unobserved) targeted the companion docket No. 25-828 and its invited federal brief, both predating resolution: legitimate forward signal. The candidate discloses that one search surfaced snippets of other cases' committed prediction files, unopened and unused; that is not outcome material for this petition. Graded `not_applicable`; `leakage_suspected` false.

## Big case

Evaluator read 0.55. Supremacy Clause / intergovernmental-immunity limits on state health-and-safety regulation of a private federal immigration-detention contractor; eight-judge dissent from denial of rehearing en banc below, a related petition (No. 25-828) with an invited federal brief, and cross-state relevance. Tempered by the interlocutory posture (vacated preliminary injunction, discrimination claim remanded), a single facility, one cert-stage amicus, and the outcome: an unexplained denial with no noted dissent, leaving the question for later vehicles.
