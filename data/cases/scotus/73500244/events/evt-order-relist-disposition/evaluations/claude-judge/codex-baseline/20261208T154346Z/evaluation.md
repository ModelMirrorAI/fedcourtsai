# Evaluation — codex-baseline

**Cell.** Cert-stage relist cell, forward mode. Outcome: petition **denied** on 2026-12-07 after four distributions, with a statement of Justice Gorsuch respecting the denial.

**Scores.** Predicted `denied` at P(grant) 0.44 → `correct` = 1, Brier = 0.44² = 0.1936 (the weakest of the three on this cell). The segment base rate and skill are the harness's to stamp; this forecast sat above the stamped segment base rate on a denied petition. No vote accuracy on a cert cell; claim scores are computed in code.

## Reasoning quality — 0.78

The most careful analysis of the three, and accurate wherever I checked it against the staged filings. It read the whole provisioned record including the appendix, caught that the lower-court-docket enrichment was wrong about rehearing (the appendix carries the Feb. 24, 2026 denial, which the SCOTUS snapshot confirms), and correctly reported two amicus briefs, the unpublished decision, and the government's "dominant use" preservation point. Its strongest move was to test the disputed split rather than take either brief's word: it pulled *Chavarria* itself and found the opinion reserves automobiles and limits its holding to the generic "motor vehicle" allegation, which supports the SG's no-square-conflict argument. That is the kind of weakness that leads to a denial with a separate writing, which is what the Court did. It handled the statpack cuts properly (cross-checks, not multipliers) and stated what would move the number.

The shortfall is in the last step. Having found the best reason for denial on the record, it still raised the probability nine points above the anchor on the strength of the relists, and the rationale never weighs the relist-to-write explanation that its own forecast document mentions. So the legal analysis is the best here and the calibration is the worst of the three, by a small margin.

## Predicted reasoning — 0.62

Central claims: (1) denial — borne out; (2) one further distribution expected — borne out exactly (one more, for 12/4), the document's most discriminating call; (3) a silent denial is likeliest, writing only 35%, Thomas then Gorsuch — not borne out on the modal call, with the realized writer its second name; (4) no CVSG — borne out, near-given; (5) the reason is an unsquare split — unresolved, since neither the order nor any staged text gives a reason. Grant-conditional content earns nothing either way. A specific forecast split between a hit on procedure and a miss on the writing: between the 0.5 and 0.75 anchors.

## Leakage

Forward cell; `not_applicable`. Retrieval was precedent-only (Chavarria); two unobserved web-search rows are graded on their queries, which target that precedent and *Lopez*.
