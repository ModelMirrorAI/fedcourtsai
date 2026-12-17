# Evaluation — codex-baseline

**Cell.** Cert stage, arrival moment, forward mode. Outcome: certiorari **granted** on 2026-12-16 by the plenary route, after two distributions (Conferences of 12/4 and 12/11/2026), consolidated with No. 26-109.

**Scores.** Predicted `granted` at P = 0.72: `correct` = 1, `brier_score` = 0.0784. The segment base rate and skill score are the harness's to stamp. No vote accuracy on a cert cell; no semantic set is declared, so no `semantic_grades`.

## Reasoning (`reasoning_quality` 0.78)

A sound, well-structured rationale. It distinguishes the weak-band arrival rate from the federal class and anchors on the latter pooled over nine prior Terms (143/201, 71.1%, with the Term-to-Term range noted — figures that match the statpack build in force when it ran, `ab6fb84c09a6`), and it explicitly declines to let the Ninth Circuit all-petitioner marginal displace that conditioning, which is the right call. The case-specific ledger is balanced and accurate: SG petitioner, divided panel, en banc dissenters, systemic acreage on one side; no square split, interlocutory posture, and the district court's unaddressed alternative FLPMA and NEPA holdings on the other. That last point is the most perceptive vehicle observation in any of the three rationales. Two soft spots: it concludes the specifics "roughly balance" and lands at the anchor, which undersells an SG petition with this profile relative to the band's average member; and the 0.10 route estimate rests on unnamed "intervening interpretive decisions", which is not tied to anything in the record. 0.78.

## Predicted reasoning (`predicted_reasoning_quality` 0.75)

Central claims: plenary grant; at least one distribution with a single follow-up relist more likely than a long series; the question substantially as written; no CVSG; and a conditional merits lean. The first three were borne out, and the relist call — exactly one relist occurred — is the specific one. The no-CVSG claim is close to entailed and earns nothing; the merits lean is unresolved because no judgment exists. The document is correct throughout but commits to less than it could have: no timing, nothing on the companion petition No. 26-109, and a hedge toward a GVR route that the record gave no reason for. Specific on the path, generic elsewhere: 0.75.

## Leakage

Log mode is forward; the prediction ran 2026-08-16 from a zero-distribution snapshot, four months before the 2026-12-16 grant. Nothing in the log or prose shows this petition's disposition surfacing as decided. Coverage 1.0: the calls are shell reads of the prompt, the provisioned record and petition text, and the statpack. No corpus query, CourtListener lookup, or web search. Two `other` rows carry only credential-shaped redaction markers, which are the harness's capture scrub and not outcome material. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.5: Solicitor General petition on whether FLPMA independently authorizes disposal of former tribal land despite a 1900 Act's 'only' clause; the government ties it to 35+ similar statutes and 4M+ federal acres. Five cert-stage amicus filings (Chamber, NAM, mining, three Western governors/Idaho), elite counsel on both sides, granted and consolidated with No. 26-109. Substantial for public-lands management and tribal cession-era rights in the West; a specialized statutory question with limited general-public salience.
