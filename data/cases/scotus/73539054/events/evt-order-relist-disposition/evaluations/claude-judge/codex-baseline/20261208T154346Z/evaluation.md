# Evaluation: codex-baseline

Cert-stage relist event, forward prediction made 2026-11-09. Outcome: petition denied on 2026-12-07 after one further distribution (for the 12/4 conference), with no noted dissent.

## Score

- Predicted `denied` at P(grant) = 0.30. Label correct (`correct` = 1); Brier = (0.30 - 0)^2 = 0.09.
- The base rate, skill score and claim scores are the harness's and are left unset. This candidate moved *above* the frozen anchor it quoted, so against a denial it will not beat the stamped segment base rate.

## Reasoning (0.62)

The analysis is careful and faithful to the record. It counts the distributions correctly (two distributions, one true relist), separates the two amici from the duplicate opposition entries, places the forfeiture finding where the brief in opposition places it (footnote 6 of the decision below, on the penalty-count challenge), and reports the Verizon rehearing denial accurately. It treats the terminal relist buckets as population shape and not as a second multiplier, which is the right handling. It is also candid about limits (truncated appendix, amicus briefs known only through the parties).

What costs it is the weighting. The brief in opposition gave three concrete reasons a GVR was unlikely: the theory was forfeited below, AT&T adopted the reading the D.C. Circuit had already used, and the Court had denied Verizon's rehearing petition seeking the same remand on 2026-08-17. The candidate acknowledged all three and still moved up from about 25% to 30% on the strength of the reply. The Verizon rehearing denial is close to a direct read on how the Court viewed this exact request, and it deserved a downward move, not a net upward one. The outcome is consistent with that reading. A single denial does not prove 0.30 was wrong, but the evidence the candidate itself laid out pointed lower.

## Predicted reasoning (0.6)

Central claims: an unexplained denial (held); no further distribution as the modal path, with disposition after the November 13 conference (failed: the petition was redistributed on November 30 for December 4); no CVSG (held, but nearly entailed by the government being the respondent); no separate writing on denial (held). The GVR-route content was conditional on a grant that did not happen and earns nothing either way.

The document is specific and well organized. The disposition and the no-writing call held; the procedural path, which it gave real weight, did not. The claims that held were also the modal defaults, so they discriminate less than the one that failed. That puts it between the 0.5 and 0.75 anchors.

## Leakage

Forward mode. Legible document dates in the log are 2026-05-08 and 2026-06-04, both well before resolution. The two web-search rows are unobserved and are graded on their queries, which target the AT&T opinion. The CourtListener calls read the June 2026 AT&T decision. No sign that this petition's disposition was seen. `not_applicable`, not suspected.

## Notes

I did not rebuild the statpack this candidate was placed against; its quoted anchor and relist/amicus figures match those quoted independently by the other candidates, and I marked nothing wrong on base-rate grounds.
