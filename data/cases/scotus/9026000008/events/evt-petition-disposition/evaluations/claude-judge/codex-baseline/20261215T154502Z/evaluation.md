# Evaluation: codex-baseline

Cert-stage cell. The petition was denied on 2026-12-14 after four distributions, with no CVSG and no noted dissent or statement.

## Scores

- **correct = 1.** Predicted `denied`; the outcome is `denied`.
- **brier_score = 0.0784.** (0.28 - 0)^2.
- The segment base rate, its basis and the skill score are the harness's to stamp; I wrote none.

## Reasoning (`reasoning_quality` 0.82)

The strongest of the three rationales on reading the record accurately.

- It read the docket correctly: the second distribution followed a **reschedule** on November 5, before any conference was held, so it was not a post-conference relist. It discounted the relist signal accordingly and declined to substitute a terminal relist-bucket rate for the frozen anchor.
- Its base-rate figures match the statpack build it was placed against (rebuilt with `statpack-at`, digest `sha256:9da7dbfa…`): relist-1 resolved n=2,532, relist-2 n=495 at 41.2%, amicus 2+ n=1,446 at 22.7%. It also said these are terminal-state cuts, not forward transition rates, and not independent of one another.
- It counted 17 amicus briefs, which matches the docket.
- It checked the claimed split instead of accepting either side's description, reading *Vlaming* and finding the holding rests on the Virginia Constitution. That supports its "tension, not a square federal conflict" conclusion.
- The vehicle analysis (reinstatement and accommodation, revised policy, interlocutory posture, disputed preservation) is drawn from the BIO and reply with page cites, and it noted that neither side treats the case as moot.

Weaknesses:

- 0.28 sits above the anchor despite a list of vehicle defects the rationale itself calls serious; the upward weight on a Mirabelli GVR (0.105) was not borne out.
- It put further distribution at 0.42 and treated a clean disposition at the November 13 conference as modal; the petition was distributed twice more.
- It could not verify Mirabelli independently and said so, relying on the parties' descriptions.

## Predicted reasoning (`predicted_reasoning_quality` 0.7)

I treated five claims as central: the denial, the further-distribution path, no CVSG, an unexplained denial, and the vehicle rationale.

- Denial, no CVSG and an unexplained denial all held.
- The one specific call that failed was procedural: the document named disposition without a third distribution as the modal path, and two more distributions followed. Its conditional ("one or two additional distributions rather than a long hold") did match what happened.
- The vehicle rationale cannot be checked against an unexplained denial, so it is unresolved.
- The grant-conditional content (QP2 focus, 60/40 plenary against summary, GVR over summary reversal) earns neither credit nor penalty.

The document is specific and mostly right, with one secondary call missed, so it sits a little under the 0.75 anchor.

## Leakage

Forward mode. Nothing in the log or prose shows this petition's disposition surfacing: the two web calls were uncaptured but aimed at Mirabelli, and the CourtListener calls concerned *Vlaming*. `influenced_prediction` is `not_applicable`.
