# Evaluation of `codex-baseline` — `scotus/9026000424` (`evt-petition-disposition`)

## Outcome and Quantitative Scoring

On December 7, 2026 (`resolved_at: "2026-12-07"`), following its first conference distribution (`distribution_count: 1`, Conference of December 4, 2026), the Supreme Court denied certiorari in a standard unsigned order (`actual_disposition: "denied"`, `actual_granted: 0`, `disposition_basis: "standard"`, `cvsg_date: null`, `noted_dissent_from_denial: false`).

`codex-baseline` predicted `predicted_disposition: "denied"` (`granted: 0`) with grant probability `probability: 0.02`, earning:
- **`correct`:** `1`
- **`brier_score`:** `(0.02 - 0)^2 = 0.0004`

This achieves clear positive skill relative to the stamped segment base rate, though slightly more conservative than a sub-1.5% grant probability warranted for a *pro se* nonparty petition distributed without a response call, and `relist-increment: 0.12` (12%) left a fairly generous tail for a response call or relist that did not materialize.

## Reasoning Quality (`reasoning_quality = 0.86`)

`codex-baseline`'s `reasoning.md` is disciplined, methodologically careful, and well-grounded in the primary record and controlling precedent:

1. **Strong Statistical Conditioning and Evidence Hygiene:** Checked against the rebuilt statpack in force when `codex-baseline` ran (`7ea07eba62d321e1f52ef4712b1dfecf7cda8ede`, `sha256:51adef9eb718f3df6423188358b9c32ada5eda492c113a279dca2a17bbba64c4`, `sal-v8`) via `fedcourts statpack-at`, every base-rate figure `codex-baseline` cited (the `sal-v8` `baseline` pool of `655 / 12,662 = 0.05173`, the `1,282 / 45,129 = 2.84%` modern discretionary-cert table, the `16.33%` `some`-amicus line over `n = 2,315`, and the paid-segment relist, CVSG, and 1-amicus cuts) matches that build exactly. Crucially, `codex-baseline` explicitly avoided substituting terminal zero-relist rates (`1.8%`) for pre-conference risk-set rates and transparently explained why an unprovisioned amicus brief from co-purchasers in the same receivership warranted less uplift than the `16.33%` `some`-amicus average.
2. **Close Reading of `petition.txt` and Primary-Source Verification:** Unlike a superficial skim, `codex-baseline` read `petition.txt` closely enough to identify the November 2024 district-court order on page 17 (`ECF No. 1547`) directing Petitioner to a separate civil-complaint procedure, accurately recognizing that it undermines QP 1's "no forum" premise. `codex-baseline` also retrieved and verified *Sky Cable, LLC v. DIRECTV, Inc.*, 886 F.3d 375, 384 (4th Cir. 2018), via CourtListener (`opinion_id=4259045`), confirming that the Fourth Circuit precedent applied below already recognizes a participating-nonparty exception rather than creating a categorical rule against nonparty appeals, and accurately noted that the provisioned nine-page `appendix.txt` stops at page 5a with a Clerk's Office notice.
3. **Omissions Keeping the Grade Below the Top Tier:** `codex-baseline` missed two structural defects visible from the petition and underlying Fourth Circuit litigation:
   - The 28 U.S.C. § 1654 bar prohibiting a non-attorney trustee from representing an irrevocable trust (*The Boerum Family Trust*, `petition.txt` at 34) *pro se* in federal court.
   - Both the 28 U.S.C. § 2107(b) jurisdictional untimeliness of challenging 2022–2025 orders via a February 2026 notice of appeal and the published *FTC v. Pukke*, 53 F.4th 80 (4th Cir. 2022), *cert. denied*, 144 S. Ct. 73 (2023), holding that the Sanctuary Belize redress collection independently rests on a $120.2 million civil contempt judgment rather than standalone Section 13(b) equitable monetary relief. Missing those compounding bars contributed to leaving `P(grant)` at `2.0%`, `relist-increment` at `12%`, and `big_case_score` somewhat elevated at `0.38`.

## Predicted reasoning

**Grade: `predicted_reasoning_quality = 0.78`**

`codex-baseline`'s `predicted_reasoning.md` got every testable modal outcome right while hedging noticeably more than a maximally crisp forecast:
1. **Denial without another distribution (`borne-out`):** Correctly identified first-conference denial following the December 4, 2026 conference as the modal path (`actual_disposition: "denied"`, `resolved_at: "2026-12-07"`, `signals.distribution_count: 1`), though dated the order more loosely to "during December 2026" rather than committing specifically to the December 7, 2026 order list and reserved a 12% branch for at least one additional distribution.
2. **No CVSG or expected response request (`borne-out`):** Committed that the Court would not issue a CVSG (`0.3%`, `signals.cvsg_date: null`) and noted no response request had occurred or was expected on the modal path.
3. **Denial without explanation or separate writing (`borne-out`):** Forecast that the petition "will most likely end without an explanation or separate writing" (`1.5%` conditional tail), matching `disposition_basis: "standard"` and `noted_dissent_from_denial: false`.
4. **Conditional grant scope and route (`unresolved`):** Reasoned persuasively that any grant would narrow to QP 1's procedural intervention/nonparty-review obstacle rather than QP 2, with 45% cert-order summary disposition and 55% plenary review (correctly observing that *AMG Capital* predates the appellate judgment and thus would not drive a conventional intervening-precedent GVR). Untested because certiorari was denied.

Because all three testable modal predictions were borne out against `outcome.json` and the `2026-12-07` docket snapshot, the document sits solidly above the `0.75` anchor, while its looser timing ("during December 2026"), repeated "most likely" / modal hedging, and prominent 12% redistribution branch keep it at `0.78`.

## Leakage and Big-Case Assessment

- **Leakage (`leakage_suspected = false`, `mode = "forward"`, `influenced_prediction = "not_applicable"`):** Predicted live in forward mode on November 16, 2026, three weeks before the December 4 conference and December 7 denial. `retrieval_log.json` (`result_capture_coverage: 1.0`) confirms all queries were local workspace/statpack reads, three `fedcourts query` lookups on pre-2026/2020s priors, four CourtListener MCP lookups on *Sky Cable* and *AMG Capital*, and four failed official-site search attempts returning no outcome material (`retrieved_outcome_material: false`).
- **Big-Case Read (`evaluator_score = 0.07`):** Routine first-conference summary denial of a procedurally defective *pro se* nonparty challenge to a three-page unpublished procedural order, carrying minimal institutional or doctrinal stakes beyond the affected Sanctuary Belize lot purchasers.
