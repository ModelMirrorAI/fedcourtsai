# Evaluation: claude-baseline, scotus/9026000103, evt-petition-disposition

Cert-stage cell (`stage: cert`, `moment: distribution`), graded blind from the staged alias.

Outcome: `Petition DENIED` on the 2026-12-07 order list, after a single distribution (for the 12/4/2026 conference), with no relist, no CVSG, and no noted dissent or separate writing.

## Scores

- Predicted `denied` at P(grant) = 0.025; actual `denied` (`actual_granted` = 0). `correct` = 1.
- `brier_score` = (0.025 - 0)^2 = 0.000625.
- `vote_accuracy` omitted (cert cell). `segment_base_rate`, `brier_skill_score`, `base_rate_basis` and `claim_scores` are left to the harness stamp; no `semantic_grades` block (none is declared on a cert cell).

## Reasoning (`reasoning_quality` = 0.8)

Compact and sound. It starts from the frozen anchor and the no-amicus reference, notes correctly that the D.C. Circuit origin cut pools government petitions and should not be substituted, and identifies the same four things that in fact made this an easy denial: the Solicitor General opposing as respondent, a contested and shallow split, the consent-judgment vehicle problem together with the court of appeals' 'under any version of the test' framing, and unattractive facts. It reads the Thomas/Baston hook correctly as raising relist-for-a-writing risk rather than grant risk. It is candid about its limits: it skimmed the petition, did not rely on the appendix, and took the circuit cases from the briefs without verifying them. Those limits are what keep it below gemini-baseline's depth; the analysis is thinner on why the cited circuits do not conflict and does not check the finality issue against the district court's opinion. I do not mark its quoted base-rate figures wrong and did not rebuild its statpack.

## Predicted reasoning (`predicted_reasoning_quality` = 0.8)

Central claims: denial on the December 7 order list after the first conference without a relist; no CVSG; no separate writing. All borne out. This is the tersest forecast and the only one that names the order-list date outright, and it adds a pointed read that any relist would signal a writing rather than a grant (untested, since no relist occurred). Grant-conditional content is unresolved. As with the others, the outcome it called is the default path for this kind of petition, so it does not reach the top anchor.

## Leakage

Forward cell (context.mode and the log's mode both `forward`, cutoff null): prediction written 2026-11-18, event resolved 2026-12-07. All calls captured (coverage 1.0): reads of the provisioned snapshot, documents and statpack, and two generic `fedcourts query` calls for granted priors. No CourtListener or web call, no retrieved_doc_date on or after resolution, and the reasoning states it knows of no outcome and rests its split analysis on the two briefs. Not a mis-provisioned decided case. Graded `not_applicable`, `leakage_suspected` false.

## Big case

My own read is 0.3: A genuinely open doctrinal question (whether the Foreign Commerce Clause reaches wholly foreign commerce that merely affects the United States, as raised in Justice Thomas's Baston dissent) in a roughly $50M in rem forfeiture of sanctioned Iranian oil. But the petition drew no cert-stage amicus, came on a stipulated-judgment posture with a contested finality question, and was denied at first conference with no relist and no separate writing, so the case itself left no mark; stakes are those of a notable-but-ordinary paid petition against the United States.
