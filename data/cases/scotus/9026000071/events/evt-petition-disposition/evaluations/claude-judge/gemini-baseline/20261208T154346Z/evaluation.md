# Evaluation: gemini-baseline, scotus/9026000071, evt-petition-disposition

Cert-stage cell. Outcome: petition **denied** on 2026-12-07 (standard basis, no noted dissent, no CVSG, four distributions in all).

## Scores

- Predicted `denied` at P(any grant) = 0.45. `correct` = 1; `brier_score` = 0.45^2 = 0.2025.
- `vote_accuracy` omitted: cert votes are not scored.
- Segment base rate, skill and basis are left to the harness stamp; claim scores are computed in code.
- No `semantic_grades`: this is not a merits cell.

## Reasoning quality: 0.35

The rationale is one paragraph. It names the right anchor (the prior-Term elevated-band rate of about 17%, which matches the build the candidate was placed against) and correctly identifies the interlocutory posture as the reason to stay below 0.5. But the upward move to 0.45 rests on weak signals: counsel's identity, a single amicus brief, and the profile of the issue. It never mentions the related Nwauzor petition or the Solicitor General's brief there, which the cert reply puts on its first pages and which is the strongest pro-grant fact in the record, nor the brief in opposition's vehicle arguments (pending second appeal, new contract, remanded discrimination claim). The 0.40 CVSG estimate follows from that gap: the reply reports the government had already given its views in the related case, which makes a second invitation unlikely. A near-tripling of the base rate on counsel and salience alone is not well supported. Brier 0.2025, correct on the label.

## Predicted reasoning: 0.4

The document is a short paragraph and never states which way the Court will rule; it describes handling. Central claims: one or two further relists; a CVSG is quite possible; a GVR is unlikely; a dissent should be expected on denial. The relist call is specific and landed exactly (two further distributions). The CVSG and dissent claims were the document's other affirmative signals and neither happened, though both were stated below even odds. The GVR claim is conditional on a grant and is untested. A document with one specific hit, two soft misses, and no committed disposition sits a little below the generic middle: 0.4.

## Leakage

Forward cell: prediction created 2026-10-11, event resolved 2026-12-07. Checked the captured log and prose for this petition's own disposition surfacing as already decided; none found. Log capture coverage is 0.0 (every call unobserved, so graded on queries): provisioned record reads, statpack greps, one corpus query on 'intergovernmental immunity' bounded --decided-before 2026-10-11, and CourtListener docket searches for docket 25-828 and 'GEO Group' run on 2026-10-11, eight weeks before resolution. Queries could not have reached a disposition that did not exist. Graded `not_applicable`; `leakage_suspected` false. The candidate's own flags file is not staged, so this rests on the log and the prose.

## Big case: 0.5

A real Supremacy Clause / intergovernmental-immunity question about state health-and-safety regulation of a private contractor running a federal immigration detention facility, with similar laws in other states and a related petition (Nwauzor) drawing the Solicitor General's support. But the petition is interlocutory (vacated preliminary injunction, discrimination claim remanded), concerns one facility, drew one cert-stage amicus, and was denied without noted dissent after two relists, leaving the question for another vehicle.
