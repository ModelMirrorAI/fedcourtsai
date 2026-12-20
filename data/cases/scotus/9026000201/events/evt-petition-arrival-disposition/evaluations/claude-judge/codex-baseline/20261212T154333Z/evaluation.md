# Evaluation: codex-baseline, scotus/9026000201, evt-petition-arrival-disposition

Cert-stage cell, arrival moment. Outcome: the petition was **granted** on 2026-12-11 on the plenary route, consolidated with No. 26-199, after two distributions and no CVSG.

## Scores

- Predicted `granted` at probability 0.9; actual `granted`. `correct` = 1, `brier_score` = 0.01.
- `vote_accuracy` omitted (cert cell). The segment base rate, skill score and claim scores are the harness's and are left unset. No semantic set is declared on a cert cell.
- `reasoning_quality` = 0.85; `predicted_reasoning_quality` = 0.95.

## Reasoning

The rationale anchors on the federal band pooled over Terms 2017-2025 (it reports 143 of 201, 71.1%) and sets that beside the whole paid population's rate to show why the band is the relevant anchor. It then adjusts on the facts visible at docketing: the Solicitor General seeking review of a facial invalidation of a federal statute, an acknowledged outcome-determinative Fifth/Sixth Circuit conflict, the parallel Authority petition, and the earlier GVR after which the Fifth Circuit reinstated its holding. That is the correct set of signals, each tied to the petition.

The downward considerations are procedural and well chosen: the Authority's petition becoming the sole vehicle, and a prematurity argument from the FTC's December 2025 enforcement rule or the facial posture. The second is a point the other analyses on a record like this could easily miss and shows the petition was read closely. The document states its input limits (truncated extraction, no brief in opposition).

The 0.90 is a shade more cautious than the signals warranted given how the document itself weighs them, and it does not mention the Court's earlier stay of the mandate. I did not rebuild the statpack the candidate read; I marked no base-rate figure wrong, so nothing turned on it.

## Predicted reasoning

Central claims: the grant in both petitions together on plenary review, the distribution path (not disposed of at the first conference, one or two further distributions), the question presented taken substantially as written, and no CVSG or summary disposition.

All four held, and the first two are discriminating. The document committed to the petition surviving its first conference and tied that to coordination with No. 26-199; the docket shows distributions for Dec 4 and Dec 11, with both petitions granted and consolidated on the second. A reader could plausibly have called a first-conference grant or a grant of only one petition. The question-presented call matched the order's wording. The no-CVSG call earns little on its own.

"Most likely" on the joint grant is a mild hedge, and the document gives no timing. The reformulation remark, the denial scenario and the merits ground are conditional and unscored. Grade 0.95.

## Leakage

Forward cell (log mode forward; prediction created 2026-08-20, event resolved 2026-12-11). Log fully captured: prompt and schema reads, provisioned record files, and jq reads of the committed statpack. No corpus query results, CourtListener or web search calls; the candidate's retrieval.md says the same. No retrieved_doc_date at all, nothing dated on or after the resolution, and the reasoning treats the case as pending. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.8: Solicitor General petition from a Fifth Circuit judgment holding an Act of Congress (HISA's enforcement provisions) facially unconstitutional under the private-nondelegation doctrine, in acknowledged conflict with the Sixth Circuit; the Court had already stayed the mandate and GVR'd an earlier round. Granted and consolidated with No. 26-199 for argument. The holding will bear on self-regulatory-organisation schemes well beyond horseracing, though the immediate regulated industry is narrow.
