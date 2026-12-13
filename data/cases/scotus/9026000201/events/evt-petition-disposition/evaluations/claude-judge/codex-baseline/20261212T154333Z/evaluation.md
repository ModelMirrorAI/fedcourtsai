# Evaluation — codex-baseline

**Cell:** scotus/9026000201, `evt-petition-disposition` (stage `cert`, moment `distribution`). **Outcome:** certiorari granted on 2026-12-11 (plenary route), after one relist, limited to a rewritten enforcement question and consolidated with No. 26-199.

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.96 − 1)² = 0.0016.
- `vote_accuracy` omitted (cert stage). The segment base rate, skill and basis are the harness's to stamp; `claim_scores` likewise.

## Reasoning (`reasoning.md`) — 0.88

The strongest rationale of the cell. It anchors on the frozen federal-band rate and explains why the terminal relist, CVSG and amicus cuts are marginal populations rather than forward hazards or independent likelihood ratios. The case-specific lift rests on features it verified in the filings rather than took from one side: the Fifth Circuit's express acknowledgment of the Sixth Circuit conflict, checked against the decision below; the invalidation of a federal statute on the government's petition; and, read directly from the three responses, that the Horsemen and Gulf Coast acquiesce and Texas does not oppose review of the enforcement ruling. It correctly saw that the earlier GVR made a second summary remand unpersuasive, and it identified the one real vehicle risk (the finality objection from the Oklahoma petitioners) while noting it had only the government's account of it. It also treated the `vided-amicus` relation as weaker than an official Vide link and justified reliance on the companions independently. The residual 0.04 for vehicle selection among five petitions was reasonable. Minor deductions: the document is heavy with process caveats that do not move the estimate, and the 0.35 conditional dissent figure is thinly argued.

## Predicted reasoning — 0.93

Central claims, in the document's order of weight: (1) plenary grant of No. 26-201 with No. 26-199, consolidated — borne out; (2) the question taken is the facial enforcement challenge in a **neutral formulation** that does not presuppose the Authority merely assists the FTC, without the rulemaking or Appointments Clause questions — borne out, and the most discriminating call in the cell: the Court rewrote the question and dropped the petition's "assist the Federal Trade Commission" clause; (3) one further distribution as the central count, then a grant in December or January — borne out by the Dec 7 redistribution for the Dec 11 conference and the grant that day; (4) no CVSG, no summary route — borne out, though the CVSG call was close to entailed by the SG being petitioner; (5) no separate writing — borne out. The document was specific on the points a reader could have called otherwise (relist versus first-conference grant, the question's wording, consolidation). Its merits-stage content is conditional framing and earns nothing either way. Short of 1.0 only because the relist call was a 0.65 lean with a stated alternative rather than a firm commitment.

## Leakage

Forward mode; prediction made 2026-11-10, before the 12/4 conference and the 12/11 grant. The log shows no document dated on or after the resolution, no query for this petition's disposition, and no read under `data/qp-topics/`. Two web-search rows are unobserved; their queries seek the 2025 *Consumers' Research* opinion. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case

My read: 0.8 — an Act of Congress held facially invalid, an acknowledged circuit conflict, and a private-nondelegation question reaching other privately administered regulatory schemes.
