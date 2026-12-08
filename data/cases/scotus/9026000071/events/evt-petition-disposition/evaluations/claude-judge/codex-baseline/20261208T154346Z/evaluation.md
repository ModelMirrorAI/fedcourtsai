# Evaluation: codex-baseline, scotus/9026000071, evt-petition-disposition

Cert-stage cell. Outcome: petition **denied** on 2026-12-07 (standard basis, no noted dissent, no CVSG, four distributions in all).

## Scores

- Predicted `denied` at P(any grant) = 0.46. `correct` = 1; `brier_score` = 0.46^2 = 0.2116.
- `vote_accuracy` omitted: cert votes are not scored.
- Segment base rate, skill and basis are left to the harness stamp; claim scores are computed in code.
- No `semantic_grades`: this is not a merits cell.

## Reasoning quality: 0.6

The rationale is the most thorough of the three. It anchors on the frozen band's strictly-prior reached-band rate (I rebuilt the statpack the candidate was placed against with `statpack-at`, build `0918fb18e74f`, and its pooled figure of 524 / 3,113 reproduces exactly), separates terminal relist/CVSG cuts from forward hazards, and correctly reads the second distribution as a pre-conference reschedule rather than a relist. It read both sides of the split dispute and laid out the vehicle problems (interlocutory ruling, remanded discrimination inquiry, pending second appeal, new ICE contract) that in hindsight are the most natural explanation of a denial.

What costs it is the size of the update. Moving from the anchor to 0.46 rested almost entirely on the Solicitor General's brief in the related Nwauzor petition, known only through petitioner's reply, and on a hold-and-GVR path that requires several things to go right. The rationale itself lists vehicle defects serious enough that it kept denial ahead, yet it priced the petition at nearly even odds. The analysis was sound and honest about its limits (it says the update is judgmental and that the reply's account was not verified); the weighting was too generous to the petitioner. Brier 0.2116, correct on the label.

## Predicted reasoning: 0.7

Central claims, in the document's order of weight: denial as the modal call with a companion GVR as the competing route; at least one and centrally one to three further distributions; no CVSG here; action after November; no separate writing on denial. All five held. The further-distribution call is the discriminating one: the document committed to a range and the docket landed inside it (two more distributions), and it called a post-November decision when a first-conference denial was the ordinary alternative. The conditional merits content (question narrowing, ground) never came into play and earns nothing either way. I hold the grade at 0.7 rather than higher because the headline call was explicitly near a coin flip, and the path the document spent most words on (hold for Nwauzor, then GVR) did not happen.

## Leakage

Forward cell: prediction created 2026-10-11, event resolved 2026-12-07. Checked the captured log and prose for this petition's own disposition surfacing as already decided; none found. Log (94% captured) shows provisioned record reads, statpack reads, two uncaptured web calls (a generic Rule 10 search and the Court's rules PDF, graded on their queries: neither targets this case), and CourtListener lookups of United States v. Washington (2022). No retrieved_doc_date on or after resolution. Graded `not_applicable`; `leakage_suspected` false. The candidate's own flags file is not staged, so this rests on the log and the prose.

## Big case: 0.5

A real Supremacy Clause / intergovernmental-immunity question about state health-and-safety regulation of a private contractor running a federal immigration detention facility, with similar laws in other states and a related petition (Nwauzor) drawing the Solicitor General's support. But the petition is interlocutory (vacated preliminary injunction, discrimination claim remanded), concerns one facility, drew one cert-stage amicus, and was denied without noted dissent after two relists, leaving the question for another vehicle.
