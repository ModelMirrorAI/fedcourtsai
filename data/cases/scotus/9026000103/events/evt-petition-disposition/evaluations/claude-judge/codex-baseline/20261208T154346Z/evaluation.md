# Evaluation: codex-baseline, scotus/9026000103, evt-petition-disposition

Cert-stage cell (`stage: cert`, `moment: distribution`), graded blind from the staged alias.

Outcome: `Petition DENIED` on the 2026-12-07 order list, after a single distribution (for the 12/4/2026 conference), with no relist, no CVSG, and no noted dissent or separate writing.

## Scores

- Predicted `denied` at P(grant) = 0.025; actual `denied` (`actual_granted` = 0). `correct` = 1.
- `brier_score` = (0.025 - 0)^2 = 0.000625.
- `vote_accuracy` omitted (cert cell). `segment_base_rate`, `brier_skill_score`, `base_rate_basis` and `claim_scores` are left to the harness stamp; no `semantic_grades` block (none is declared on a cert cell).

## Reasoning (`reasoning_quality` = 0.8)

Careful and well-calibrated in its handling of evidence. It keeps the frozen anchor as the starting point, explicitly declines to multiply overlapping cuts, and notes that terminal relist and CVSG buckets do not measure the hazard from the petition's current state, which is the right statistical caution. On the law it gives the petition its due (a serious textual argument, the Baston dissent) and then explains why the split is not square and why the D.C. Circuit's holding is narrower than the petition's framing; it confirms the finality concern against Appendix B rather than taking the opposition's word, and it treats the government's alternative powers as arguments rather than holdings. It is honest about what it did not verify. Weaker points: the path from 5.17% to 2.5% is acknowledged judgment with little structure, and the weights it put on a further distribution (18%) and a separate writing (14%) read high against a record with no amicus, no reply and a strong vehicle objection; neither occurred. The legal analysis is on par with claude-baseline and somewhat less detailed than gemini-baseline's. I do not mark its quoted base-rate figures wrong and did not rebuild its statpack.

## Predicted reasoning (`predicted_reasoning_quality` = 0.75)

Central claims: unsigned denial following the December 4 conference, in December, with no further distribution; no CVSG; no separate writing as the modal result. All borne out. Its third paragraph also gives a specific account of why the Court would pass (weak conflict, effects tied to U.S. oil markets, the consent-judgment finality obstacle), which a bare denial neither confirms nor refutes. It sits slightly below the other two because it is the most hedged of the three on the secondary paths (18% for another distribution, 14% for a writing, 'one or two further distributions' if delayed) and commits to 'December' rather than the order list immediately after conference. Grant-conditional content is unresolved.

## Leakage

Forward cell (context.mode and the log's mode both `forward`, cutoff null): prediction written 2026-11-18, event resolved 2026-12-07. Capture coverage 0.39; the uncaptured rows are the inner halves of wrapped shell commands and are graded on their queries: reads of the provisioned record, statpack sections, and `fedcourts query` calls for cited authorities (580 U.S. 1182, 579 U.S. 325) and generic 2020s denials, each with `--decided-before 2026`. The one legible retrieved_doc_date is 2026-04-30, well before resolution. No CourtListener or web call. The reasoning states it does not know the disposition and did not seek subsequent history. Not a mis-provisioned decided case. Graded `not_applicable`, `leakage_suspected` false.

## Big case

My own read is 0.3: A genuinely open doctrinal question (whether the Foreign Commerce Clause reaches wholly foreign commerce that merely affects the United States, as raised in Justice Thomas's Baston dissent) in a roughly $50M in rem forfeiture of sanctioned Iranian oil. But the petition drew no cert-stage amicus, came on a stipulated-judgment posture with a contested finality question, and was denied at first conference with no relist and no separate writing, so the case itself left no mark; stakes are those of a notable-but-ordinary paid petition against the United States.
