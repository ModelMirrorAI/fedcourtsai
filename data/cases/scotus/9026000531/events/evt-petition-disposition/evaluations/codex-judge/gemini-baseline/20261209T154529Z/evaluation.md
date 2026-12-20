# gemini-baseline · Green v. United States, No. 26-531

The Court denied certiorari on December 7, 2026. gemini-baseline correctly predicted denial and assigned a 0.5% probability to any grant. With an actual grant value of 0, the Brier score is **0.000025**.

## Reasoning quality

**0.84 / 1.00.** The analysis explains how Green’s and Selgas’s separate petitions under Rule 12.4 could have different finality dates after a consolidated appeal. It identifies the narrow role of Rule 13.3, the earlier mandate, and the two requirements for a certificate of appealability under *Slack*. The government’s waiver and the absence of an identified circuit conflict support a low grant probability. The candidate used the frozen band and accurately described the terminal zero-relist group in its November 5 statpack build, `f0d231f812c5`.

Several inferences go beyond the evidence. The two direct-review dockets establish the denial dates. They cannot establish how uniformly lower courts have applied § 2255(f)(1), and the district judge acknowledged the lack of authority on these precise facts (App. 8a–9a). An empty similarity search likewise cannot rule out a pending companion. The suggested custody obstacle has little support. Green reported supervised release during the collateral proceedings and continuing consequences, and the district court expressly recognized supervised release as custody (petition p. 3 n.4, App. 5a). These limits matter to the size of the reduction to 0.5%.

## Predicted reasoning

**1.00 / 1.00.** The forecast identified two points at which the case could have taken a different course after the waiver. The Court could have requested a response or distributed the petition again. The candidate committed to neither happening and to a denial on the order list immediately after December 4. The docket confirms that sequence and records no separate writing. The absence of a CVSG was already strongly constrained by the United States’ role. The proposed focus on § 2255(f)(1) and the choice between plenary and summary review depended on a grant, so the denial leaves them unresolved.

## Leakage assessment

The November 6 forward run preceded the December 7 disposition. The log records call outcomes only, so result contents cannot be checked directly. The queries identify the earlier direct-review dockets 22-508 and 22-729, historical citations, and a general finality question. The 2023 denials in the rationale also appear in the petition appendix. No query or cited fact points to the eventual disposition of No. 26-531.
