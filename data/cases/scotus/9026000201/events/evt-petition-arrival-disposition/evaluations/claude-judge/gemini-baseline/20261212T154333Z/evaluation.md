# Evaluation: gemini-baseline, scotus/9026000201, evt-petition-arrival-disposition

Cert-stage cell, arrival moment. Outcome: the petition was **granted** on 2026-12-11 on the plenary route, consolidated with No. 26-199, after two distributions and no CVSG.

## Scores

- Predicted `granted` at probability 0.95; actual `granted`. `correct` = 1, `brier_score` = 0.0025.
- `vote_accuracy` omitted (cert cell). The segment base rate, skill score and claim scores are the harness's and are left unset. No semantic set is declared on a cert cell.
- `reasoning_quality` = 0.5; `predicted_reasoning_quality` = 0.55.

## Reasoning

The rationale reaches the right number for the right core reason: a Solicitor General petition from a decision holding a federal statute's enforcement provisions facially unconstitutional, in conflict with the Sixth Circuit. That is sound and it is what drove the grant.

The rest is thin. The base-rate anchor is a single Term's federal-band figure (52.4% for 2025) offered as an example and described as "very high", with no pooling over prior Terms and no statement of how far the adjustment moves from it. The document says there is "almost no uncertainty" and identifies no path to a non-grant: it does not mention the companion petition in No. 26-199 at all, though the petition itself raised it and it was the one live routing risk on this docket number. It also does not mention the Court's earlier stay and GVR in the same litigation, which were strong and available signals. The assertion that the Court "rarely needs to relist" a petition like this is stated without support and runs against the Court's ordinary practice before a grant. No limits on the inputs (no brief in opposition, truncated petition extraction) are acknowledged.

Right outcome, correct leading reason, little analysis beyond it: 0.5.

## Predicted reasoning

Central claims: a grant on plenary review, a grant at the first conference with no relist, the question presented taken as written, and no CVSG. The document is short and commits to each plainly.

The disposition and route held, and so did the question presented. The one specific procedural call the document made failed: it expected a grant at the first conference, and the docket shows the petition distributed for Dec 4 and again for Dec 11 before the grant. The no-CVSG call held but was close to entailed by the Solicitor General being the petitioner. The document says nothing about the companion petition or consolidation, which is what the order actually did.

So the forecast is right in direction, commits to little beyond the outcome, and its one discriminating procedural claim missed. The denial scenario is conditional and unscored. Grade 0.55.

## Leakage

Forward cell (log mode forward; prediction created 2026-08-20, event resolved 2026-12-11). result_capture_coverage is 0.0: every call is unobserved, so the calls are graded on their queries. One CourtListener search for "National Horsemen"; the candidate's retrieval.md says it sought Fifth Circuit opinions after June 1 2026 to confirm the decision below. On a genuinely open case that is ordinary forward retrieval, and the disposing order did not exist until December. The reasoning treats the petition as pending and cites nothing post-resolution. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.8: Solicitor General petition from a Fifth Circuit judgment holding an Act of Congress (HISA's enforcement provisions) facially unconstitutional under the private-nondelegation doctrine, in acknowledged conflict with the Sixth Circuit; the Court had already stayed the mandate and GVR'd an earlier round. Granted and consolidated with No. 26-199 for argument. The holding will bear on self-regulatory-organisation schemes well beyond horseracing, though the immediate regulated industry is narrow.
