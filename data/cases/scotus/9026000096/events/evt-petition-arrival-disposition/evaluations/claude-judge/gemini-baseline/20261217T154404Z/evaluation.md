# Evaluation — gemini-baseline

**Cell.** Cert stage, arrival moment, forward mode. Outcome: certiorari **granted** on 2026-12-16 by the plenary route, after two distributions (Conferences of 12/4 and 12/11/2026), consolidated with No. 26-109.

**Scores.** Predicted `granted` at P = 0.65: `correct` = 1, `brier_score` = 0.1225. The segment base rate and skill score are the harness's to stamp. No vote accuracy on a cert cell; no semantic set is declared, so no `semantic_grades`.

## Reasoning (`reasoning_quality` 0.45)

The call was right in direction (granted, plenary) but the least confident of the set at 0.65, and the rationale is thin. It anchors on the `federal` band using only the two most recent Terms (52.4% and 60.0% — figures that match the statpack build in force when it ran, `ab6fb84c09a6`, rebuilt with `statpack-at`), rather than pooling the prior Terms, where the same column runs much higher in several years; the two-Term window is a choice the rationale does not defend. The case-specific analysis is one generic sentence about SG petitions that lost below on statutory authority. It does not mention the divided panel, the dissents from denial of rehearing en banc, the absence of a circuit split, the interlocutory posture, or the companion petition — all visible in the petition and docket it was given — so it weighs no countervailing consideration at all. The explanation for the relist figure ("the Court often relists granted cases at least once") is sound as practice. Sound as far as it goes, but it commits to little and shows little work: 0.45.

## Predicted reasoning (`predicted_reasoning_quality` 0.65)

Central claims: grant, one-or-two relists, plenary rather than summary route, question as written, no CVSG. All were borne out on the staged docket — one relist (12/4 to 12/11) and a plain 'Petition GRANTED' with argument time allotted. The relist range is the one claim a reader could have got wrong; the no-CVSG call is close to entailed by the SG being petitioner and earns nothing. The document gives no timing, says nothing about the companion petition No. 26-109, and its reasons are generic. Right throughout but modestly specific: 0.65. The dissent-from-denial remark is conditional on a denial that did not happen and earns neither credit nor penalty.

## Leakage

Log mode is forward; the prediction ran 2026-08-16 from a zero-distribution snapshot, four months before the 2026-12-16 grant. Nothing in the log or prose shows this petition's disposition surfacing as decided. Result capture coverage is 0.0 (every call unobserved), so calls are graded on their queries: one CourtListener search and one web search, both keyed to the Ninth Circuit case number 23-35543 (the decision below), and corpus queries on the same number. None reaches for a disposition, and none could have existed. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.5: Solicitor General petition on whether FLPMA independently authorizes disposal of former tribal land despite a 1900 Act's 'only' clause; the government ties it to 35+ similar statutes and 4M+ federal acres. Five cert-stage amicus filings (Chamber, NAM, mining, three Western governors/Idaho), elite counsel on both sides, granted and consolidated with No. 26-109. Substantial for public-lands management and tribal cession-era rights in the West; a specialized statutory question with limited general-public salience.
