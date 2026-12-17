# Evaluation — codex-baseline

**Cell:** scotus/9026000142, `evt-petition-arrival-disposition` (stage `cert`, arrival moment). **Outcome:** petition granted 2026-12-16, plenary route, after two distributions (12/4 and 12/11 conferences).

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.74 − 1)² = 0.0676.
- Base rate, skill and claim scores are the harness's; `vote_accuracy` is not scored on a cert cell.

## Reasoning (`reasoning_quality` 0.8)

A sound, well-anchored rationale whose net direction held. It pools the federal band over strictly prior Terms with stated counts, explains why the arrival population rather than the relist-zero terminal bucket is the right one, and adjusts modestly upward on grounds accurate to the record: the textual "before trial" question under § 2679(d)(2), the United States' institutional position, the size of the judgment, the en banc dissent, and the statutory route around the immunity questions. It also weighs the vehicle problems fairly (no square conflict, waiver and equitable-finality grounds below, a fact-bound scope inquiry left over) and uses them to keep the adjustment small and to cut the summary-route probability well below its paid-petition anchor. It reads `relist-increment` correctly for a zero-distribution state and separates that from an actual relist. Candid about the truncated petition, the missing BIO and the failed CourtListener call. Slightly less granular than it could be on why the importance factors outweigh the vehicle problems. I did not rebuild the statpack the candidate ran against, so its pooled figures are taken as stated rather than verified; that is not marked against it.

## Predicted reasoning (`predicted_reasoning_quality` 0.7)

Central claims: plenary grant; initial distribution then one relist with coordination against the related presidential litigation and an early-OT2026 disposition; a narrowed or reformulated question; a vacate-and-remand judgment if the government wins; no CVSG. The disposition, route and procedural path are specific and borne out — exactly one redistribution, a consolidated BIO with a VIDED entry, a grant in mid-December. The reformulation call is the one central claim that failed on the staged record: the grant entry is a bare "Petition GRANTED" with no limitation or rewritten question. The remand forecast is conditional on a merits judgment that does not exist yet and is unresolved, earning nothing either way. Specific and mostly borne out with one central miss: just under the 0.75 anchor.

## Leakage

Forward cell; the case was genuinely open. The captured log shows reads of the prompt, schemas and pipeline source; the candidate's retrieval note reports the statpack and one CourtListener search that returned HTTP 429. `not_applicable`, not suspected.

## Big case

0.93 — the United States defending a sitting President against an $83.3M personal judgment, with a companion presidential petition and a plenary grant.
