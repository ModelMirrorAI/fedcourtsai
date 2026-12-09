# Evaluation — claude-baseline

**Cell:** scotus/73279966, `evt-petition-disposition` (stage `cert`). **Outcome:** petition denied on 2026-12-07 after four distributions, with no noted dissent or statement.

## Scores

- `correct` = 0. The prediction named `granted`; the outcome is `denied`.
- `brier_score` = (0.78 − 0)² = 0.6084.
- The segment base rate, its basis and the skill score are the harness's to stamp; I left them null. This forecast moved far above its own stated anchor on a petition that was denied, so it will fall short of the stamped segment base rate.
- No vote accuracy and no semantic grades: this is a cert cell.

## Reasoning (`reasoning_quality` = 0.50)

This is the most thoroughly researched rationale of the three. It pooled a strictly-prior high-band anchor of about 35%, cross-checked it against the CVSG cut, and read the SG's brief and both supplemental briefs. It went further than the others on the counter-evidence: it read the Hencely syllabus and explained precisely which of the petitioner's theories that decision weakens and which it leaves alone, and it set out the revised detention standards, the contract's compliance clause, the comparator dispute and the contested split as reasons "a Justice who wants to deny" could use. Its closing section on where to discount it is candid and specific.

The weakness is in how the evidence was weighed. The rationale started from a remembered follow rate for SG grant recommendations of roughly 75–80%, which it admitted was general knowledge and not a corpus figure, and then took only "a few points off" for four separate downward factors it had just described as meaningful. It also counted the pairing with companion No. 26-71 as evidence for a grant, an inference from two docket entries that it conceded was speculative. The analysis saw the path to denial clearly and then barely priced it, which produced a 0.78 on a petition that was denied. Good research with poor calibration lands in the middle.

## Predicted reasoning (`predicted_reasoning_quality` = 0.20)

The central claims I graded: a plenary grant; at least one further distribution, more likely one or two; an order in November or December 2026 within two conferences of November 6; a written objection more often than not if the Court denied; and a hold or consolidation of No. 26-71.

The bottom-line call, a grant, failed. The relist forecast was specific and held: exactly two further distributions followed, and the Court acted after the second conference past November 6. The denial branch failed: the document said a denial "would draw a written objection more often than not" and named likely authors, and the denial drew none. (Its prose and its 0.45 figure disagree with each other there; I graded the committed prose, and the number points the same way only weakly.) The companion-petition forecast cannot be settled from this docket's staged record. The question-presented framing, the route and the merits view were conditional on a grant and earn neither credit nor penalty. One central miss, one secondary miss and a procedural path borne out put the document slightly below the 0.25 anchor.

## Leakage

Forward cell, run 2026-10-08, about two months before resolution. The log is fully captured. Everything retrieved predates the outcome: the three pre-snapshot filings, the Hencely opinion (April 2026), corpus rows, and the companion docket as it stood in early October. A related decision and a companion docket are legitimate forward signal, and the candidate disclosed each source in its retrieval note. `influenced_prediction` = `not_applicable`; `leakage_suspected` = false.

## Big case

My own read is 0.50: a real federalism and immigration-detention question with a $37 million judgment and the United States supporting review, but a narrow wage issue that the Court declined to hear without comment.
