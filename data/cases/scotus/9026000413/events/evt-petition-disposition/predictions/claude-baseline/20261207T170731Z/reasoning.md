# Reasoning

**Number: P(any grant, GVR included) = 0.13; label `denied`.**

## What I read
- Snapshot `2026-12-07.json`: paid petition from an unpublished Fifth Circuit decision (No. 25-30044, Apr. 22, 2026); respondent's waiver; distributed Nov. 10 for the Dec. 4 conference; **response requested Nov. 12, due Dec. 14, 2026**. No BIO is on the record yet, so I have only the petitioners' side.
- `questions-presented.txt`, `petition.txt`: one question — whether federal common law or state law supplies the equitable-estoppel rule for nonsignatory enforcement of a New York Convention arbitration agreement. The petition itself asks primarily to be **held** for *Indian Harbor v. Town of Vinton*, No. 25-1383, and to be granted only if *Vinton* is a poor vehicle. It claims a 4–2 split (CA1, CA2, CA4, CA9 v. CA5, CA7).
- `decision-below.txt` (matches the petition's description; panel King, Jones, Wilson, per curiam, unpublished): rejects estoppel as "bound to follow *Town of Vinton*" because La. R.S. 22:868 forecloses it; it also ruled for the insurers on a stay pending arbitration. `lower-court-docket.txt` adds nothing on rehearing.
- `same-question.json`: one match, No. 25-1427 (*Independent Specialty v. Apex Hospitality*), dismissed. I confirmed via the corpus it was dismissed on Oct. 20, 2026 after one distribution — consistent with a settlement, and a reminder that these insurance cases can leave the docket by Rule 46. The list missed *Vinton* and *Jump Trading*, which I found from the petition and retrieval.
- Forward-mode retrieval (see `retrieval.md`): the Court's docket for *Vinton* shows a response requested, BIO and reply, two cert-stage amicus briefs, distribution for the Nov. 6 conference and then **"Rescheduled" on Nov. 3**. *Jump Trading v. Kim*, No. 26-507 (filed Oct. 8), presents the same question as its QP 2; its response is also due **Dec. 14**. The live docket for this case shows nothing beyond my snapshot.

## Anchors and adjustments
- Frozen band `baseline`; `cert_anchor.rate` = 0.052 (reached rate, sal-v10, prior ten Terms). The amicus-line reference (`none` arm) is 0.027. The relist-count cut (bucket 1: granted 8.3% + gvr 5.3%, n=2,530 resolved) is the shape for a petition that draws a second distribution, which this one will.
- Up from the anchor: the Court called for a response after a waiver here and in *Vinton*; the split is acknowledged in the Seventh Circuit's opinion; *Vinton* has experienced Supreme Court counsel and amici and has been rescheduled, apparently so that the three petitions can be considered together in January. I put the chance that the Court takes the question in one of the three at roughly 0.40.
- Down: this petition's own fate, given a grant in a lead case, depends on the merits. A GVR here requires the Court to reject or vacate the Fifth Circuit's state-law rule. I think that less likely than not (about one in three): the current Court is reluctant to create federal common law, *GE Energy* spoke of "domestic" estoppel doctrines, and the state-law side has opinions by Judges Ho and Easterbrook. 0.40 × ~0.33 ≈ 0.13. A direct plenary grant of this unpublished follow-on is negligible.
- I did not shade for the settlement/dismissal risk separately; it is inside the complement.

## Other claims
- `relist-increment` 0.95: a requested response guarantees a fresh distribution unless the case is dismissed first.
- `cvsg-increment` 0.03: a CVSG, if any, would issue in a lead case.
- `summary-disposition-route` 0.90 (conditional on grant): nearly every grant path is a GVR.
- `dissent-from-denial` 0.03 and small `order-writers` figures: any writing would attach to the lead petition.

## Where to discount me
- I have not read the *Vinton* BIO or the *Jump Trading* petition in full, only docket entries and search snippets; my 0.40 for the lead question is judgement, not a committed rate.
- "Rescheduled" has several possible meanings; I read it as alignment with the companion petitions because the due dates line up, but that is inference.
- The merits split (one in three for federal common law) drives the number as much as the grant odds do, and is the softest part.
- No forecast of this case by anyone else surfaced. Nothing indicated the petition has been decided.
