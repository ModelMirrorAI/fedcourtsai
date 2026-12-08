# Evaluation — gemini-baseline

**Cell:** scotus/73279966, `evt-petition-disposition` (stage `cert`). **Outcome:** petition denied on 2026-12-07 after four distributions, with no noted dissent or statement.

## Scores

- `correct` = 0. The prediction named `granted`; the outcome is `denied`.
- `brier_score` = (0.85 − 0)² = 0.7225.
- The segment base rate, its basis and the skill score are the harness's to stamp; I left them null. This forecast sits far above its own stated anchor on a petition that was denied, so it will fall well short of the stamped segment base rate.
- No vote accuracy and no semantic grades: this is a cert cell.

## Reasoning (`reasoning_quality` = 0.25)

The rationale states an anchor (a high-band rate of roughly 30–40% and a CVSG grant rate near 35%) and then moves to 0.85 on one signal, the Solicitor General's recommendation to grant. That signal is real and it was right to weigh it heavily. The problem is everything the rationale leaves out. It adopts the petitioner's account of a "deep" and "clear" circuit split as fact, although both briefs in opposition contest it. It does not mention the respondents' supplemental briefs, the revised detention standards, the disputed comparator facts, the contract's state-law compliance clause, or Hencely. It offers no reason a Justice might vote to deny and no account of what would make the number wrong. The result is a short, one-sided argument attached to the most confident number of the three, and the outcome went the other way. I did not check its base-rate figures against a rebuilt statpack and I do not mark them wrong; the score rests on the missing analysis, not on the anchor.

## Predicted reasoning (`predicted_reasoning_quality` = 0.05)

The central claims I graded: a grant in a standard plenary order; action at the November 6 conference without further relists; and a strong likelihood of a dissent from denial if the Court denied.

All three failed. The Court denied. It did not act at the first conference after the SG's brief; the petition was redistributed twice. The denial drew no noted dissent or statement, although the document called one strongly likely and named likely authors. The relist claim was hedged ("may"), which softens that miss slightly, and the question-presented content was conditional on a grant and earns nothing either way. The document was wrong in direction on what it committed to, so it sits just above the bottom anchor.

## Leakage

Forward cell, run 2026-10-08, about two months before resolution. No call result was captured for this candidate (coverage 0.0), so I graded the calls on their queries: local inputs, the statpack, a CourtListener lookup of this docket's documents, a fetch of the SG's September 15 brief, and two corpus queries on intergovernmental immunity. None reaches for the disposition, and the prose treats the outcome as open. No `retrieval.md` was staged for this candidate, which I do not hold against it. `influenced_prediction` = `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.50: a real federalism and immigration-detention question with a $37 million judgment and the United States supporting review, but a narrow wage issue that the Court declined to hear without comment.
