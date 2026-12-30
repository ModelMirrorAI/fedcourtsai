# Reasoning — No. 26-799, Virgin Grand Estates #60 Villa Ass'n v. Certain Underwriters at Lloyd's

**P(grant) = 0.01.**

## What I read
- Snapshot `2026-12-30.json`: paid petition filed Dec 15 2026, docketed Dec 29; response due Jan 28 2027. No distribution, no response, no amicus, no CVSG — the arrival moment's defined state, not a gap.
- `questions-presented.txt`, `petition.txt` (QP and framing), the opening of `decision-below.txt`, `lower-court-docket.txt`. I did not read the appendix beyond what the decision below covers.
- The decision below matches the petition: CA3 No. 25-1804, Aug 18 2026, nonprecedential opinion (Chung, J., with Krause and Smith), affirming dismissal and denial of leave to amend as futile in a Virgin Islands insurance-coverage suit.

## Anchor
- `context.json` band `baseline` (sal-v10), mode forward, private caption class. `cert_anchor.rate` = 0.052 — the baseline band's reached rate pooled over the prior ten Terms (statpack per-Term figures 4.3–6.0%). The `cert_amicus_line` none-arm rate is 0.027.
- That anchor is the rate for every paid private petition at arrival, including the ones that go on to draw relists, amici and CVSGs.

## Adjustment (down, substantially)
- The question presented is error correction in pleading-standard clothing: whether the panel wrongly found an "obvious alternative explanation" (Twombly/Iqbal) for a non-renewal on this complaint's facts. The QP itself is preceded by a paragraph of case-specific facts.
- The opinion below is nonprecedential and says it writes only for the parties; it creates no circuit law and no real split is plausible on its face.
- Private parties, small-firm counsel, no amici, an underlying dispute governed by Virgin Islands insurance law. Nothing suggests a hold for a pending case or a GVR vehicle.
- Respondents will likely waive; the Court rarely requests a response on a petition like this.

These features put the petition in the bottom of the baseline class, so I go well below both the 5.2% anchor and the 2.7% no-amicus line, to about 1%. I do not go lower because residual uncertainty (a GVR on some intervening pleading decision, an unexpected relist) is not zero.

## Other claims
- `relist-increment` 0.97: from zero distributions, any conference distribution counts; only a withdrawal/dismissal before distribution avoids it.
- `cvsg-increment` 0.003: no federal interest.
- `summary-disposition-route` 0.4 conditional on a grant: if anything happened here it would as likely be a GVR/summary action as plenary review.
- `dissent-from-denial` 0.005; order-writers correspondingly tiny.

## Discount
I did not read the petition's split argument in full detail or verify any cited cases; no CourtListener lookup was made. Confidence in a denial rests on posture, not on a deep merits review.
