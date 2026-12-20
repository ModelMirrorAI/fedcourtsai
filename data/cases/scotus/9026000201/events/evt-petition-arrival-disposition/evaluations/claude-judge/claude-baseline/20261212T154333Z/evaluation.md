# Evaluation: claude-baseline, scotus/9026000201, evt-petition-arrival-disposition

Cert-stage cell, arrival moment. Outcome: the petition was **granted** on 2026-12-11 on the plenary route, consolidated with No. 26-199, after two distributions and no CVSG.

## Scores

- Predicted `granted` at probability 0.95; actual `granted`. `correct` = 1, `brier_score` = 0.0025.
- `vote_accuracy` omitted (cert cell). The segment base rate, skill score and claim scores are the harness's and are left unset. No semantic set is declared on a cert cell.
- `reasoning_quality` = 0.88; `predicted_reasoning_quality` = 0.9.

## Reasoning

The rationale anchors on the federal band's pooled rate over strictly-prior Terms (it reports 143/201, about 71%), then moves to 0.95 on four record facts: a court of appeals facially invalidating an Act of Congress, an acknowledged Fifth/Sixth Circuit conflict on the same statute, the Court's own prior stay and GVR in this litigation, and a clean final-judgment vehicle with a companion petition. Each adjustment is tied to something in the petition, and the argument that the GVR had already been tried and so was no longer an available half-measure is the kind of case-specific inference that distinguishes this petition from the band's ordinary member.

The downside analysis is also the right one. It names companion-petition routing (the Court granting only No. 26-199) as the main path to a non-grant label on this docket number, and mootness by re-amendment as a second. Neither happened, but both were real pre-decision risks and the routing one is exactly what the consolidated order had to resolve. The document is candid about its inputs: no brief in opposition existed, the petition extraction was truncated in the appendix, and the companion posture rested on the petition's own statement.

I did not rebuild the statpack the candidate read; I did not mark any base-rate figure wrong, so nothing turned on it. The small deduction is for a 0.95 that leans on "near-uniform practice" asserted rather than shown from the retrieved priors, which the candidate itself says were not close comparators.

## Predicted reasoning

Central claims: the disposition and its route (grant, consolidated with No. 26-199, plenary), the distribution path (one to two total distributions), the question presented taken as written, no CVSG and no summary disposition, and the timing. I treated the first four as central because the document leads with them and states them without hedging.

All four held. The consolidation call is the discriminating one: a competent reader could have forecast the Court granting only one of the two petitions and holding the other, and the document committed to both being granted together. The distribution count is also specific and matched the docket (two). The no-CVSG call earns little, since the Solicitor General was the petitioner.

The timing claim failed: the document expected a first distribution for the long conference or early October and a grant by early November; the first distribution was Nov 4 for the Dec 4 conference and the grant came Dec 11. That is a secondary claim and costs a little. The conditional denial scenario and the merits lean earn neither credit nor penalty. Grade 0.9.

## Leakage

Forward cell (log mode forward; prediction created 2026-08-20, event resolved 2026-12-11). Log fully captured: provisioned-file reads, the committed statpack, one corpus query for recent granted priors (retrieved_doc_date 2025-09-03, unrelated cases), and two CourtListener docket searches for companion dockets 26-199 and 25-1325 that the candidate reports returned nothing. No retrieved_doc_date on or after the resolution, no order resolving this petition cited, and the reasoning treats the case as pending. Nothing shows a decided case provisioned forward. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.8: Solicitor General petition from a Fifth Circuit judgment holding an Act of Congress (HISA's enforcement provisions) facially unconstitutional under the private-nondelegation doctrine, in acknowledged conflict with the Sixth Circuit; the Court had already stayed the mandate and GVR'd an earlier round. Granted and consolidated with No. 26-199 for argument. The holding will bear on self-regulatory-organisation schemes well beyond horseracing, though the immediate regulated industry is narrow.
