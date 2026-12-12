# Evaluation — claude-baseline

**Cell:** scotus/9026000201, `evt-petition-disposition` (stage `cert`, moment `distribution`). **Outcome:** certiorari granted on 2026-12-11 (plenary route), after one relist, limited to a rewritten enforcement question and consolidated with No. 26-199.

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.93 − 1)² = 0.0049.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill and basis are the harness's to stamp; `claim_scores` likewise.

## Reasoning (`reasoning.md`) — 0.78

Sound and economical. It starts from the frozen federal-band anchor and names the right drivers: the SG petitioning from a judgment invalidating a federal statute, the acknowledged conflict with the Sixth Circuit, the absence of any party opposing a grant, and the four companion dockets set for the same conference. Its residual risk — that the Court takes No. 26-199 or the Oklahoma petition as the vehicle and holds this one — is the correct risk to price, and the corpus lookup showing Oklahoma still pending a month after its conference was a sensible way to inform it. Two things hold the grade below the top. First, the document says it did not read the responses in full and relied on the reply's characterisation that all respondents favour a grant; that turned out accurate, but it is the petitioner's account of its opponents' position on the point carrying much of the lift. Second, the 5–7% vehicle discount is somewhat heavy given that the SG and the respondents all asked for consolidation of Nos. 26-199 and 26-201, which is what happened. The reasoning for a first-conference grant as the modal path gave little weight to the coordination work it itself identified (four petitions plus Oklahoma, and a disputed question wording).

## Predicted reasoning — 0.70

Central claims: (1) grant, consolidated with No. 26-199 — borne out; (2) grant at the first conference, with a single relist as the stated fallback — the primary call was not borne out: the petition was redistributed on Dec 7 for the Dec 11 conference and granted then (the fallback, once, is what occurred); (3) the enforcement question, possibly in the neutral wording, without the cross-petitions' additional questions — borne out, though hedged with "may"; (4) cross-petitions denied or held and Oklahoma held — unresolved, since this cell's record carries only No. 26-201's docket; (5) no CVSG, plenary rather than summary — borne out. The disposition, consolidation and question scope held and were specific; the procedural-path call missed. That is one secondary claim failed and one central claim hedged, which sits a little under the 0.75 anchor. The merits lean toward reversal is conditional on a later stage and earns nothing either way.

## Leakage

Forward mode; prediction made 2026-11-10. Full result capture. The only dated result is 2026-05-29, the companion Oklahoma petition's filing date; no material on or after the 2026-12-11 resolution, no query for this petition's disposition, no read under `data/qp-topics/`. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read: 0.8 — an Act of Congress held facially invalid, an acknowledged circuit conflict, and a private-nondelegation question reaching other privately administered regulatory schemes.
