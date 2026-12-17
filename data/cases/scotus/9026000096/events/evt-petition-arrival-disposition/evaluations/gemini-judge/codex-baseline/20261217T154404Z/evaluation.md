# Evaluation — `codex-baseline` (`scotus/9026000096`, `evt-petition-arrival-disposition`)

## Outcome and quantitative summary

On December 16, 2026, following initial distribution for the December 4 conference and one relist for the December 11 conference (`distribution_count: 2`, `cvsg_date: null`), the Supreme Court granted plenary certiorari (`actual_disposition: "granted"`, `actual_granted: 1`, `disposition_route: "plenary"`), consolidating No. 26-96 with companion petition No. 26-109 (*J.R. Simplot Co. v. Shoshone-Bannock Tribes*) for one hour of oral argument.

`codex-baseline` predicted `granted` with `probability: 0.72`, earning `correct = 1` and `brier_score = 0.0784`, edging slightly ahead of the stamped segment base rate on this `federal` arrival cell.

## Reasoning quality (`reasoning_quality = 0.90`)

Base-rate usage was verified against historical statpack build `ab6fb84c09a6` (`sha256:f8abdb31530370551ced5a16ef3db2ecf512b450e040799d9ec5d03b7b9f48c4`), reconstructed via `uv run fedcourts statpack-at` rather than the current committed statpack. Against `ab6fb84c09a6`, `codex-baseline`'s exact counts and percentages for both the unconditional weakest-band arrival pool and the `sal-v3` `federal` risk-set pool strictly prior to OT2026 reproduced cleanly, and `codex-baseline` cogently explained why the Ninth Circuit all-petitioner marginal mixes fee and petitioner classes and must not displace `federal` conditioning.

Substantively, `codex-baseline` conducted the deepest reading of `petition.txt` among the candidates — even checking that the file's appendix truncation fell after the petition's conclusion. It identified every key pro-grant signal (Solicitor General petition, divided panel, seven judges dissenting from denial of rehearing en banc, focused statutory-interaction question, 35 similar statutes covering over four million federal acres, and the structural difficulty of generating a circuit split when affected public lands are concentrated in the Ninth Circuit) while also spotting the sharpest vehicle counter-arguments in the record: not only the lack of a square split and the interlocutory posture with remedy unresolved, but also the district court's unaddressed alternative FLPMA valuation and NEPA holdings. Its secondary claim explanations (`relist-increment: 0.995` from zero distributions, `cvsg-increment: 0.001`, `summary-disposition-route: 0.10`, `dissent-from-denial: 0.04`) were disciplined and internally coherent. The slight deduction relative to top-tier calibration reflects two small points: treating an affirmative SG petition backed by seven en banc dissenters and four million acres at stake as nearly a wash against the `federal` band average was mildly conservative, and `reasoning.md` overlooked the companion Simplot petition (`Vide` No. 26-109) visible on the arrival docket snapshot.

## Predicted reasoning (`predicted_reasoning_quality = 0.80`)

`predicted_reasoning.md` committed to four central cert-stage claims plus one conditional merits forecast:

1. **At least one distribution after the response, with a single follow-up relist after first conference more likely than a long relist series** — *borne out* (`distribution_count: 2`: initial distribution for the Dec 4 conference and exactly one relist for the Dec 11 conference).
2. **No CVSG** because the United States is already the petitioner — *borne out* (`cvsg_date: null`).
3. **Plenary grant rather than GVR or summary reversal** — *borne out* (`actual_disposition: "granted"`, `disposition_route: "plenary"`).
4. **Single statutory question taken substantially as written** — *borne out* (unmodified grant order on Dec 16, 2026).
5. **Conditional on grant, rejection of the Ninth Circuit's implied limitation on FLPMA while leaving unresolved FLPMA, NEPA, and remedial issues for further proceedings** — *unresolved* at the cert-disposition stage.

Every cert-stage central claim held up, including the precise call of a single follow-up relist rather than an extended relist chain. The document lands at `0.80` — solidly above `0.75` — while sitting below the very top of the scale because its phrasing is somewhat hedged ("If the Court is moving toward review...", "The likeliest disposition is...", "would probably take") and it omits concrete docket timing and the companion No. 26-109 grant and consolidation.

## Leakage check

`retrieval_log.json` confirms a `forward` run on `2026-08-16` with `result_capture_coverage: 1.0`, four months prior to the `2026-12-16` cert grant. All tool calls read only provisioned arrival artifacts and `metrics/statpack.md` (`retrieval.md` also mentions `metrics/statpack.json`, though only `metrics/statpack.md` appears in the captured calls), with zero corpus, CourtListener, or web queries (`leakage_suspected: false`, `influenced_prediction: "not_applicable"`).
