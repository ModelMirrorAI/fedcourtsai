# Evaluation — gemini-baseline

**Cell:** scotus/73272488, `evt-order-call-for-response-disposition` (stage `cert`, moment `response-requested`). Outcome: **granted**, plenary route, 2026-12-04, after three distributions and no CVSG.

## Scores

- Predicted `denied` at P(grant) = 0.25 → `correct` = 0, `brier_score` = (0.25 − 1)² = **0.5625**.
- `vote_accuracy` omitted (cert cell). Segment base rate, basis and skill are the harness's to stamp; left null.
- No `semantic_grades` (cert cell; none declared).

## Reasoning (`reasoning_quality` 0.35)

What worked: the base-rate anchor is built the way the contract asks (baseline band, sal-v4, strictly-prior Terms, pooled reached rate ≈5.2%), and the candidate moved a long way up from it on the right features — a square, published Third Circuit holding that expressly declines to follow sister circuits, a single clean legal question, experienced counsel, and the response request following a waiver. Those are the features that carried the petition. I did not rebuild the statpack the candidate read, so I take the pooled arithmetic as stated rather than as verified.

What did not:

- **Record misreads.** The rationale says the petition was distributed May 27 for the June 11 conference, that the waiver was filed May 19, and that there are "no cert-stage amicus briefs ... (`0` amicus entries on the snapshot)". The docket as stored shows a waiver on May 21, two amicus briefs filed June 1 (NACDL; Former Judges), and a distribution on June 2 for the June 18 conference — all dated before the candidate's 2026-06-10 cutoff. I am not shown the candidate's own snapshot, so I cannot say what it carried, but entries of those dates fall inside its stated information set. The missed amici are material: the candidate went on to quote the zero-amicus bucket as a cross-check, when the petition sat in a much stronger one.
- **Overstated vehicle discount.** The rationale reads the Third Circuit's opinion as showing the sufficiency challenges "fail under de novo review just as surely as under plain-error review" and calls this a "major vehicle obstacle". That is a firmer reading than the opinion's plain-error framing supports, and the Court granted notwithstanding. The discount was only −6 points in the candidate's own accounting, so the miss is more in the framing than in the number.
- **Tovar.** Using the May 18 denial of No. 25-6344 as a cautionary signal was reasonable, and the candidate noted the vehicle distinction; but a response request in this case three weeks *after* that denial cuts the other way, and that inference was not drawn.

The result was a 25% call on a petition that was granted — well above the anchor and directionally sensible, but on the wrong side, with factual slips in the record reading.

## Predicted reasoning (`predicted_reasoning_quality` 0.2)

Central claims as the document weights them: (1) denial, without separate writing; (2) one further distribution and zero or one relist; (3) no CVSG; (4) if granted, QP as written and plenary review; (5) a conditional merits holding for the petitioner.

The lead call — denial — failed, and that is the forecast's direction. The procedural path held: redistribution after the response, exactly one further conference distribution after that, no CVSG; the last two were close to entailed by the posture and earn little. The conditional grant path (single QP as written, plenary rather than summary) was specific and borne out, since the condition occurred. The merits forecast is unresolved — no judgment yet. The separate-writing-on-denial content was conditional on a denial that did not happen and earns neither credit nor penalty. A failed central call with correct but largely low-discrimination secondary content sits just under the 0.25 anchor.

## Leakage

Forward cell, predicted 2026-10-29, resolved 2026-12-04. The log shows local reads and corpus queries only; nothing dated at or after the resolution, and nothing surfacing this petition's disposition. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read 0.35: a recurring, nationally significant rule of federal criminal procedure with an acknowledged split and amicus support, now set for plenary review, but technical and of low public salience.
