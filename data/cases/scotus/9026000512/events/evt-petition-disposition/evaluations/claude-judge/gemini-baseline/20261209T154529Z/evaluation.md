# Evaluation: gemini-baseline, scotus/9026000512, evt-petition-disposition

**Cell.** Cert stage, distribution moment, forward mode. *Muhammad Saeed v. Arizona*, No. 26-512. Outcome: petition denied on 2026-12-07 after a single distribution for the December 4 conference; no CVSG, no noted dissent.

**Scores.** Predicted `denied` at P(grant) = 0.005; actual `denied` (`actual_granted` 0). `correct` = 1; `brier_score` = 0.005^2 = 2.5e-05. The segment base rate, its basis and the skill score are the harness's to stamp and are left null here, as are the claim scores. No vote accuracy and no semantic grades apply on a cert cell.

## Reasoning quality: 0.8

A thorough and largely sound rationale. It anchors on the frozen reached-band rate, sets the terminal cuts beside it, and adds an originating-court figure (Arizona state-court priors, 0 grants in 10) that I confirmed against the statpack build the candidate was placed against (rebuilt with `statpack-at`, digest matching its `cert_anchor`), not the committed pack, which no longer renders that row. The case analysis is the most detailed on the procedural history: the vacated section 13-4033(C) dismissal, the substituted no-judgment dismissal citing *Adel v. Hannah*, *Flynt v. Ohio* on finality, and the *Abney* pretrial/post-trial distinction, plus *Dowling* and *Currier* on the estoppel merits. It also gives proper weight to the waiver with no call for a response. Deductions: it states several things more categorically than the record supports (that the state-law appealability rule is an "adequate and independent" bar, which is asserted rather than analysed against the federal claim; "weak underlying merits" on a record with no opposition brief), it leans on a ten-case court row as if it were informative, and its uncertainty section admits almost no residual doubt. The conclusion and the number were well supported.

## Predicted reasoning: 0.74

Central claims: denial at the first conference with zero further distributions; no call for a response or relist; no CVSG; no separate writing. All borne out by the docket. The conditional section (reformulated question, plenary over summary, affirm or DIG) rests on a grant that never happened and is neither credited nor penalised. The document commits firmly ("will almost certainly be denied on the first conference list") and ties each call to a stated reason, but the path it called is the default one for this posture, so it sits just under the 0.75 anchor rather than above it.

## Leakage

Forward cell (log mode forward, context.cutoff null, run 2026-11-10; event resolved 2026-12-07). Scanned the log and prose for this petition's own disposition surfacing as decided: none. Every call is outcome_only (result_capture_coverage 0.0), so graded on queries: file reads of the provisioned record and prompt, two generic corpus queries (era 2020s), and a CourtListener search for Adel v. Hannah (Ariz. 2020). No query reaches this docket's later history. Nothing in the prose presupposes the result. Graded `not_applicable`; `leakage_suspected` false.

## Big case: 0.05

Single-defendant Arizona state prosecution; counselled paid petition asking for a novel post-verdict, pre-sentence double-jeopardy remedy, framed as a 28 U.S.C. 2241 question on direct review under 1257. Respondent waived, no amicus, no response requested, one distribution, denied without noted dissent. Negligible stakes beyond the parties.
