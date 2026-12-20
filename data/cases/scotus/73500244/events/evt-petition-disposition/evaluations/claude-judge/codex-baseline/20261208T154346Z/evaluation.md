# Evaluation: codex-baseline, scotus/73500244, evt-petition-disposition

**Outcome.** Cert stage. The petition was denied on 2026-12-07 after a fourth distribution (for the 12/4 conference), with a statement of Justice Gorsuch respecting the denial. `actual_granted` = 0.

**Scores.** Predicted `denied` at P(grant) = 0.41: `correct` = 1, `brier_score` = 0.1681. `reasoning_quality` = 0.5; `predicted_reasoning_quality` = 0.5. The segment base rate, skill score and claim scores are the harness's and are left unset; no votes are scored on a cert cell, and no semantic set is declared.

## Reasoning

The reasoning is careful about its information set and its statistics. It uses the frozen anchor correctly, declines to multiply the relist rate into a band that already reflects trajectory, reads the docket dates accurately, and checks Chavarria's narrow holding at the source instead of taking either brief's word. It also caught an inconsistency between the lower-court docket extraction and the rehearing order and preferred the primary document.

Two things hold it back. First, it noted that the companion McMichael petition was pending and that it might be a preferred vehicle, but did not look up its posture. That petition had been denied three weeks earlier, a fact available from one corpus query and the most informative signal in the case. Second, having found that the government's distinction of Chavarria is "rooted in the actual opinion", that the decision below is unpublished, and that a preservation objection exists, it still moved up from the anchor to 0.41. Its own findings pointed the other way. The label was right, but with the least margin and the highest Brier of the three. It also made an unsigned denial its central call on a docket whose relist pattern it described as possibly reflecting preparation of a writing.

## Predicted reasoning

Central claims: denial; an unexplained, unsigned denial; one further distribution then disposition. The procedural call was specific and right: exactly one more distribution, then a decision. The disposition label was right but held at only 59%. The document's one distinctive commitment about the order itself, that it would carry no explanation and no separate statement, failed: Justice Gorsuch wrote a statement respecting the denial. The document did name Gorsuch as second most likely author if a writing appeared, which is conditional content on a branch it called unlikely. A specific forecast split between borne out and not sits at the middle anchor. The if-granted section earns neither credit nor penalty.

No opinion or writing is staged under `record/opinion/`, so anything the document forecast about the content of a statement on denial is unresolved, not a miss.

## Leakage

Forward cell: predicted 2026-11-09, event resolved 2026-12-07. No retrieved_doc_date on or after the resolution; nothing in the log or prose shows this petition's disposition. Coverage 0.89; the four unobserved rows are hosted web lookups aimed at the Tenth Circuit's 2025 Chavarria opinion PDF and a site search for that case, none directed at this petition. The candidate states it made no own-case outcome lookup and did not retrieve the companion petition's posture; the log is consistent with that. Graded `not_applicable`; `leakage_suspected` false.

## Stakes

My read is 0.4. A real federalism question (whether every automobile is per se an instrumentality of interstate commerce, which fixes the reach of the federal kidnapping statute and bears on other statutes with the same jurisdictional language), backed by two amicus briefs and four conference distributions, and it drew a separate statement on denial. But review was denied, the decision below is unpublished, and the immediate consequence is one defendant's conviction; the question stays open for a later vehicle.
