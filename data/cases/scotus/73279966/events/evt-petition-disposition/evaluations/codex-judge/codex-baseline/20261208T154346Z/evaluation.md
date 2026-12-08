# Evaluation of codex-baseline

The Court denied certiorari on December 7, 2026. The predicted disposition was a grant, so exact-label accuracy is 0. The 0.68 grant probability gives a Brier score of 0.4624 against the realized 0.

## Reasoning quality

**0.87.** The rationale identifies what the government brief added after the May invitation. The Solicitor General expressly recommended a grant, pointed to the Third Circuit’s *CoreCivic* decision and explained why the final judgments and settled state-law question made this case ready for review. The candidate checked its starting point against the high-band risk set in prior Terms and recognized that the April and October distributions straddled the invitation. The historical statpack for this assessment is build `1c4f550b7b75` (sal-v4).

The rationale gives a concrete reason four Justices could still pass. The old contract allowed higher compensation, and the individual respondents argued that ICE’s June change would make future wage disputes turn on different terms. The candidate also identified a dispute over which state contractors were comparable and treated the alleged conflict as contested. The move to 0.68 is the least supported step. The historical table groups all invitations together, and the rationale supplies no frequency for favorable recommendations in cases with comparable obstacles. The denial order gives no reason for the Court’s choice.

## Predicted reasoning

**0.34.** The document’s principal forecast was plenary review, which failed. Its procedural calls earned partial credit. The two November distributions confirmed the forecast of at least one more and exceeded its modal count of one. The December 7 order fell within the stated window and matched the silent order the document expected in the event of denial. The Court never reached the grant-conditional question or merits route.

## Leakage

The October 8 forward log and retrieval note identify the September 15 government brief and the two September 29 supplements. The two unobserved web calls target the government brief PDF. The rationale uses those filings and the October 7 distribution. The December 7 denial does not appear in the queries or rationale.
