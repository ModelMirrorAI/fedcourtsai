# Evaluation - codex-baseline, scotus/9026000279, evt-petition-disposition

Cert-stage cell (moment: distribution). Outcome: petition **denied** on 2026-12-07 after a single distribution (conference of 12/4/2026), no CVSG, no noted dissent from denial.

## Scores

- Predicted `denied`, P(grant) = 0.12; actual `denied` (`actual_granted` 0). `correct` = 1, `brier_score` = 0.0144.
- `vote_accuracy` omitted (cert stage). The stamped segment base rate, skill, basis and `claim_scores` are the harness's and are left unwritten. No `semantic_grades` (cert cell, no declared semantic set).

## Reasoning quality: 0.72

The call (denied) was right; P = 0.12 is the highest of the three, so its Brier is marginally worse, but still modest for a capital petition with two amicus briefs and a long dissent. The rationale is short and substantive: it identifies precisely why the sleeping allegation matters (lead counsel's share of the witnesses plus the one-lawyer-per-witness rule), states the obstacle as unreasonableness on the state-court record, and makes the useful point that the circuits cited for their reading of Andrew v. White did not decide the two-lawyer question and that the petition itself explains why a closer conflict is unlikely. Its base-rate use is careful - it reconciles the sal-v8 rendering with the sal-v9 context, and notes that amicus counts at disposition include petitions that drew interest later. Weaknesses: the step from the anchors to 12% is asserted more than argued, the down-side vehicle analysis is thinner than the best in the cell (little on the affidavits' timing or the alternative prejudice holding), and the comparison to Woods v. Donald is left ambiguous as to which way it cuts. I did not rebuild the statpack this candidate was placed against and mark none of its base-rate figures wrong.

## Predicted reasoning: 0.88

Central claims: denial after the December 4 conference, zero further distributions, no CVSG, and no separate writing - each stated flatly and each borne out by the docket and the outcome. The no-relist and no-writing calls are discriminating ones in a capital case with a 42-page dissent below (the candidate's own numbers gave them real odds of failing), and the document committed to them without hedging. The second paragraph is conditional on a grant and earns neither credit nor penalty. Short of 1.0 only because the document says nothing about why the Court would deny and the no-CVSG call was close to given: 0.88.

## Leakage

Forward cell: prediction ran 2026-11-25 on the 2026-11-25 snapshot (one distribution, for the 12/4/2026 conference); the petition was denied 2026-12-07. Checked the log and prose for this case's disposition surfacing as decided: none. About half the calls are unobserved duplicates of captured shell rows (coverage 0.54); graded on queries: provisioned record files, statpack JSON, a corpus lookup of No. 23-6573 (a different docket; doc date 2024-01-25), and CourtListener searches/reads for McFarland v. Lumpkin-line authority (doc date 2015-03-30). Nothing aimed at this docket's own disposition; no data/qp-topics read. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read: 0.3. Capital sec. 2254 case on a vivid sleeping-lead-counsel Sixth Amendment claim (Cronic/Strickland under AEDPA, after Andrew v. White), with a long panel dissent, two cert-stage amicus briefs and elite counsel. Life-or-death for the petitioner, but error-correction in character, tied to an unusual one-lawyer-per-witness local practice, with no square split; the Court denied at the first conference with no noted writing, so it set no precedent.
