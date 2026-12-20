# Evaluation — claude-baseline

**Cell.** Cert-stage relist cell, forward mode. Outcome: petition **denied** on 2026-12-07 after four distributions, with a statement of Justice Gorsuch respecting the denial.

**Scores.** Predicted `denied` at P(grant) 0.42 → `correct` = 1, Brier = 0.42² = 0.1764. The segment base rate and skill are the harness's to stamp; against the stamped segment base rate this forecast moved *up* from the anchor on a case that was denied, so it will not show positive skill. No vote accuracy on a cert cell; claim scores are computed in code.

## Reasoning quality — 0.72

The rationale is compact and accurate on the record. I checked its factual premises against the staged filings: the SG does argue no conflict and that the "dominant use" argument was not made below (BIO), Judge Calvert is the *Bryan* dissenter (petition, reply), two amicus briefs (Cato, Barnett) are on the docket, and the decision below is unpublished. All correct. It anchored on the frozen high-band rate, cross-checked the relist buckets without multiplying marginals, and — the best line in the document — said that for a Commerce Clause question of this kind relist-then-deny-with-a-writing is about as likely as relist-then-grant. That is exactly what happened. It also brought in a real companion signal (McMichael, denied 10/19 rather than held), read it as ambiguous, and disclosed where it came from.

What holds it back: having identified the deny-with-writing path as equally live, it still landed above the anchor at 0.42, and the "reschedule before first conference" reading of the 10/16→11/6 gap is asserted rather than shown. It skipped the appendix by its own account. Analysis is thinner on the merits of the split than codex-baseline's but nothing in it is wrong.

## Predicted reasoning — 0.60

Central claims: (1) near coin-flip leaning denial — borne out in direction, weakly committed; (2) the relist may be a Justice writing, and on denial a writing about half the time, Thomas then Gorsuch — borne out: a Gorsuch statement respecting denial, i.e. the mechanism and the second-named author; (3) decision right after 11/13, further relist only ~0.30 — not borne out: the petition was redistributed for 12/4 and decided 12/7; (4) no CVSG — borne out but nearly given by the posture. The grant-conditional content (question as written, plenary route) earns nothing either way. Specific on the writing path, wrong on timing, hedged on disposition: between the 0.5 and 0.75 anchors.

## Leakage

Forward cell; `not_applicable`. The live-docket fetches for this case and the companion are disclosed and predate the resolution by four weeks; nothing outcome-revealing existed to retrieve.
