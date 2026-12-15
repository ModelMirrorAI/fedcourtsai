# Evaluation of `gemini-baseline` (`scotus/9026000110`, `evt-petition-disposition`)

## Outcome and Quantitative Accuracy

On December 14, 2026, the Supreme Court denied certiorari (`actual_disposition = "denied"`, `actual_granted = 0`, `disposition_basis = "standard"`), after one post-opposition distribution on November 24, 2026 for the December 11, 2026 conference (`distribution_count = 2`), with no CVSG (`cvsg_date = null`) and no noted dissent or separate statement (`noted_dissent_from_denial = false`).

`gemini-baseline` predicted `denied` with `probability = 0.008` (0.8% chance of grant), yielding `correct = 1` and a near-zero `brier_score = 0.000064`, substantially beating the stamped segment base rate.

## Reasoning Quality (`reasoning_quality = 0.95`)

`gemini-baseline`'s `reasoning.md` is an exemplary piece of cert-stage legal and empirical analysis:

- **Comprehensive, pinpoint command of all four compounding vehicle barriers.** Reading every provisioned filing (`petition.txt`, both the City and State oppositions in `brief-in-opposition.txt`, and all three state-court orders plus the complaint in `appendix.txt`), `gemini-baseline` demonstrates systematically why the apparent surface signals (five amicus briefs and a September 9 call for responses over waivers) could not survive scrutiny of the oppositions:
  1. *Independent and adequate alternative merits affirmance* (`Pet. App. 2a–3a`; `Pet. 13 n.15`) under both *Lucas* (continued residential and commercial rental income and reversionary interest) and *Penn Central* (2006 acquisition decades after the Rent Stabilization Law attached, alongside unpursued MCI, IAI, commercial-rent, and hardship avenues), left unchallenged by both questions presented.
  2. *Article III forum mismatch and non-preservation on Question 1* (*ASARCO Inc. v. Kadish*, 490 U.S. 605, 617 (1989); N.Y. Const. art. VI, § 7; `28 U.S.C. § 1257(a)`), showing that neither New York court invoked prudential ripeness and that petitioner never raised the jurisdictional-versus-prudential distinction below.
  3. *Contested state-law predicates and preservation gaps on Question 2*, unpacking both New York's comparative hardship formula (`N.Y. Unconsol. Law § 26-511(c)(6)`) and its alternative 6%-of-assessed-value hardship formula (`§ 26-511(c)(6-a)`) to show why respondents credibly disputed petitioner's claim that pending RPTL Article 7 tax-certiorari proceedings barred all hardship relief or that petitioner preserved that contention in the First Department.
  4. *Dominated-vehicle proof via targeted external retrieval.* By reading both Justice Thomas's February 20, 2024 statement respecting denial in *74 Pinehurst LLC v. New York*, 144 S. Ct. 866 (2024), and the Fourth Circuit's February 23, 2026 opinion in companion *Walls v. Prince George's County*, No. 25-1121 (Supreme Court No. 26-107), `gemini-baseline` proved that *Walls* was a strictly cleaner vehicle (a federal forum governed by Article III, an express Fourth Circuit prudential-ripeness footnote, an actual agency waiver denial, and no alternative *Penn Central* merits holding) — yet the Court had just denied *Walls* on November 9, 2026 at its first post-opposition conference without relist or dissent. That comparison fully justified pushing `probability` decisively down to `0.008`.
- **Exact statistical verification.** Every base-rate figure cited in `reasoning.md` was verified against reconstructed statpack build `7ea07eba62d3` (matching `context.statpack_digest`, distinct from the committed `sal-v10` pack), with clear separation between mechanical Rule 15.5 post-opposition circulation (`distribution_count` moving from `1` to `2`) and true conference-to-conference relisting.
- **Minor analytical wrinkle.** In discussing its conditional `summary-disposition-route` probability (`0.45`), `reasoning.md` suggests that because plenary review is heavily blocked by the alternative *Penn Central* holding, a *Pakdel*-style summary vacatur carries nearly half of the tiny `0.8%` conditional grant tail — whereas an unchallenged alternative state-court merits affirmance blocks summary vacatur at least as forcefully as plenary review, and *Walls*'s denial left no pending merits vehicle for a hold-and-GVR. That minor tension on an unreached 0.8% conditional tail does not detract from the rigor of the disposition analysis.

## Predicted reasoning

`predicted_reasoning_quality = 0.96`.

`gemini-baseline`'s `predicted_reasoning.md` commits to highly specific, falsifiable predictions across disposition, Clerk circulation timing, conference timing, terminal distribution count, CVSG, and separate writings — and every unconditional claim came true to the week:

1. **Denial on the order list immediately following the first post-opposition December 2026 conference** (`borne-out`): Distributed for the December 11, 2026 conference and denied (`Petition DENIED.`) on Monday, December 14, 2026.
2. **Late-November Rule 15.5 second distribution bringing `distribution_count` from `1` to `2`, followed by zero conference-to-conference relists** (`borne-out`): Following petitioner's November 20 reply brief, the Clerk distributed the petition on November 24, 2026 for the December 11 conference, and the Court denied it at that first post-opposition conference with no third distribution (`distribution_count = 2`). Ruling out both multi-conference relisting (contrast *74 Pinehurst*'s 13 distributions) and further hold behavior was highly discriminating on the November 19 pre-decision record.
3. **No CVSG** (`borne-out`): `cvsg_date` resolved `null`.
4. **No noted dissent or separate statement** (`borne-out`): `noted_dissent_from_denial` resolved `false`, with a bare `Petition DENIED.` order.

The conditional merits-scope and summary-disposition sections expressly condition on an unlikely grant (`unresolved`) and carry neither credit nor penalty.

## Leakage and Big-Case Notes

- **Leakage (`not_applicable`, `leakage_suspected = false`)**: Forward prediction run on November 19, 2026, 25 days before the December 14, 2026 denial. Tool calls (`outcome_only` capture) queried only provisioned files, the statpack, `fedcourts query` on *Walls* (`26-107`) and *74 Pinehurst* (`22-1130`), and CourtListener opinions from February 2024 and February 2026, with no `data/qp-topics/` reads.
- **Big-case read (`evaluator_score = 0.35`)**: `gemini-baseline`'s `big_case_score` (`0.42`) and rationale align closely with the case's elevated cert-stage amicus mobilization tempered by its procedural posture and severe vehicle limitations.
