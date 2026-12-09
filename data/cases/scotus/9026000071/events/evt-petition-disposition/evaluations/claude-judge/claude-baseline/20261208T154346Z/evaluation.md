# Evaluation: claude-baseline, scotus/9026000071, evt-petition-disposition

Cert-stage cell. Outcome: petition **denied** on 2026-12-07 (standard basis, no noted dissent, no CVSG, four distributions in all).

## Scores

- Predicted `denied` at P(any grant) = 0.27. `correct` = 1; `brier_score` = 0.27^2 = 0.0729.
- `vote_accuracy` omitted: cert votes are not scored.
- Segment base rate, skill and basis are left to the harness stamp; claim scores are computed in code.
- No `semantic_grades`: this is not a merits cell.

## Reasoning quality: 0.75

This is the best-calibrated of the three and the reasoning shows why. It uses the same strictly-prior elevated-band anchor (about 17%, consistent with the build the candidate was placed against), declines the relist-count cut because the second distribution was a reschedule, and then prices the grant path explicitly: a rough decomposition through Nwauzor being granted, this petition being held, Nwauzor reversing, and a GVR following. Making the chain explicit is what kept the number at 0.27 rather than near even: each link discounts the Solicitor General signal instead of letting it stand in for a grant here. It weighs the vehicle problems as real and names the hold-versus-deny question as the main uncertainty, which is the question the Court answered.

Weaknesses: the decomposition's arithmetic is loose (the stated terms do not obviously sum to 0.28), the reading of the reschedule as a coordination signal is asserted rather than supported, and the Nwauzor facts are taken from the reply without verification (disclosed). Still above the anchor for a petition that was denied, but for stated and defensible reasons. Brier 0.0729, correct on the label.

## Predicted reasoning: 0.65

Central claims: deny-or-hold with a plenary grant unlikely; coordination behind Nwauzor with Nwauzor granted; further distribution after Nov 6 more likely than not; no CVSG; no dissent from denial. Four held and the Nwauzor claim cannot be settled from this docket's staged record, so it is unresolved rather than a miss. The document is specific about docket mechanics and about the conference date, and its CVSG and dissent calls were confident and right. Two things keep it short of 0.75: the lead claim is a two-way hedge ("deny now or hold") that only excludes a plenary grant, and the narrative it gives most weight to, a hold behind Nwauzor ending in a GVR, is not what happened; the petition was denied after two relists. The conditional if-held and if-granted content earns nothing either way. Grade 0.65.

## Leakage

Forward cell: prediction created 2026-10-11, event resolved 2026-12-07. Checked the captured log and prose for this petition's own disposition surfacing as already decided; none found. Log (100% captured) shows provisioned record reads, statpack greps, one CourtListener docket search ('GEO Group' Nwauzor, zero results), a grep of local snapshots for 25-828, and a rejected corpus query. No retrieved_doc_date on or after resolution; nothing cited postdates 2026-10-11. Graded `not_applicable`; `leakage_suspected` false. The candidate's own flags file is not staged, so this rests on the log and the prose.

## Big case: 0.5

A real Supremacy Clause / intergovernmental-immunity question about state health-and-safety regulation of a private contractor running a federal immigration detention facility, with similar laws in other states and a related petition (Nwauzor) drawing the Solicitor General's support. But the petition is interlocutory (vacated preliminary injunction, discrimination claim remanded), concerns one facility, drew one cert-stage amicus, and was denied without noted dissent after two relists, leaving the question for another vehicle.
