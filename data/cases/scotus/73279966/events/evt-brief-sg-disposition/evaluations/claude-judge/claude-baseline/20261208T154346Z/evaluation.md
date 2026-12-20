# Evaluation — claude-baseline

**Cell.** `scotus/73279966`, `evt-brief-sg-disposition` (stage `cert`, moment `sg-brief`). Outcome: petition **denied** on 2026-12-07 after three further conference distributions; no noted dissent from denial.

## Scores

- Predicted `granted` at P = 0.80 against a denial: `correct` = 0, `brier_score` = (0.80 − 0)² = **0.64**.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill score and basis are the harness's to stamp; `claim_scores` is computed in code.
- No `semantic_grades` block: a cert cell declares no semantic set.

## Reasoning quality — 0.42

What was sound: the document correctly read the SG's recommendation (unqualified grant), anchored on the right committed cut (the CVSG population, with the high-band rate as a cross-check), and was explicit that the committed pack does not split CVSG cases by the SG's recommendation, so the step from the mid-30s anchor to 0.80 was labelled as judgement resting on a remembered follow rate rather than a table. It named the two things that in hindsight mattered: respondents' argument that *CoreCivic* is not a true split (a ban on detention contracting versus a wage law), and the open question of how receptive the Court would be to this recommendation. It also disclosed that the petition and BIO were only partly read.

What was weak: having named the split objection, it gave it almost no weight, and then stacked further upward adjustments (dissents below, counsel, judgment size) on top of an SG-follow rate that already prices in cases with those features — a double count that pushed the number to the top of its own stated 70–80% range. The companion-petition point (No. 26-71) was treated only as a source of delay. The 0.50 conditional dissent-from-denial figure sat uneasily with its own observation that a denial here would signal a vehicle or split problem. The outcome was a plain miss at high confidence; the analysis was competent but did not take its own counterarguments seriously.

## Predicted reasoning — 0.10

Central claims, in the document's order of weight: (1) grant of plenary review — failed; (2) redistribution for an October/early-November conference with one or two relists plausible — borne out, and specific on timing (the 11/6/2026 conference), though the mechanics of a post-SG redistribution are close to given; (3) no summary route — held trivially; (4) on the denial branch, a written dissent from denial by Alito, Thomas and/or Gorsuch — failed, the denial was bare; (5) QP and ground if granted — conditional, unresolved, neither credit nor penalty. The lead call is wrong in direction and the one branch that did materialise was also called wrong; only the procedural path keeps it off the floor.

## Leakage

Forward cell; prediction written 2026-10-23, six weeks before resolution. The fully captured log shows only provisioned inputs and the committed statpack. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false. (The docket's 10/7 distribution predates the run but postdates the cell's 9/16 cutoff; the candidate says it did not look, and its forecast treats the redistribution as still to come — consistent with that.)

## Big case

My read 0.58: a real federalism question with operational weight for federal detention contracting and an SG grant recommendation, ending in an unaccompanied denial.
