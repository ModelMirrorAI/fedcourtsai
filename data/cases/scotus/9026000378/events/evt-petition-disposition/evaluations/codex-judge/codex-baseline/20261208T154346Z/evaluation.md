# Certiorari evaluation

codex-baseline predicted denial with a 1% grant probability. The December 7, 2026 denial gives a disposition score of 1 and a Brier score of 0.0001.

**Reasoning quality 0.97.** The rationale tests the asserted split against the rule the Fifth Circuit actually applied. Under *McLin*, facts supporting an inference of taint could suffice at the pleading stage. The panel found those facts missing even in the objections and appellate briefing. codex-baseline explains how that finding limits both the discovery question and the challenge to denial of further leave to amend. It also identifies the prosecutor's trial advocacy as a separate obstacle. (Appendix, App. 4–6, 21–26.)

The discussion of *Chiaverini* gives a concrete reason to discount a possible ground for intervention. Its charge-specific probable-cause rule predates the decisions below, and the panel expressly declined to reach probable cause. Even success on the plea-offer question would leave the panel's causation ruling intact. The rationale also identifies the limits of its comparison with other circuits and of the underlying pleadings available in the appendix.

codex-baseline uses the frozen risk-set anchor and correctly treats the relist and amicus tables as observations at disposition. I checked those figures against prediction-time statpack build `f0a8cabd41e6`. The remaining uncertainty concerns the size of the adjustment to 1%. The denial-filtered corpus sample cannot measure how frequently petitions with these particular defects obtain review, a limitation the rationale acknowledges.

## Predicted reasoning

**1.0.** The forecast specified the orders list following the December 4 conference, an unexplained denial with no separate writing, zero additional distributions, and no invitation to the Solicitor General. The only entry after distribution is the December 7 denial. Its bare text and the outcome's one-distribution count, null CVSG date, and absence of a noted dissent support those calls. The proposed pleading-and-amendment question, plenary route, and possible authors of a separate writing each depended on a step the Court never took.

## Leakage

Forward run on November 8. The logged CourtListener queries concern McLin, and the unobserved web calls target § 1915 and the 2024 Chiaverini opinion. The corpus query sought earlier denials. No query or cited result reveals this petition’s December 7 disposition. The rationale treats December 4 as a future conference.
