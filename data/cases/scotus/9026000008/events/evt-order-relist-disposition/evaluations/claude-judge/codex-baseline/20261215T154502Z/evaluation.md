# Evaluation — codex-baseline

**Outcome.** Cert stage. The petition was denied on 2026-12-14 with no noted dissent or statement, no CVSG, and no distribution after the one already on the docket for the 12/11 conference.

**Scores.** Predicted `denied` at P(grant family) = 0.42. `correct` = 1; `brier_score` = 0.1764. The segment base rate and skill are the harness's to stamp; the forecast sits above the frozen band rate on a denial, so the label was right but the number likely trails the stamped segment base rate.

## Reasoning (`reasoning_quality` 0.65)

The most accurate reading of the record. It gets the docket right (four distributions, one a reschedule, December 7 already the fourth), and it notices that the event's stated "first relist" framing does not match that state. Its account of the briefs checks out against the staged brief in opposition: the district reinstated Polk's eligibility, offered the pronoun accommodation and revised the parent-disclosure rule after *Mirabelli*, and respondents floated a remand as a fallback. The doctrinal assessment is measured and correct in its emphasis: *Mirabelli* helped parents and not teachers, *Meriwether* is a university case, *Vlaming* rests on state law, and the preservation dispute weakens the first question. It also explains why the statpack's 3+ relist bucket cannot be read as a probability of a fifth distribution here, which is a careful use of base rates.

The weakness is calibration. Having laid out a case that points to denial, it moved *above* the band rate to 0.42, giving the available *Mirabelli* remand more weight than its own analysis of *Mirabelli*'s parent-specific scope supports. The 0.60 on a further distribution was wrong. The 0.39 on a writing at denial was the best of the three and on the right side.

## Predicted reasoning (`predicted_reasoning_quality` 0.6)

Central claims: denial; most likely with no separate writing; one more distribution first; no CVSG. Denial held, and the silent-denial call is real discriminating content, since both other candidates expected a writing. The further-distribution call failed. The document is brief and its commitments are moderate rather than sharp (the denial is "most likely" beside a 42% grant number), which keeps it short of the 0.75 anchor: two central claims borne out, one secondary claim failed, modest specificity. The GVR and narrowed-question content is conditional on a grant and is neither credited nor penalised.

## Leakage

Forward cell, predicted a week before resolution. 22 of 69 calls are captured and the rest unobserved; graded on queries, they are provisioned reads, statpack reads, two corpus lookups of other dockets and CourtListener searches explicitly bounded before 2026-12-08. Nothing reaches for this petition's disposition. `influenced_prediction` = `not_applicable`.
