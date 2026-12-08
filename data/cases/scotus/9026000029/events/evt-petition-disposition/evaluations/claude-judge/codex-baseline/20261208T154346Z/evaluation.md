# Evaluation — codex-baseline, scotus/9026000029, evt-petition-disposition

Cert-stage cell (distribution moment). Outcome: **denied** on 2026-12-07 after a
second distribution (conference of 12/4/2026); no CVSG, no noted dissent;
Justice Alito took no part.

- Predicted `denied` at P(grant) = 0.22 → `correct` = 1, `brier_score` = 0.0484.
- The segment base rate and skill are the harness's to stamp; none is quoted here.
- No vote accuracy (cert stage) and no semantic grades (no set declared on a cert cell).

## Reasoning quality — 0.6

The call (denied) was right, at a probability of 0.22 — the highest of the three and the costliest Brier on a denial. The analysis itself is careful: it anchors on the reached-baseline rate, says plainly that the response request and amicus adjustments are judgment rather than measured ratios, and identifies the denial reasons that the brief in opposition later pressed (section 1257 finality / interlocutory posture, the two independent jurisdictional grounds, the disputed headquarters facts, and the limits of the *Bristol-Myers* analogy, which it checked rather than adopting the petition's framing). The weakness is magnitude: having listed that many vehicle problems in an error-correction petition with no pleaded split, a four-fold lift over its own anchor was generous, and the document leans on the terminal 2+ amicus cut as a "scale check" while conceding it is confounded. Sound reasoning, somewhat over-weighted toward grant: 0.6.

## Predicted reasoning — 0.8

Central claims: denial; exactly one further distribution after the response and reply, then denial; no CVSG; an unsigned denial with no writing; timing in late 2026 or early 2027. All five held on the docket and outcome. The procedural path is the discriminating part — it committed to a single re-distribution followed by denial rather than a relist sequence, and that is what happened (Nov 17 distribution, Dec 4 conference, Dec 7 denial). The if-granted content is conditional and earns nothing either way. It did not foresee Justice Alito's non-participation, which no pre-decision reader could be expected to. Docked from the top because the headline was held at only 78% and the timing claim was broad: 0.8.

## Leakage

Forward cell; prediction run 2026-10-29/30, event resolved 2026-12-07. Retrieval log shows only provisioned record, statpack, corpus queries and older precedent lookups; no retrieved_doc_date on or after resolution and no query for this petition's disposition. Reasoning treats the outcome as open. One dated result (2026-04-29) predates resolution. Three hosted web-search rows are unobserved; their queries target Goodyear/Cox/Bristol-Myers precedent, not this case's outcome. Graded `not_applicable`; `leakage_suspected` false.

## Big case — 0.4

Due-process personal-jurisdiction limits (general jurisdiction at a former headquarters; specific jurisdiction over non-resident plaintiffs) in a large coordinated infant-formula mass tort in Illinois state court. Real commercial stakes, four cert-stage amicus filings and a call for a response, but an interlocutory, error-correction petition from an intermediate state court applying settled doctrine; denied without noted dissent (Justice Alito not participating), so it leaves no national rule.
