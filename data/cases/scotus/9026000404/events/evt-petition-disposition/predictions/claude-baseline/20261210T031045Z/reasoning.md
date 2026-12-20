# Reasoning: P(grant) = 0.03

**Inputs read.** Snapshot `2026-12-10.json`, `context.json`, the questions presented, the petition (opening sections and reasons-for-granting outline), both briefs in opposition (PJM/Monitoring Analytics and the Solicitor General for FERC; the FERC brief read in full through the start of its argument, the PJM brief through its front matter and question presented), and the first part of the cert reply. I did not read the appendix; my description of the decision below comes from the parties' accounts, which agree on its holding and on Judge Pan's dissent. `same-question.json` lists no similar petitions.

**Anchor.** `context.json` freezes band `baseline` (sal-v10), one distribution, no CVSG, `cert_anchor.rate` 0.052, and the amicus-line reference 0.027 for the `none` arm (no cert-stage amicus briefs). The statpack's amicus cut for zero briefs shows about 3.7% grant family (n=11,215 resolved), and the relist-0 bucket about 1.8%. I take roughly 3-5% as the starting range for a paid, once-distributed, no-amicus petition.

**Upward factors.**
- A divided D.C. Circuit panel, with Judge Pan dissenting on exactly the retroactivity question.
- A claimed direct conflict with the Third Circuit's *PJM Power Providers Group v. FERC* (2024), involving the same grid operator and auction process.
- Experienced Supreme Court counsel (Seth Waxman), and a reply that points to FERC and PJM defending the judgment on different theories.
- Responses were filed rather than waived, by both the government and the intervenors.

**Downward factors.**
- The Solicitor General opposes, and the government's opposition on an agency-review petition is usually decisive.
- The split is at most 1-1 and both respondents offer a plausible reconciliation: the Third Circuit set aside the amendment only for an auction already under way and allowed it for later auctions, while this amendment applies only to future auctions.
- Serious vehicle problems. FERC states that it found the petitioner's energy-efficiency programme fraudulent in a separate 2026 order (about $410 million disgorgement and a $722 million penalty), and the petitioner filed for Chapter 11 in July 2026. The auctions at issue have been run. The petitioner answers that monetary relief remains available and the penalty order is unenforced, but the Court rarely chooses such a petitioner to announce a general retroactivity rule.
- The tariff had a *Memphis* clause reserving the right to change future rates, and FERC read the three-additional-years provision as a limit rather than a right, which gives the Court a case-specific ground that would not resolve the general question.
- No amicus support at all, which is telling for a petition that claims industry-wide importance. Rehearing en banc was denied.

Net: the split and the dissent roughly offset the SG opposition, and the vehicle problems pull the number below the anchor. I land at 0.03, a little above the amicus-line reference and below the band anchor.

**Other claims.** Relist-increment 0.08: the statpack shows most petitions are never redistributed; I add a little for the dissent below and the claimed split. CVSG 0.003: the United States is already a party. Summary route given a grant 0.10: no intervening decision, so a GVR is unlikely. Dissent from denial 0.02, with `order-writers` kept small and consistent with it.

**Uncertainty and discounts.** I did not independently read the Third Circuit opinion or the decision below, so my view that the split is shallow and distinguishable rests on the briefs. The fraud finding is FERC's own characterisation of its order, which the petitioner disputes as unenforced. The corpus queries returned generic recent priors and did not inform the number. No outcome information or third-party forecast of this case surfaced.
