# Evaluation — `gemini-baseline` (`scotus/9026000096`, `evt-petition-arrival-disposition`)

## Outcome and quantitative summary

On December 16, 2026, after initial distribution for the December 4 conference and one relist for the December 11 conference (`distribution_count: 2`, `cvsg_date: null`), the Supreme Court granted plenary certiorari (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`), consolidating No. 26-96 with companion petition No. 26-109 (*J.R. Simplot Co. v. Shoshone-Bannock Tribes*) for one hour of oral argument.

`gemini-baseline` predicted `granted` with `probability: 0.65`, earning `correct = 1` and `brier_score = 0.1225`. Because `0.65` sat below the stamped segment base rate for this `federal` arrival cell on a granted outcome, the forecast underperformed the naive segment baseline even though it called the modal label right.

## Reasoning quality (`reasoning_quality = 0.48`)

Base-rate usage was verified against historical statpack build `ab6fb84c09a6` (`sha256:f8abdb31530370551ced5a16ef3db2ecf512b450e040799d9ec5d03b7b9f48c4`), reconstructed via `uv run fedcourts statpack-at` rather than the current committed statpack. In `ab6fb84c09a6`, `gemini-baseline`'s statement that the `federal` band rate sat between 52% and 60% for Terms 2025 and 2024 accurately reflects those two individual rows, so the numbers were not fabricated. However, reading only the top two small-sample rows instead of pooling across the strictly prior lookback window caused a substantive calibration error: `gemini-baseline` treated `0.65` as an *upward* adjustment above the `federal` anchor when `0.65` actually sat *below* the full strictly-prior pool (and below the stamped segment base rate).

Substantively, `gemini-baseline` captured the top-level institutional signal — the Solicitor General petitioning from an adverse Ninth Circuit ruling restricting BLM's FLPMA exchange authority under a 1900 Act — and correctly explained why a CVSG would not occur and why plenary review outweighed a summary disposition. However, the candidate read only the first 50 lines of `petition.txt` and missed nearly every discriminating cert factor in the provisioned record: Judge Bumatay's panel dissent, the seven-judge en banc dissents by Judges Collins and Tung, the government's quantification of 35+ analogous statutes and more than four million affected federal acres, the companion Simplot petition (No. 26-109), and the countervailing vehicle objections (absence of a circuit split, certified interlocutory appeal posture, and unaddressed alternative district-court NEPA/FLPMA holdings). In addition, `reasoning.md` misread `relist-increment` at an arrival posture (`distribution_count: 0`), treating it as the probability of a post-conference relist rather than any rise above zero distributions.

## Predicted reasoning (`predicted_reasoning_quality = 0.72`)

`predicted_reasoning.md` committed to four central, testable cert-stage claims, in order of emphasis:

1. **One or two relists before disposition** — *borne out* (`distribution_count: 2`: distributed for the Dec 4, 2026 conference and relisted once for the Dec 11, 2026 conference).
2. **Plenary grant of certiorari rather than denial or GVR/summary disposition** — *borne out* (`actual_disposition: "granted"`, `disposition_route: "plenary"`).
3. **No CVSG** because the federal government is already the petitioner — *borne out* (`cvsg_date: null`).
4. **Single question presented taken as written** — *borne out* (the Dec 16, 2026 grant order imposed no question limitation or rewrite).

All four tested central claims held up cleanly (a final conditional sentence on potential dissents from denial was never tested). The grade stops at `0.72` rather than reaching the top anchor because the prose is relatively brief, moderately hedged ("is likely to grant certiorari"), and omits richer case-specific procedural predictions such as consolidation with companion petition No. 26-109 or conference timing.

## Leakage check

`retrieval_log.json` confirms a genuinely open `forward` run executed on `2026-08-16` (`result_capture_coverage: 0.0`, calls logged as `unobserved`), four months before the `2026-12-16` grant order. Queries to `fedcourts query`, CourtListener search (`"23-35543"` — omitted from the candidate's self-reported `retrieval.md`), and web search targeted only the Ninth Circuit decision below. No outcome material existed at prediction time (`leakage_suspected: false`, `influenced_prediction: "not_applicable"`).
