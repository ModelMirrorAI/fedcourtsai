# Reasoning — No. 26-633, Fox v. Smathers (cert before judgment, CA7)

**P(any grant) = 0.003.**

## What I read
- Snapshot `2027-01-01.json`: paid petition for certiorari *before judgment* filed Oct 13 2026, docketed Nov 13; response was due Dec 14; no waiver, no brief in opposition, no amicus, no call for a response; distributed Dec 30 for the Jan 15 2027 conference. One distribution, no CVSG.
- `petition.txt` (front matter, QP, jurisdiction and statement) and `questions-presented.txt`. I skimmed rather than read the 337-page appendix (truncated in staging). No BIO was staged because none was filed.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.052, amicus line (`none` arm) 0.027. `same-question.json`: empty list.

## Anchor and adjustments
The frozen anchor for a baseline-band paid petition is about 5.2% (reached rate), and the no-amicus arm is about 2.7%. The statpack's paid relist-0 terminal bucket is about 1.8% grant+GVR. I go far below all of these because this petition sits in the weakest tail of that population:

1. **Pro se petitioner**, in a fact-bound section 1983 action growing out of a Wisconsin custody/contempt dispute, dismissed under Rooker-Feldman by the district court (E.D. Wis.).
2. **Certiorari before judgment** (Rule 11) requires imperative public importance. Nothing here approaches that; the petition itself concedes the standard is demanding.
3. **Serious vehicle defect stated in the petition itself**: judgment entered July 15 2026, notice of appeal docketed Aug 17 (past the 30-day window), the Seventh Circuit flagged timeliness and suspended briefing, and the district court denied the Rule 4(a)(5) extension on Oct 9. The appeal is likely to be dismissed for want of jurisdiction, so the Rooker-Feldman question may never be reachable.
4. **No respondent engaged** and the Court did not call for a response before distributing — the petition is headed to conference on the petition alone, the ordinary path to a summary denial.
5. The petitioner's related petition, No. 26-418 (Fox v. Fox), shows in the corpus as denied Dec 7 2026 after a single distribution. That is a different judgment and not a forecast of this one, but it is consistent with how the Court treats this litigant's filings.

The Rooker-Feldman question (claim-by-claim analysis; the Seventh Circuit's fractured en banc decision in Gilbank) is a genuine doctrinal area, which is the only reason the number is not lower still. The petition cites a 2026 decision of this Court ("T.M. v. University of Maryland Medical System") that I did not verify; nothing in my forecast depends on what it held, since the vehicle problems are dispositive.

## Other claims
- `relist-increment` 0.02: the only realistic routes to another distribution are a rescheduling or a late request for a response; both are rare for pro se petitions of this kind.
- `cvsg-increment` 0.001: no federal interest.
- `summary-disposition-route` 0.6 (conditional on a grant): in the remote world where the Court acts favorably, a GVR-type order is more plausible than plenary review of a cert-before-judgment pro se case, but this is a guess over a near-empty conditional.
- `dissent-from-denial` 0.003; order-writers near zero for every Justice.

## Uncertainty / discounting
I did not read the decision below in full (it is in the truncated appendix) and made no CourtListener lookup; my read of the district court's ruling is from the petition's own description. Given the posture, I do not think any of that could move the number materially.
