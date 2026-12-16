# Evaluation: codex-baseline — scotus/9026000097, evt-petition-disposition

Cert-stage cell, forward mode. Outcome: **denied** on 2026-12-14, after a call for a response, a brief in opposition, a reply and a second distribution; no noted dissent.

## Scores

- `correct` = 1: predicted `denied`, outcome `denied`.
- `brier_score` = (0.24 − 0)² = 0.0576.
- The segment base rate, skill score and claim scores are the harness's and are left unset.

## Reasoning quality: 0.7

- **Accurate and careful record reading.** It reads the docket correctly, notes that the passed September conference does not mean the Court held the case, and separates a redistribution from a true relist.
- **Sound anchor.** 644 / 12,883 ≈ 5.0% on the risk-set baseline over OT2017–OT2025, consistent with the statpack build in force at its run (`statpack-at`, build eb6830084a18). It explains why the terminal column and the relist/CVSG cuts are not the right populations.
- **The best legal analysis of the vehicle.** It read the First Circuit opinion and drew out the points that most plausibly explain the denial: the rule governs where services are delivered rather than denying them, the state-law reading sits underneath the federal question, no Free Exercise claim was pleaded, and the closest conflicting authority is an old state decision while the federal cases are employment-retaliation cases. It checked one cited precedent directly. "A request for a response is evidence of interest, not evidence of four votes" is the right frame.
- **The number outran the analysis.** Having listed those obstacles, it still moved from 5% to 0.24, nearly five times the anchor, on a judgmental adjustment it concedes is not fitted. The weaknesses it identified deserved more weight than they got, and that miscalibration is what holds the grade down.

## Predicted reasoning: 0.75

Central claims: (1) denial without explanation after the requested response — borne out; (2) at least one more distribution, most likely the redistribution of completed briefing rather than a substantive relist, followed by denial — borne out exactly: one distribution on November 24 for the December 11 conference, then denial; (3) no CVSG — borne out; (4) no separate writing on the modal path — borne out.

The redistribution-then-denial path is specific in shape and correct, though it names no timing. The grant-conditional section never came into play and earns nothing either way. The document is hedged throughout ("most likely", a 0.24 grant probability beside it), which keeps it at the 0.75 anchor rather than above it.

## Leakage

Forward cell; the case was open when predicted. Captured rows are the provisioned record, statpack and CourtListener lookups of cited precedents. Two hosted web searches are `unobserved`; graded on their queries, they name Espinoza and Carson, not this petition. The one `qp-topics` string in the log is a `find … -not -path` exclusion, which is not a read. `influenced_prediction` = `not_applicable`.

## Big case

My own read is 0.4: a doctrinally significant question with amicus support from 14 States, but a narrow concrete dispute, denied without comment.
