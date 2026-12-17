# Evaluation of `codex-baseline` — `scotus/9026000096` (`evt-petition-disposition`)

## Outcome and quantitative summary

On December 16, 2026, following one relist from the December 4 conference to the December 11 conference (`signals.distribution_count = 2`, `cvsg_date = null`), the Supreme Court granted certiorari in No. 26-96 alongside companion No. 26-109, consolidating the two petitions for plenary review and one hour of oral argument (`actual_disposition = "granted"`, `actual_granted = 1`, `disposition_route = "plenary"`).

- **`correct`:** `1` (`predicted_disposition = "granted"` matched `actual_disposition = "granted"`).
- **`brier_score`:** `0.0441` (`(0.79 - 1)^2 = 0.044099999999999986`).
- **Baseline & skill:** Cert-stage `segment_base_rate`, `base_rate_basis`, and `brier_skill_score` are left `null` for `stamp-cell` to stamp. Alone among the three candidates, `codex-baseline` adjusted *upward* (`0.79`) above the stamped segment base rate on a petition that resolved `granted`, earning positive skill over the naive federal-band baseline.

## Reasoning quality (`reasoning_quality`: `0.92`)

`codex-baseline`'s `reasoning.md` is an exemplary cert-stage analysis—methodologically scrupulous, factually exact, and directionally sound. Base-rate citations were checked against the prediction-time statpack build reconstructed via `uv run fedcourts statpack-at` (`ca0c9e1a49e2`, digest `sha256:9da7dbfa464075bfc7fab6e6b641ec9060684cd53259a76380a32823adf6f653`) rather than the later committed `sal-v10` pack. Every single number `codex-baseline` cited—across the modern discretionary-cert table (`639` grants and `637` GVRs among `45,537` resolved petitions), the Ninth Circuit originating-court row (`5,615` resolved), the `sal-v8` `federal` band table across Terms 2017–2025, the terminal relist buckets (`10,204` / `2,532` / `495` / `483`), the CVSG table (`164` invited vs. `13,550` uninvited), and the cert-amicus `2+` bucket (`1,550` cases, `1,446` resolved)—matches build `ca0c9e1a49e2` to the digit.

Three analytical strengths stand out:
1. **Disciplined conditioning on the risk-set anchor:** Rather than mechanically stacking marginal amicus or circuit likelihood ratios onto the federal-petitioner prior, `codex-baseline` explicitly recognized that Solicitor General petitions already attract elevated amicus participation and explained why only *above-average* federal-petition signals (five distinct institutional/governor amicus filings, a coordinated `Vide` companion petition, a published Ninth Circuit invalidation of a completed federal land exchange, a panel dissent, and seven judges dissenting from denial of rehearing en banc) justified a net upward adjustment above the stamped segment base rate.
2. **Clean decomposition of legislative-ratification risk:** `codex-baseline` saw clearly that because a congressional ratification followed by an SG-requested *Munsingwear* vacatur (GVR) still resolves `actual_granted = 1` on the binary grant axis, the pending FY2027 NDAA proposal "reduces the probability of plenary argument more than it reduces the probability of any grant." That insight prevented `codex-baseline` from making the downward adjustment error that pulled the other candidates below the federal baseline.
3. **Balanced, source-verified treatment of the record:** It gave full weight to the Tribes' counterarguments (no square circuit split, contested reach beyond the ~72,000 Fort Hall acres, interlocutory posture, and three unreached district court FLPMA/NEPA holdings), distinguished party assertions from established facts with pinpoint citations across `petition.txt`, `brief-in-opposition.txt`, `cert-reply.txt`, and `decision-below.txt`, and candidly noted that its statutory-text web calls returned no readable text.

The only minor limitation is that, without retrieving the full April 21, 2026 en banc dissents or checking the July 2026 Senate cloture failure on S. 4784, `codex-baseline` assigned a somewhat generous `0.32` conditional weight to a legislative-mootness summary route and engaged slightly less deeply with the 1926 Act repeal argument than `gemini-baseline`.

## Predicted reasoning (`predicted_reasoning_quality`: `0.86`)

`codex-baseline`'s `predicted_reasoning.md` stated five concrete, cert-stage central claims, all five of which are testable on the staged record and all five of which were borne out:

1. **Certiorari grant (`borne-out`):** Committed with strong conviction (`79%`) that the Court would grant review of the federal petition notwithstanding the lack of a circuit split and the interlocutory posture.
2. **One to two further distributions (`borne-out`):** Committed with high conviction (`72%`) to at least one additional distribution, specifically forecasting "one or two further distributions" past the December 4 conference; the petition received exactly one additional distribution (December 7 for the December 11 conference) before the December 16 grant.
3. **No CVSG (`borne-out`):** Correctly assigned near-zero probability (`0.2%`) to a CVSG with the United States as petitioner (true, though non-discriminating).
4. **Scope of question taken and companion coordination (`borne-out`):** Correctly forecast that plenary review would take the federal statutory question substantially as presented—without adding a freestanding constitutional challenge or the unreached FLPMA-appraisal and NEPA issues—and would coordinate companion No. 26-109 with No. 26-96.
5. **Plenary review over summary disposition (`borne-out`):** Correctly favored plenary review (`68%`) over a summary or mootness-GVR disposition (`32%`).

High conviction on both the grant (`79%`) and the 1–2 relist trajectory (`72%`), with zero missed claims, earns `0.86`. It sits slightly below `0.90+` only because it hedged more heavily on the plenary-versus-summary split (`68%` vs. `32%`) and left companion handling at generic "coordinated" rather than committing specifically to joint grant and consolidation over a hold.

## Leakage and big-case notes

- **Leakage (`not_applicable`, `leakage_suspected = false`):** `retrieval_log.json` confirms a `forward` run on November 10, 2026 (`result_capture_coverage = 1.0`), more than five weeks before the December 16, 2026 grant order. All 30 logged calls were restricted to provisioned inputs, statpack/schema files, one precedent-citation corpus query (`605 U.S. 168` and `601 U.S. 42`), and four statutory-text web queries for 43 U.S.C. §§ 1702/1716 and FLPMA § 701(f), with no access to `data/qp-topics/`.
- **Big-case read (`0.58`):** Assessed independently at `0.58`—an above-average consolidated statutory public-lands and Indian-cession merits grant with meaningful Western land-management and industry stakes, below top-tier constitutional or nationwide structural disputes.
