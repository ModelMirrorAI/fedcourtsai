# Reasoning — scotus/9026000763 (No. 26-763), Fornesa v. Enterprise Financial Group

**P(grant) = 0.003.**

## What I read
- Snapshot `2027-01-02.json`: paid petition filed Dec 14 2026 by self-represented petitioners; respondents (represented by counsel) **waived** their right to respond on Dec 28; distributed once (Dec 30) for the Jan 15 2027 conference. No response requested, no amicus, no CVSG, no relist.
- `questions-presented.txt` / `petition.txt` (15 pages, not truncated): two questions about whether the Fifth Circuit gave "meaningful consideration" to the movants' reply and to "record integrity" arguments when it denied motions to recall the mandate and reinstate the appeal (Nov 4 2026) before the FRAP 27(a)(4) reply period ran. The petition cites two cases in total and alleges no circuit conflict.
- `decision-below.txt`: a two-page unpublished, summary-calendar per curiam (Graves, Ho, Wilson) affirming dismissal for want of complete diversity and no federal claim, and finding no abuse of discretion in denying leave to amend. It matches the judgment the petition describes (No. 25-20171, Aug 14 2026). `lower-court-docket.txt` records no en banc entries.
- `context.json`: band `baseline`, distribution_count 1, cert_anchor rate 0.0518, amicus-line `none` arm 0.0269.

## Anchor and adjustment
The frozen band anchor (reached rate, baseline band, prior ten Terms) is about 5.2%; the no-amicus reference line is about 2.7%. Those pools include every paid petition that starts in the baseline band, including ones that later draw a called-for response, relists or amici. This petition sits at the very bottom of that population, so I go far below the anchor:

- **Waiver with no response requested before distribution.** The Court essentially never grants plenary review without first calling for a response; the petition went to conference on the waiver, which is the ordinary path to a denial.
- **Pro se, no split, fact-bound.** The questions ask for error correction of a discretionary, unexplained order on a post-mandate motion. No conflict of authority is asserted, and the underlying judgment is an unpublished, routine diversity-jurisdiction ruling.
- **Vehicle.** The questions target the Nov 4 order on the mandate motions rather than the Aug 14 judgment, while timeliness is computed from the rehearing denial of that judgment; nothing in the underlying jurisdictional holding is challenged as such.
- The statpack's terminal baseline rate (around 1–2% grant family per Term for petitions that end in the baseline band) is the closer comparator, and within it a pro se petition on waiver with no split is well below the mean.

I leave a small residual (0.3%) for the unforeseeable — mostly a GVR-type disposition, which is why the conditional `summary-disposition-route` is above one half: if anything were granted here it would far more likely be a cert-order disposition than plenary argument.

## Other claims
- `relist-increment` 0.012: a further distribution would require the Court to call for a response or relist; waived pro se petitions of this kind are nearly always denied at the first conference.
- `cvsg-increment` 0.001: no federal interest.
- `dissent-from-denial` 0.003 and `order-writers` (each Justice ≤ 0.0015): nothing here invites a separate writing.

## Uncertainty / where to discount
I did not read the appendix in full beyond its opening; I relied on the petition, QPs and the decision below. No CourtListener lookup was needed: the petition asserts no split and leans on no precedent whose reading would move the number. One corpus query was run for priors; it returned generic recent denials and did not move the estimate.
