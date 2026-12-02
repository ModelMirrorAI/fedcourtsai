# Evaluation — codex-baseline

**Cell:** scotus/9526000762, `evt-brief-response-disposition`, stage **interim** (stay of execution, response-filed moment). Outcome: **denied** (`interim_reading: denied`, `interim_granted: 0`), resolved 2026-12-01.

## Scores
- `correct` = 1: predicted `denied`, on the ungranted side with `interim_granted` 0.
- `brier_score` = (0.02 − 0)² = 0.0004.
- No `vote_accuracy` (interim cell). The baseline, skill and `claim_scores` are the harness's on an interim cell and are left unwritten; the prediction froze no band, so no band flag arises.

## Reasoning (`reasoning_quality` 0.84)
Compact and well judged. Base-rate figures match the committed statpack (156/1337; 10/288 for private × capital; margins 73/1194 and 30/316), and it explains why the more favourable response-filed count does not apply to an uninvited execution-day opposition. The legal analysis is balanced: it gives the applicant's conflict and abandonment chronology its due, then identifies the decisive obstacle — the alternative merits ruling affirmed on the merits in 2011, which distinguishes *Christeson* and leaves the judgment standing even if the timeliness ruling were reopened — and adds the district court's untimeliness and speculative-prejudice findings, which the staged appendix bears out. It discloses the truncated portion of the appendix it could not read. Slightly less depth than the fullest analysis on the timing facts, and the final probability (2%) is reached by description rather than a stated adjustment from 3.5%.

## Predicted reasoning (`predicted_reasoning_quality` 0.80)
Central claims: referral by Justice Thomas; denial in a short order on December 1; no further response call; no additional amici; no signed opinion. All are borne out by the order text and `interim_signals` (the hour of the order is not in the record). The document commits clearly but briefly and adds nothing beyond the ladder and the disposition — no order wording, no companion call — so it sits a little under the more specific forecasts, and below the top anchor because the called shape was the strongly expected one. The conditional grant paragraph earns nothing either way.

## Leakage
Forward cell; `not_applicable`. Capture is partial (inner calls unobserved, graded on their queries): provisioned inputs, the statpack, and lookups of *Christeson v. Roper* (2015). None targets this docket's disposition, and the reasoning treats referral as still open.
