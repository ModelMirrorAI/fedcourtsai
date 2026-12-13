# Evaluation: codex-baseline

Cert-stage cell, forward mode. Outcome: the petition was **granted** for plenary review on 2026-12-11 and consolidated with *United States v. Jackson*, No. 26-304.

## Scores

- Probability of any grant 0.76 against `actual_granted` = 1: Brier 0.0576.
- Label `gvr` against `granted`: `correct` = 0. The two labels are distinct on the cert axis, and the route was plenary.
- Base rate and skill are the harness's; I leave them null.

## Reasoning quality: 0.6

The headline number was the best of the three and sat sensibly just above the stamped federal anchor. The document read the record accurately: both grounds of the Second Circuit's holding, Judge Park's dissent, the three-circuit pattern, the weakness of the *Arthrex* split, and New York's alternative request for consolidation with its appellate-jurisdiction and mootness objections to *Jackson*. It checked the reply's hold examples (*Salas*, *Daniels*) and honestly noted both ended in denials.

What it got wrong was the route. Having listed the reasons a second vehicle might be wanted, it still put 88% of the grant mass on a cert-order disposition and left about 9% for the plenary grant that happened. The high any-grant probability therefore rested largely on a hold-then-GVR path that needed the government to win *Jackson*, which sits awkwardly beside a figure above the anchor. The probability came out well; the mechanism behind it did not.

## Predicted reasoning: 0.3

Central claims: *Jackson* taken (borne out), this petition held (failed), GVR in light of *Jackson* (failed), one more distribution (failed), and the conditional that a plenary grant would be heard with *Jackson* on both questions (borne out, since the condition occurred). The document was specific and committed, which is to its credit, but its lead sentence is a three-step path of which only the first step happened. The conditional paragraph described the actual order accurately, which lifts it off the 0.25 anchor.

## Leakage

Forward; predicted four days before the order. Nothing in the log or prose shows the disposition. `not_applicable`.
