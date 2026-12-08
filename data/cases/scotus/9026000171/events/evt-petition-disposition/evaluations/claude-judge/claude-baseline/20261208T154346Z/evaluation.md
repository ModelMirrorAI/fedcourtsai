# Evaluation — claude-baseline

Cert-stage cell (`stage: cert`, moment `distribution`), forward mode. Outcome: **petition denied** on 2026-12-07, standard basis, no noted dissent, no CVSG, two distributions in total.

## Scores

- `correct` = 1: predicted `denied`, actual `denied`.
- `brier_score` = (0.06 − 0)² = 0.0036.
- Segment base rate, skill and basis are the harness's to stamp; left null. No `vote_accuracy` on a cert cell, and no semantic set is declared.

## Reasoning quality — 0.80

A compact, well-built rationale:

- **Anchor is explicit and checks out.** It pools the sal-v4 `baseline` bracketed `reached` rate over Terms 2017–2025 at ≈643/12,877 ≈ 5.0%. I rebuilt the statpack the candidate was placed against (`statpack-at`, build `886549a3ac32`, no alternative build): the bracketed baseline denominators for 2017–2025 sum to 12,877, so the figure is graded against that build and is right. It excludes the case's own Term.
- **Adjustments are named in both directions and are sensible.** Up for the response request (correctly noted as outside the band) and for a recurring question; down for the unpublished opinion below, the fact-bound LRE placement, a split argued by characterisation rather than square conflict, and non-specialist counsel. "Response requests are frequently followed by denial" is the right caution and is what happened.
- **Honest limits.** It says it had not seen the BIO and had not verified the petition's circuit characterisations.

What holds it short of the top: the "roughly doubles-to-triples the grant odds" multiplier for a called-for response is unsourced, and that would imply 10–15% rather than the 6% it lands on, so the netting is judgmental rather than shown. The lower-court analysis rests on the petition's description rather than the appendix, so it missed the waiver/preservation problem in the opinion below.

## Predicted reasoning — 0.95

Central claims taken: denial; exactly one further distribution for a mid-to-late November or early December conference with denial at that conference and no further relist; no CVSG; no summary disposition; no dissent from denial. Every one is borne out on the docket: BIO Nov 2, reply Nov 16, distributed Nov 17 for the Dec 4 conference, denied Dec 7, bare order. The timing-and-path call is the discriminating content — a reader could easily have forecast a relist after a called-for response, or a different window (the response deadline was in fact extended) — and it landed inside the stated window. The "question the Court would take" passage is conditional on a grant and earns nothing either way. Specific and borne out; a touch below 1.0 only because the conference window was fairly wide.

## Leakage

Forward; prediction made 2026-10-14. Log fully captured: local provisioned reads and the committed statpack only, no external retrieval. Nothing surfaces the disposition. `not_applicable`.
