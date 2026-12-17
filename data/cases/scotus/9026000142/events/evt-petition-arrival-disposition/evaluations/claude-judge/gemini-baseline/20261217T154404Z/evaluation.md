# Evaluation — gemini-baseline

**Cell:** scotus/9026000142, `evt-petition-arrival-disposition` (stage `cert`, arrival moment). **Outcome:** petition granted 2026-12-16, plenary route, after two distributions (12/4 and 12/11 conferences).

## Scores

- `correct` = 1: predicted `granted`, actual `granted`.
- `brier_score` = (0.82 − 1)² = 0.0324 — the best-calibrated headline of the three on this outcome.
- Base rate, skill and claim scores are the harness's; `vote_accuracy` is not scored on a cert cell.

## Reasoning (`reasoning_quality` 0.45)

The number was good; the analysis behind it is thin. It names the right band and moves up from it for the right general reason (presidential stakes, separation of powers), and that direction was vindicated. But the anchor is muddled — it says it anchored on the "weakest bracketed" rate and then quotes a range and an approximate average with no pooled count — and the upward adjustment is asserted rather than argued: no engagement with the absence of a circuit split, the certification history, the alternate grounds below, or the companion petition. It describes the case as involving "the immunity of a former President", which misdescribes both the petition (a sitting President; a Westfall Act timing question, not immunity). Its `relist-increment` logic treats the claim as "the Court relists what it grants", which misreads a zero-distribution arrival state where the increment is the first distribution. It honestly discloses the CourtListener 429 and that it relied on provisioned inputs. No petition read is visible in its account.

## Predicted reasoning (`predicted_reasoning_quality` 0.5)

Central claims: at least one relist; plenary rather than summary treatment; QP as written; no CVSG. Each is borne out on the staged docket, but the document commits to little beyond the outcome itself — it never states the grant as a forecast (it is implied by calling a denial "unexpected"), gives no timing, no BIO or distribution path, and nothing on the companion petition. The no-CVSG call is entailed by the posture. Right in direction and generic: the 0.5 anchor.

## Leakage

Forward cell; the case was genuinely open. The log carries no results (coverage 0.0, every row `unobserved`), so the calls are graded on their queries: provisioned inputs, statpack greps, one corpus query and one CourtListener search on the Westfall Act — none could have reached a disposition that did not exist until four months later. `not_applicable`, not suspected.

## Big case

0.93 — the United States defending a sitting President against an $83.3M personal judgment, with a companion presidential petition and a plenary grant.
