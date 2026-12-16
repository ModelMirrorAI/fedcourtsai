# Evaluation — codex-baseline, scotus/9026000170, evt-petition-disposition

Cert-stage cell (petition for certiorari, `moment: distribution`), graded blind from the staged alias.

Outcome: petition denied 2026-12-14 (standard denial, no noted dissent, distribution_count 3: Aug 26; Nov 17 for the Dec 4 conference; rescheduled Dec 3; Dec 7 for the Dec 11 conference). The United States filed a brief in opposition on Oct 28, 2026; petitioner replied Nov 12.

## Scores

- Predicted `denied` at P(grant) = 0.08; actual `denied` (`actual_granted` 0). `correct` = 1; `brier_score` = 0.08² = 0.0064.
- `vote_accuracy` omitted (cert stage). Segment base rate, skill and basis are the harness's to stamp and are left null; the prediction froze `band: baseline` under `sal-v4`, so I refer only to the stamped segment base rate. `claim_scores` is likewise the harness's. No `semantic_grades` (cert cell, no semantic set declared).

## Reasoning quality — 0.75

A careful, well-calibrated rationale. The anchor is right and explicitly reasoned: the frozen baseline band's risk-set rate pooled over 2017–2025 (≈5.01% over weighted n=12,720), which matches the per-Term `reached` figures in the statpack build the cell was placed against (`statpack-at`, build 1c4f550b7b75); it correctly declines the terminal rates and correctly refuses to treat the terminal relist/CVSG cuts as likelihood multipliers. It reads the posture accurately — the Sept 28 conference date was superseded by the response request, the pending redistribution is procedural, and a requested party response is not a CVSG — and separates the agency's admitted policy error from any concession on reviewability, identifying the government's unfiled position as the main uncertainty. The record later showed the government opposing, as the rationale's caution implied. Its engagement with the briefs is page-cited and even-handed. What holds it below the top: it works only from the two adversarial briefs (its attempted precedent retrieval failed, as it says), adds no outside signal about how the Court has treated neighbouring petitions, and the step from 5% to 8% is described as a 'modest' adjustment without any quantification of the call-for-response lift. It commits to less than it could have on the government's likely stance.

Base-rate use was checked against the statpack build the candidate was placed against (`uv run fedcourts statpack-at`, build 1c4f550b7b75, landed 2026-09-28), not the currently committed pack.

## Predicted reasoning — 0.7

Central claims: denial with its timing; the redistribution forecast; no CVSG; no noted dissent. The document commits to denial in November or December 2026 — borne out (Dec 14) — and to the additional distribution being a product of completed briefing rather than grant interest, which is how the docket reads. Its 'one additional distribution and then denial' was off by a rescheduling (two added distributions), a margin I do not dock much. No CVSG and no writing both held. It is specific on timing and posture but deliberately non-committal on what the government would say ('not an assumed outcome or an existing concession'), which was the most discriminating open question at the time; that keeps it below the top band. Conditional-on-grant content earns nothing either way. Grade 0.7.

## Leakage

Forward cell (context.mode forward, cutoff null, snapshot 2026-10-06; prediction created 2026-10-06, event resolved 2026-12-14). Capture coverage 0.96; the one unobserved row is a hosted web search whose query targets the Thryv/Cuozzo precedents, not this petition. One CourtListener search for Thryv (throttled per retrieval.md). No retrieved_doc_date on or after resolution, no query for this docket's disposition, an explicit find exclusion of data/qp-topics and no read there. Graded `not_applicable`; `leakage_suspected` false.

## Big case — 0.2

Single reviewability question under 35 U.S.C. 314(d) (does the no-appeal bar cover the PTAB's refusal to decide a 312(a)(2) real-party-in-interest dispute). Matters to the patent bar and the PTO, and drew a call for a response, but there is no circuit conflict (Federal Circuit only), no accepted cert-stage amicus, the Office had already withdrawn the challenged policy, the relief sought was a remand for one RPI determination, and the petition was denied without noted dissent.
