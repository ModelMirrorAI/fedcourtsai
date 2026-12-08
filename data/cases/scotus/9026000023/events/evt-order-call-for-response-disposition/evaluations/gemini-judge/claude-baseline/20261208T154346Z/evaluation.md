# Evaluation of `claude-baseline` — `scotus/9026000023` (`evt-order-call-for-response-disposition`)

## Outcome and Quantitative Summary

- **Predicted disposition:** `denied` (`granted = 0`, `probability = 0.09`)
- **Actual disposition:** `denied` (`actual_granted = 0`, resolved `2026-12-07`, `signals.distribution_count = 2`, `signals.cvsg_date = null`, `noted_dissent_from_denial = false`)
- **Accuracy / Brier:** `correct = 1`, `brier_score = 0.0081`

`claude-baseline` accurately forecast denial with a well-behaved single-digit grant-family probability (`0.09`) and low secondary probabilities (`cvsg-increment = 0.03`, `dissent-from-denial = 0.04`).

## Reasoning Quality (`reasoning_quality = 0.83`)

Base-rate use was graded against prediction-time statpack build `7bcde3b105cb` (`sha256:84feb6798b6407fea2a17fed92c36d8a8db71d12850a967d840f018295ba4641`), reconstructed via `fedcourts statpack-at`, rather than the current committed statpack. Against build `7bcde3b105cb`, `claude-baseline` selected the right anchor—pooling the `sal-v4` `baseline` band's `reached` rate across strictly-prior Terms OT2017–OT2025 while excluding incomplete OT2026—consistent with the stamped segment base rate, and appropriately recognized that adjusting for a called-for response required judgment rather than any table in the statpack.

`claude-baseline`'s `reasoning.md` stood out on two practical dimensions:
- **Mootness / administrative posture catch:** `claude-baseline` was the only candidate to spot `Pet. 12`'s disclosure that after the October 2025 state evidentiary hearing, the Pennsylvania hearing examiner had already proposed a ruling in Petitioner's favor—an acute vehicle and ripeness/mootness deterrent to certiorari.
- **Explicit companion-vehicle decomposition:** `claude-baseline` modeled how Supreme Court cert practice handles parallel petitions from the same enforcement dispute, recognizing that the Court would take at most one plenary vehicle, that the Third Circuit companion (*TitleMax of Virginia*, No. 25-1359, which had drawn a South Carolina amicus brief and its own response request) was at least as strong a vehicle, and that most of No. 26-23's grant-family probability therefore flowed through a conditional hold-and-GVR path (`0.12 × 0.65 ≈ 0.08` plus ~`0.01` independent grant, consistent with `summary-disposition-route = 0.60`).

Offsetting limitations kept `reasoning_quality` at `0.83`:
1. **Compressed doctrinal and appendix analysis:** `reasoning.md` was brief on why Petitioner's framing conflicted with *NOPSI*, 491 U.S. 350, 365 (1989)—namely, that treating extraterritoriality or personal-jurisdiction defenses as negating an "important state interest" collapses the federal plaintiff's merits defenses into *Younger*'s threshold "generic proceedings" test. It also missed the Fifth Circuit's briefing-forfeiture caveat (`App. 6a`), the unresolved N.D. Tex. personal-jurisdiction and venue-transfer issues (`App. 8a, 16a n.1`), and the intra-Fourth-Circuit *Younger* dismissal in *TitleMax of South Carolina* (`Pet. 11 n.3`), which weakened its 12% plenary grant estimate for the unpublished Third Circuit companion.
2. **Post-cutoff companion docket retrieval:** Although `context.json` specified `cut_kind = "date"` and `cutoff = "2026-08-13"` in `forward` mode, `claude-baseline` fetched the live `supremecourt.gov` docket of companion No. 25-1359 on `2026-10-29`, bringing in post-`2026-08-13` procedural developments on the companion (extensions to `2026-11-02`). Because both petitions were unresolved, this is not outcome leakage, but relying purely on pre-`2026-08-13` context would have kept the temporal conditioning cleaner.

## Predicted reasoning (`predicted_reasoning_quality = 0.76`)

`claude-baseline`'s `predicted_reasoning.md` committed to five central claims: (1) denial of certiorari (`P(any grant) ≈ 9%`, expecting synchronized handling and joint denial with companion No. 25-1359), (2) response-deadline extension aligning roughly with the companion's November 2, 2026 schedule, followed by late-2026 redistribution after BIO and reply and resolution within one or two more conferences rather than a long relist run, (3) no CVSG, (4) conditional on grant-family disposition, a ~60% hold-and-GVR route behind No. 25-1359 rather than independent plenary review of the single QP, and (5) denial without separate writing (Thomas or Gorsuch likeliest conditionally).

Every claim testable against the staged record (`outcome.json` and `record/snapshots/2026-12-07.json`) was borne out, while conditional grant-route/QP forecasts (and the companion's own order, which sits outside this cell's staged snapshot) were marked `unresolved` on the staged record. Calling response-deadline extensions to align briefing into late 2026 (No. 26-23 in fact received extensions to `November 2, 2026`, identical to the companion's deadline), redistribution on Nov. 17 after the reply, and swift conference disposition (`signals.distribution_count = 2`, Dec. 4 conference / Dec. 7 denial) added genuine procedural specificity beyond the headline outcome. Moderate hedging on exact conference count ("one or two more conferences" and "quite possibly" on the extension) and the reliance on forward companion-docket timing place the grade just above the `0.75` anchor at `0.76`.

## Leakage and Big-Case Notes

- **Leakage (`leakage_suspected = false`):** Forward-mode run on `2026-10-29` (`result_capture_coverage = 1.0`). Neither No. 26-23 nor companion No. 25-1359 had been briefed in opposition or decided (`resolved_at = 2026-12-07`). Fetching the live docket of companion No. 25-1359 revealed post-`2026-08-13` extension entries on that companion but zero outcome material.
- **Big-case read:** Independent evaluator score is `0.20`; `claude-baseline`'s `0.35` score and rationale reasonably recognized the case as meaningful for federal-courts doctrine and interstate regulation while remaining technical and below headline scale.
