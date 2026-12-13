# Evaluation — codex-baseline

Cert-stage arrival cell, forward mode. Outcome: **granted** on 2026-12-11, plenary route, consolidated with No. 26-304 (*Jackson*) for one hour of argument, after two distributions (12/4 and 12/11 conferences).

## Scores

- `predicted_disposition` `gvr` against `granted`: **correct = 0** (exact label; a GVR call is distinct from a plenary grant).
- Probability 0.74 against `actual_granted` = 1: **Brier 0.0676**.
- Segment base rate and skill are the harness's to stamp.

## Reasoning (`reasoning_quality` 0.60)

The rationale is careful and well bounded. It states what was and was not read, anchors on the federal band without double-counting the Solicitor General's status, and identifies the real features of the petition: the government's own request to hold for *Jackson*, the discharged grand jury and mootness wrinkle, the forfeiture holding on disqualification, and the acknowledged conflict with the Federal Circuit on delegation. Its any-grant number was close to right.

What failed is the route. It treated the hold request as nearly dispositive of form and put 0.95 of the conditional grant mass on a cert-order disposition, leaving almost nothing for the Court taking both vehicles together. It did not consider that the respondent might ask for plenary review and consolidation (which the later brief in opposition did), nor that the Court often takes a second vehicle precisely to hedge a lead case's vehicle risk. The analysis that a weak lead vehicle can still earn a GVR was sound as far as it went; the overconfidence on route is the flaw, and it produced the wrong label.

## Predicted reasoning (`predicted_reasoning_quality` 0.30)

The document leads with one specific, confident call: hold for *Jackson*, then GVR, not plenary. That central claim failed on both halves — the Court did not hold the petition and granted it for argument. Its second central claim, that the Court would use the companion rather than this record, failed the same way. What held: the grant-family direction, the distribution count (an initial distribution plus about one more, though for a different reason than forecast), and no CVSG (near-entailed). A specific forecast right in direction but wrong on the route it led with sits just above the 0.25 anchor.

## Leakage

Forward cell, predicted more than two months before resolution. The captured log shows only provisioned inputs, the statpack and two generic statutory web lookups. Nothing surfaced this case's disposition. `not_applicable`.
