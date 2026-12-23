# Evaluation of `gemini-baseline` — `scotus/73278510` (`evt-order-judgment`)

## Quantitative Summary

- **Outcome vs. forecast:** The Court unanimously reversed the Sixth Circuit and remanded (`judgment: "reversed"`, `actual_granted: 1`, 9–0 opinion by Justice Gorsuch, concurrence by Justice Barrett). `gemini-baseline` predicted `judgment: "affirmed"` (`granted: 0`) with `P(disturbed) = 0.35` (`correct = 0`, `judgment_correct = 0`, `brier_score = (0.35 - 1)^2 = 0.4225`).
- **Per-Justice vote accuracy:** Against the complete 9–0 vote record (`vote_provenance.complete = true`), `gemini-baseline`'s `votes` block placed six Justices (`roberts`, `thomas`, `alito`, `gorsuch`, `kavanaugh`, `barrett`) as `"majority"` and three (`sotomayor`, `kagan`, `jackson`) as `"dissent"`, yielding **6 of 9** label matches (`vote_accuracy = 0.6667`). Substantively, those six `"majority"` calls were forecast as a 6–3 conservative majority *affirming* for Paramount, so the 6/9 match is an artifact of the Court's 9–0 unanimity (where the unanimity floor is `1.0`).

## Rationale Quality (`reasoning.md` — `0.46`)

`gemini-baseline`'s rationale identifies the right historical base rate and circuit alignment at a high level, but shows thin engagement with the provisioned filings and under-justifies a large 35-percentage-point departure from the merits baseline:

1. **Baseline reference without supporting counts.** `gemini-baseline` correctly noted the `69.7%` pooled merits disturbed rate for OT2017–OT2024 (matching the `359/515` figure in the prediction-time statpack verified via `statpack-at` at `ab6fb84c09a6`, and properly excluding OT2025), but omitted the raw counts (`359/515`), parsed-over-granted coverage (`515/557`), and pool-guard exclusions.
2. **Thin engagement with provisioned statutory filings.** Although `questions-presented.txt`, `petition.txt`, and `brief-in-opposition.txt` (which carried respondent's merits brief) were staged in `record/documents/`, the four-paragraph `reasoning.md` never cites the specific VPPA subsections (§ 2710(a)(1), (a)(3), and (a)(4)), never engages petitioner's central textualist argument from `questions-presented.txt` (that Congress wrote `"specific video materials or services"` in § 2710(a)(3) and `"audio visual materials"` in § 2710(a)(4) while leaving `"goods or services"` unmodified in § 2710(a)(1)), and overlooks that both lower courts had *assumed without deciding* covered-provider status and PII disclosure—leaving obvious remand escape hatches that blunted the defendant's liability-floodgates argument.
3. **Over-reliance on a coarse policy heuristic.** Moving from a `69.7%` disturbed prior all the way down to `0.35` rested almost entirely on the generalization that the conservative majority disfavors expansive class-action liability under older privacy statutes (*Facebook v. Duguid*). That analogy conflated outcome preference with interpretive method: *Duguid* favored the defendant on strict grammatical text, whereas here strict textualism cut *against* inserting an unstated audiovisual limitation into `"goods or services"`—which is why all six conservative Justices joined a 9–0 reversal. Note also that `prediction.json` left `big_case_score`, `big_case_rationale`, `confidence`, and every `writing` role `null`.

## Forecast Document Quality (`predicted_reasoning.md` — `0.12`)

Checked against `outcome.json` and the staged writings under `record/opinion/writings/OT2026-3/` (`01-opinion-of-the-court.txt` and `02-concurrence.txt`), `gemini-baseline`'s central forecast got the judgment direction wrong (`affirmed` on a `reversed` decision), capping `predicted_reasoning_quality` at `0.30`:

- **Judgment, holding, and coalition (`not-borne-out`):** The Court rejected the audiovisual-only reading of `"consumer"` that `gemini-baseline` predicted would command a 6–3 conservative affirmance; instead, Justice Gorsuch authored a unanimous 9–0 reversal holding that `"goods or services"` carries its ordinary broad meaning, with no dissent and a solo concurrence by Justice Barrett on Article III standing (`02-concurrence.txt`).
- **Subsidiary credit within the `[0.0, 0.30]` band:** `gemini-baseline` correctly ruled out a DIG in favor of a merits resolution of the circuit split (`borne-out`) and briefly stated the winning textualist proposition (`"that the statutory text unambiguously encompasses all 'goods or services'"`), though it misattributed that proposition to a three-Justice liberal dissent and provided no authorship calls or discussion of remand reservations. A grade of `0.12` reflects modest partial credit for identifying the no-DIG merits posture and naming the plain-text counter-reading while missing the outcome, coalition structure, remand limits, and standing concurrence.

## Semantic Claim Grading (`semantic-v1`)

`gemini-baseline` included both declared `semantic-v1` claims (`majority-ground` and `ground-breadth`). Because `record/opinion/majority-opinion.txt` and `record/opinion/opinion.json` are absent from `record/opinion/` (and substitute files may not be used for `semantic_grades` under the `semantic-v1` contract), both claims are graded `not-addressed` with `mask_ground: "not-ingested"`.

## Leakage and Big-Case Read

- **Leakage:** None (`mode: "forward"`, run on `2026-08-16` prior to oral argument and the `2026-12-09` decision; the single pending-case web search could not retrieve nonexistent outcome material).
- **Big-case read (`0.58`):** Moderately elevated statutory/commercial merits decision resolving a 2–2 circuit split with wide Meta Pixel class-action stakes and substantial industry amicus participation, bounded by a narrow 9–0 textual holding that left downstream VPPA liability defenses open on remand.
