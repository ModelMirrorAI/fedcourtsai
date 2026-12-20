# Evaluation — claude-baseline

**Cell.** Cert stage, arrival moment, forward mode. Outcome: certiorari **granted** on 2026-12-16 by the plenary route, after two distributions (Conferences of 12/4 and 12/11/2026), consolidated with No. 26-109.

**Scores.** Predicted `granted` at P = 0.78: `correct` = 1, `brier_score` = 0.0484. The segment base rate and skill score are the harness's to stamp. No vote accuracy on a cert cell; no semantic set is declared, so no `semantic_grades`.

## Reasoning (`reasoning_quality` 0.85)

The strongest rationale of the three and the best-calibrated number (0.78 against a grant). It anchors correctly on the frozen `federal` band pooled over the prior Terms (≈71%, n=201 — matching the statpack build in force when it ran, `ab6fb84c09a6`) and then adjusts on evidence it names and sizes: the SG as counsel of record, a divided panel with dissents from denial of rehearing en banc, the government's quantified systemic stakes, the Court's practice of taking geographically confined public-lands cases without a split, and the vided companion petition with petition-stage industry support. It gives real weight to the other side — no claimed split, a single-statute question, the certified interlocutory posture, elite respondents' counsel — and is candid that the BIO was unseen and that the SG-specific uplift over the band is judgment rather than a published cut. Every feature it leaned on is in the record it was given, and the outcome (a plenary grant consolidated with No. 26-109) is the path it described. Docked slightly because the net +0.07 adjustment is asserted rather than derived: 0.85.

## Predicted reasoning (`predicted_reasoning_quality` 0.85)

Central claims: plenary grant; one to two relists with a grant by late 2026 or January 2027; the companion No. 26-109 granted alongside or consolidated; the question as written; and a distribution timetable keyed to a Sept 21 BIO. The first four were borne out and are specific — the relist count (one), the grant date window (Dec 16), and especially the consolidation with No. 26-109 are calls a competent reader could have made differently. The timetable slipped: the response time was extended a second time, so the first conference was Dec 4 rather than October or early November. That is a secondary detail resting on a later docket event, and it costs little. Conditional content (what a denial would look like, the merits ground if granted) is unresolved and neither credited nor penalised. 0.85.

## Leakage

Log mode is forward; the prediction ran 2026-08-16 from a zero-distribution snapshot, four months before the 2026-12-16 grant. Nothing in the log or prose shows this petition's disposition surfacing as decided. Coverage 1.0: the calls are reads of the provisioned record and statpack plus one corpus citation query for three public-lands precedents (returned no rows). No web or CourtListener lookups. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.5: Solicitor General petition on whether FLPMA independently authorizes disposal of former tribal land despite a 1900 Act's 'only' clause; the government ties it to 35+ similar statutes and 4M+ federal acres. Five cert-stage amicus filings (Chamber, NAM, mining, three Western governors/Idaho), elite counsel on both sides, granted and consolidated with No. 26-109. Substantial for public-lands management and tribal cession-era rights in the West; a specialized statutory question with limited general-public salience.
