# Evaluation of gemini-baseline

The Court granted plenary review on December 11, 2026, and consolidated No. 26-348 with *United States v. Jackson*, No. 26-304. gemini-baseline favored a grant, vacatur and remand (GVR), so its exact disposition score is **0**. Its 56% probability of any grant earns a Brier score of **0.1936**.

## Reasoning quality

**0.72.** The rationale explains why a government petition asking for a hold can end in denial even if the lead petition wins review. It uses examples from the Solicitor General’s reply, traces which of the two statutory questions could affect Sarcone’s continuing disqualification, and identifies a concrete reason for hearing both cases. Appellate jurisdiction over the Nevada disqualification order was contested, while the New York appeal arose from an order quashing subpoenas. The main weakness is the asserted 85% frequency with which the Court honors the government’s choice of vehicle. The selected hold examples have no comparison group from which to estimate that frequency, yet it drives the 12% allocation to plenary review here. The reliance on *Arthrex* also gives little weight to New York’s argument that its holding concerned one delegable patent function.

I checked the figures against the candidates’ pinned statpack build, `a0d62ae61654`. The rationale correctly identifies the federal reference, but several background counts are wrong even in that build. For example, the paid-petition table shows 10,311 resolved petitions with zero relists. The rationale reports 1,699. This weakens its numerical support without undoing its case-specific legal analysis.

## Predicted reasoning

**0.32.** The forecast named December 11 as the likely next conference, correctly anticipated no CVSG and correctly described the scope of the grant if the Court took this case. Its central sequence failed at the second conference. The Court granted both petitions for joint argument there, foreclosing the predicted hold through spring 2027 and a later GVR. The order gives no merits ruling against which to assess the proposed statutory holdings.

## Leakage

The November 24 forward log includes requests for the official dockets and the *Jackson* briefs. All 76 calls record how the call ended without capturing the returned material. The retrieval note and reasoning describe the initial December 4 listing. The staged docket places the joint grant on December 11. There is no indication that the disposition was available to the predictor.
