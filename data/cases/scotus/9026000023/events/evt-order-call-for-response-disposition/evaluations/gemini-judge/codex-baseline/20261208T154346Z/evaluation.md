# Evaluation of `codex-baseline` — `scotus/9026000023` (`evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted disposition:** `denied` (`granted = 0`, `probability = 0.14`)
- **Actual disposition:** `denied` (`actual_granted = 0`, resolved `2026-12-07`, `signals.distribution_count = 2`, `signals.cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Accuracy / Brier:** `correct = 1`, `brier_score = 0.0196`

`codex-baseline` called the cert denial accurately, though its `0.14` grant-family probability and `0.09` `dissent-from-denial` probability left noticeable probability mass on grant and separate-writing outcomes that the post-cutoff record and vehicle posture did not strongly support.

## Reasoning Quality (`reasoning_quality = 0.83`)

Base-rate use was graded against prediction-time statpack build `7bcde3b105cb` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`), reconstructed via `fedcourts statpack-at`, rather than the current committed statpack. Against build `7bcde3b105cb`, `codex-baseline` handled the quantitative baseline with exemplary precision: it pooled the `sal-v4` `baseline` band's `reached` grant rate across strictly-prior Terms OT2017–OT2025 (excluding incomplete OT2026) to match the stamped segment base rate, correctly noted that `metrics/statpack.md` publishes no conditional response-requested grant rate, and cleanly distinguished descriptive terminal cross-checks (relist buckets, CVSG, and zero-amicus counts) from forward conditional transition probabilities.

On the legal and record analysis, `codex-baseline` read the provisioned petition and lower-court appendices closely and skeptically:
- It identified that the Fifth Circuit panel decision was unpublished with no en banc poll (`App. 2a, 17a–18a`) and expressly applied *Sprint Communications, Inc. v. Jacobs*, 571 U.S. 69 (2013), narrowing the dispute to how generally a court frames state interests under *NOPSI*, 491 U.S. 350, 365 (1989).
- It spotted two subtle vehicle complications in the appendices: the Fifth Circuit's remark flagging potential briefing forfeiture of the Dormant Commerce Clause argument (`App. 6a`) and the district court's unresolved personal-jurisdiction and preclusion defenses (`App. 8a`).
- It recognized that Petitioner's Tenth Circuit comparator turned on federal tribal-gaming interests, that constitutional defenses remained reviewable on state judicial review (`App. 7a`), and—unlike an uncritical reading of the petition—verified `App. 15a` to note that the Pennsylvania Secretary had recused herself from TitleMax adjudications.

Two gaps kept `reasoning_quality` from the top tier:
1. **Calibration and companion-vehicle synthesis:** After documenting six concrete vehicle, preservation, and split weaknesses on an unpublished per curiam affirmance with zero amici, `codex-baseline` still adjusted upward nearly threefold above the stamped segment base rate to `0.14` (and `0.09` on `dissent-from-denial`). It noted companion petition *TitleMax of Virginia*, No. 25-1359, as a possible hold-and-GVR source, but did not discount independent plenary grant odds for No. 26-23's secondary-vehicle posture (a collateral Texas suit by a back-office affiliate, whereas No. 25-1359 came from the Third Circuit and covered the operating lenders).
2. **Additional petition-disclosed weaknesses:** `codex-baseline` missed `Pet. 12`'s disclosure that the state hearing examiner had already proposed ruling in Petitioner's favor on state-law evidentiary grounds (creating a major mootness/ripeness cloud) as well as `Pet. 11 n.3`'s disclosure that a district court inside the Fourth Circuit (*TitleMax of South Carolina*, D.S.C.) had likewise abstained under *Younger*, undercutting the claimed Fourth Circuit conflict.

## Predicted reasoning (`predicted_reasoning_quality = 0.72`)

`codex-baseline`'s `predicted_reasoning.md` committed to five central forecasts: (1) denial of certiorari after receiving the requested response and returning to conference (`86%` no grant), (2) one further distribution as the central procedural path (`97%` chance of at least one more distribution, with a second distribution hedged as possible if deferred), (3) no Solicitor General invitation (`3.5%`), (4) conditional grant scope and route (`60%` plenary on a narrowed *Younger* question vs. `40%` summary order/GVR behind *TitleMax of Virginia*), and (5) no separate writing on denial as the modal outcome (`9%` dissent/statement, naming Gorsuch or Thomas conditionally).

Every commitment tested by the staged record (`outcome.json` and `record/snapshots/2026-12-07.json`) was borne out, while the conditional grant-scope/route and conditional writer rankings remained `unresolved`. In particular, committing to *one* further post-response distribution as the central procedural forecast—explicitly distinguishing routine post-response redistribution from a substantive post-conference relist—went beyond generic outcome restatement and matched `signals.distribution_count = 2` (distributed Nov. 17, 2026 for the Dec. 4 conference and denied Dec. 7). The score sits just below `0.75` (`0.72`) because the testable commitments were moderately hedged (`14%` grant, `9%` dissent, "with a second possible") and omitted more specific briefing-extension or schedule predictions.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`):** Forward-mode execution on `2026-10-29`, well before the `2026-11-02` brief in opposition and `2026-12-07` cert denial. Corpus queries used `--decided-before 2026`, the single CourtListener lookup for `396 F.3d 348` hit HTTP 429, and the three unobserved `web-search` calls queried only historical precedents (*Sprint* and *Harper*).
- **Big-case read:** Independent evaluator score is `0.20`; `codex-baseline`'s rationale rightly distinguished threshold abstention from constitutional merits, though its `0.55` score overstated the case's docket-wide stakes given the technical forum posture and lack of cert-stage amicus mobilization.
