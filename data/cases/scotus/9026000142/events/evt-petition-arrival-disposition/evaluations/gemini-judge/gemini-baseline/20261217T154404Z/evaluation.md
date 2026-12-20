# Evaluation of `gemini-baseline` — `scotus/9026000142` (`evt-petition-arrival-disposition`)

## Outcome and Quantitative Accuracy

- **Stage / moment:** `cert` / `arrival`
- **Predicted:** `granted` at `P = 0.82`
- **Actual:** `granted` (`actual_granted = 1`, `disposition_route = plenary`, `resolved_at = 2026-12-16`, `distribution_count = 2`, `cvsg_date = null`)
- **Accuracy & Brier:** `correct = 1`, `brier_score = 0.0324`. The baseline comparison (`segment_base_rate`, `brier_skill_score`, and `base_rate_basis`) and mechanical `claim_scores` are computed and stamped by the harness against the stamped segment base rate.

## Reasoning Quality (`0.42`)

Although `gemini-baseline`'s `0.82` probability achieved a strong Brier score when the Court granted certiorari, `reasoning_quality` grades the analytical soundness of `reasoning.md` rather than outcome luck alone—and `gemini-baseline`'s rationale suffered from a major self-inflicted blind spot: **it never read the provisioned `petition.txt`**.

- **Failure to inspect the provisioned petition:** Both `reasoning.md` ("relied entirely on the provisioned snapshot, the filed questions-presented text, and the committed statpack base rates") and `retrieval_log.json` confirm that `gemini-baseline` read `documents.json` and `questions-presented.txt` yet never opened `record/documents/petition.txt`, which was provisioned locally and unaffected by the CourtListener HTTP 429 rate limit.
- **Mischaracterization of the legal issue and posture:** Relying solely on the surface wording of the single-sentence Question Presented, `gemini-baseline` assumed the petition asked the Court to adjudicate the substantive merits of whether presidential statements fall within the scope of federal office and repeatedly misdescribed Donald Trump as a **"former President"** (in August 2026 he was the sitting President, as `petition.txt` states on page II and throughout). Consequently, `gemini-baseline` missed the entire dispute actually presented in the petition: whether 28 U.S.C. § 2679(d)(2), waiver, or equitable finality bars *post-trial recertification* after the three-administration Barr-certify / Garland-decertify / Bondi-recertify sequence in an $83.3 million judgment. It likewise missed every concrete certworthiness weight and counterweight in the record—Judge Menashi's en banc dissent, the companion presidential-immunity petition (No. 26-141), the lack of a circuit split, and the alternate waiver/finality grounds below.
- **Imprecise base-rate and arrival-claim handling:** Checked against the prediction-time statpack build `ab6fb84c09a6` (via `fedcourts statpack-at`), `gemini-baseline` did not pool the strictly-prior OT2017–OT2025 `federal`-band counts; instead, it eyeballed a partial `grep` slice of recent Terms ("roughly 52% to 90%", omitting an earlier lower Term in that build) before adjusting upward to `0.82`. It also justified `relist-increment = 0.85` on the ground that the Court routinely relists cases it intends to grant, overlooking that from `distribution_count = 0` at `arrival`, any initial conference distribution already increments the distribution count above zero regardless of post-conference relisting.
- **What held up:** `gemini-baseline` rightly anchored on the `federal` band, rightly recognized that a United States petition raising presidential Westfall Act stakes warranted an upward adjustment over the stamped segment base rate toward plenary review, and rightly noted that a CVSG is practically impossible when the United States is the petitioner.

## Predicted reasoning (`0.60`)

`gemini-baseline`'s `predicted_reasoning.md` is a brief four-paragraph sketch whose cert-stage calls held up in direction, but with generic framing and an inaccurate assumption about what legal question the petition actually tee'd up:

1. **At least one relist before decision (`borne-out`):** Forecast at least one relist from zero distributions, matching the realized path (`Nov 17, 2026` initial distribution and `Dec 7, 2026` relist; `distribution_count = 2`).
2. **No CVSG (`borne-out`):** Correctly forecast no CVSG (`cvsg_date = null`), though virtually entailed by the United States appearing as petitioner.
3. **Plenary review over summary disposition / GVR (`borne-out`):** Favored plenary review with full merits briefing and oral argument over a GVR or summary order, matching `actual_disposition = granted` and `disposition_route = plenary` (though phrased somewhat obliquely via "cases that are eventually granted" and "If granted...").
4. **Taking the single Question Presented as written (`borne-out`):** Forecast taking the single Question Presented as written, matching the unqualified December 16, 2026 `"Petition GRANTED."` order.
5. **Substantive merits scope framing (`unresolved`):** Asserted that the Court would take the question "to definitively rule on the scope of the Westfall Act concerning presidential statements," which both misreads the petition's narrow post-trial recertification timing focus and remains unresolved on a cert-stage record containing no merits opinion.

The conditional dissent-from-denial paragraph was untested because certiorari was granted. Under the forecast-document rubric, a document whose resolved calls hold up (`≥1` relist, plenary grant route, unmodified QP, no CVSG) but that commits to no schedule or case-specific procedural path beyond generic "standard practice" sits modestly above the `0.50` generic-but-right anchor at `0.60`.

## Leakage and Big-Case Read

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward-mode prediction run on August 16, 2026, four months before the December 16, 2026 grant order. Tool outputs are `unobserved` (`result_capture_coverage = 0.0`, standing engine shape), and all logged queries target provisioned inputs, `metrics/statpack.md`, a syntax-rejected `fedcourts query` attempt, and one CourtListener search (`"Westfall Act" Trump`) disclosed as HTTP 429.
- **Big-case read (`0.78`):** Plenary Supreme Court grant on a Solicitor General petition testing post-trial Westfall Act recertification in an $83.3 million defamation judgment against the sitting President; major national visibility and executive-liability stakes, tempered by the narrow procedural posture under 28 U.S.C. § 2679(d)(2).
