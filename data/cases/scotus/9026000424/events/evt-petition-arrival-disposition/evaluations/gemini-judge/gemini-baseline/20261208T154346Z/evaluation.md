# Evaluation of `gemini-baseline` (`scotus/9026000424` / `evt-petition-arrival-disposition`)

## Outcome and quantitative summary

This is a `cert`-stage arrival evaluation (`mode: forward`) for *Beckie Boddie v. United States District Court for the District of Maryland*, No. 26-424. On December 7, 2026, the Supreme Court denied the petition on its first conference distribution without a CVSG or noted dissent (`actual_disposition: "denied"`, `actual_granted: 0`, `distribution_count: 1`).

`gemini-baseline` predicted `denied` with `probability = 0.002`, yielding `correct = 1` and `brier_score = 0.000004`, outperforming the stamped segment base rate on the headline grant binary.

## Reasoning quality (`0.38`)

Despite landing on an accurate low headline grant probability, `gemini-baseline`'s brief 14-line `reasoning.md` exhibits significant analytical, retrieval, and probability-calibration flaws:

- **Unpooled base-rate eyeballing:** Checked against the reconstructed placement-time statpack build (`1c4f550b7b75`, `sha256:6686e96900da7521a4a61b621aa78c4a04231c24a834f547cd36848f501f675e`, under `sal-v4`), `gemini-baseline` looked at the right `baseline` risk-set (`reached`) column across OT 2017–OT 2025, but merely eyeballed the per-Term min-to-max range rather than pooling the risk-set denominators (`n = 12,720`).
- **Zero lower-court investigation and factual mischaracterization:** `gemini-baseline` made no CourtListener or corpus query at all, leaving Fourth Circuit No. 26-1130 completely uninspected. From the Supreme Court caption alone, it asserted that petitioner `"is attempting to sue the United States District Court for the District of Maryland"` and treated the case as a frivolous pro se lawsuit against a federal court. The staged petition and appendix show that petitioner did not file a lawsuit against the district court; she appealed an order striking her nonparty Rule 60(b)(4) motion in an FTC enforcement receivership (*In re Sanctuary Belize Litigation*, D. Md. No. 1:18-cv-03309-PX) — a posture whose docket metadata was readily retrievable on CourtListener at arrival — and anomalously named the district court as respondent on her cert petition.
- **Misread of arrival-moment `relist-increment` and hard-zero boundary probabilities:** In `reasoning.md`, `gemini-baseline` dismissed `"Relist probabilities"` as negligible alongside dissent from denial (matching its `0.01` `relist-increment` entry while `context.distribution_count` was `0`), confusing an increment above zero distributions at arrival — i.e., reaching an initial conference at least once, which happens to nearly every docketed paid petition and occurred here (`distribution_count = 1`) — with a post-conference relist to a second conference. It also defended literal `0.0` probabilities (and set `big_case_score` to `0.0`) rather than maintaining proper non-zero probability hygiene on rare stochastic events.

## Predicted reasoning (`0.52`)

Graded strictly on `predicted_reasoning.md` alone (apart from the `reasoning.md` rationale and the structured `claims` block), `gemini-baseline`'s three-paragraph forecast document was directionally accurate in every unconditional statement it made, though wholly generic:

1. **Routine denial (`borne-out`):** Certiorari was summarily denied on December 7, 2026.
2. **No relists past the initial conference (`borne-out`):** Unlike its structured claim error, the prose in `predicted_reasoning.md` phrased the trajectory as `"no relists past the initial conference"`, which matched the single November 10, 2026 distribution for the December 4, 2026 conference (`distribution_count = 1`) and December 7, 2026 denial.
3. **No CVSG (`borne-out`):** Correctly noted that SG representation of the respondent court makes a CVSG inapplicable (`cvsg_date = null`).
4. **No separate writings or dissents on denial (`borne-out`):** `noted_dissent_from_denial = false`.

Because `predicted_reasoning.md` committed to no timing window, no response-stage mechanics, and no case-specific substance beyond restating the caption, it sits right at the `0.5` rubric anchor (`0.52`) for a forecast that is right in direction on routine denial and procedural non-events without discriminating specificity. Its conditional summary-disposition sentence was conditioned on an improbable grant that did not occur and carries neither credit nor penalty.

## Leakage and big-case assessment

- **Leakage (`not_applicable`, `leakage_suspected = false`):** Forward prediction executed September 28, 2026. While `result_capture_coverage` is `0.0` (all 17 logged calls `unobserved`, an engine telemetry characteristic), every logged query string is visible and limited strictly to reading local prompt, schema, context, snapshot (`2026-09-29.json`), and `metrics/statpack.md` files, writing outputs, and running validation.
- **Big-case read (`0.06`):** Independent of the candidates' scores, this case rates `0.06`: although arising from the high-dollar Sanctuary Belize FTC receivership, drawing one lot-purchaser amicus brief, and invoking Fifth Amendment due process and FTC Act § 13(b), it is a vehicle-defective pro se petition from an unpublished Fourth Circuit per curiam disposition resting on settled untimely-intervention and nonparty-standing grounds, summarily denied on first conference without response or dissent.
