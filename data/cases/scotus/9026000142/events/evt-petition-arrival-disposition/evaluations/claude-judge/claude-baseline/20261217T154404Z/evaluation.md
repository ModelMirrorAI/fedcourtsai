# Evaluation — claude-baseline

**Cell:** scotus/9026000142, `evt-petition-arrival-disposition` (stage `cert`, arrival moment). **Outcome:** petition granted 2026-12-16, plenary route, after two distributions (12/4 and 12/11 conferences).

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.65 − 1)² = 0.1225.
- Base rate, skill and claim scores are the harness's; `vote_accuracy` is not scored on a cert cell. Whether 0.65 beat the baseline is for the stamped segment base rate to say; the candidate deliberately set its number *below* its own anchor, and the outcome went the other way.

## Reasoning (`reasoning_quality` 0.78)

The strongest-structured rationale of the three: an explicit federal-band anchor pooled over strictly prior Terms, then itemised adjustments in both directions with a stated net. The case-specific points are accurate to the record — no circuit split claimed, the certify/decertify/recertify history, the D.C. respondeat-superior backdrop, the Menashi dissent, the statutory-avoidance attraction, the President's separate petition — and it is candid about the truncated petition and the absent BIO. What costs it is the net direction: it treated the weaknesses as outweighing the presidential-power pull and landed below the anchor on a petition the Court granted after a single relist. The "alternative route" discount (deny here, take the companion) was reasonable ex ante but the two were in fact handled together. Its reading of `relist-increment` at a zero-distribution arrival state is correct. I did not rebuild the statpack the candidate ran against, so the 143/201 pooled figure is taken as stated rather than verified; it is not marked against the candidate.

## Predicted reasoning (`predicted_reasoning_quality` 0.9)

Central claims: plenary grant; the procedural timeline (BIO extension into Sept–Oct, first distribution Nov–Dec, one to two relists, coordination with the companion petition, disposition by Jan–Feb 2027); QP taken as written; no CVSG / no summary disposition. All are borne out on the staged docket, and the timeline is the discriminating part: the extension ran to October 30, distribution was entered November 17, there was exactly one redistribution, and the consolidated BIO and VIDED marking show the coordination it forecast. The disposition came in mid-December, inside its outer bound but earlier than the window it centred on, and the 0.65 headline is a hedged commitment — hence short of 1.0. The merits-timing and denial-writing content is conditional or not yet resolvable and earns nothing either way.

## Leakage

Forward cell; the case was genuinely open (predicted 2026-08-16, resolved 2026-12-16). The captured log shows provisioned inputs, the statpack, one empty corpus query and four CourtListener searches with pre-resolution document dates. `not_applicable`, not suspected.

## Big case

0.93 — the United States defending a sitting President against an $83.3M personal judgment, with a companion presidential petition and a plenary grant.
