# Evaluation — gemini-baseline

Cert-stage cell (`moment: response-requested`), TMX Finance Corporate Services v. Spicher. Outcome: petition **denied** on 2026-12-07 after one further distribution (count 2), no CVSG, no noted dissent.

- Predicted `denied`, P(grant) = 0.045 → `correct` = 1, `brier_score` = 0.002025.
- The segment base rate, its basis and the skill score are the harness's to stamp and are left null here. Votes are not scored on a cert cell; no semantic set is declared.

## Reasoning (`reasoning_quality` = 0.8)

The call was right and the best calibrated of the cell: `denied` at P(grant) 0.045 against a denial (Brier 0.002025). The rationale shows its pooling of the frozen band's strictly-prior reached rate Term by Term and then gives the most substantive legal analysis of the three: it reads the alleged split closely (Seneca-Cayuga turning on federal primacy over Indian gaming; Harper and Life Partners predating Sprint; a district court inside the Fourth Circuit also abstaining in a sibling suit), identifies the doctrinal weakness that the petition folds its merits defenses into NOPSI's generic state-interest prong, and treats this suit as the secondary vehicle to No. 25-1359. The one soft spot is the net adjustment: ending slightly *below* the band rate after an affirmative call for a response following a waiver gives that signal close to zero weight, which is a defensible judgment on this record but is asserted, not argued against any evidence about response-requested petitions. The stated confidence and the outcome agree; the reasoning would still have been sound had the Court relisted.

## Predicted reasoning (`predicted_reasoning_quality` = 0.85)

Central claims: the denial after the brief in opposition; exactly one more distribution taking the count to two, with denial at that conference and no relist; the response arriving on time or after a routine extension; no CVSG; no separate writing. This is the most committed forecast in the cell — it named the terminal distribution count and the absence of a post-briefing relist, either of which could have failed — and every one held. The conditional if-granted ground and route earn nothing either way. It did not anticipate timing (it said "a fall conference", which a December 4 conference loosely satisfies), which keeps it short of the top anchor: 0.85.

## Leakage

Forward cell (log mode forward; prediction created 2026-10-29, event resolved 2026-12-07). Checked the log and prose for this petition's own disposition surfacing as decided: none. Every call in this log is outcome_only, so results were not seen and the grade rests on the queries: file reads of the provisioned inputs and statpack, three corpus queries bounded with --decided-before (2026 / 2026-08-13), and one CourtListener search for Harper v. Public Service Commission that the candidate reports was throttled. No query targets this petition's docket or disposition past the snapshot, and the prose cites nothing later than the 2026-08-13 snapshot. Graded `not_applicable`; `leakage_suspected` false.

## Big case

My own read is 0.3: a narrow abstention question from an unpublished decision, with no amici on this docket and a silent denial.
