# Reasoning — No. 26-523, Doe (Washington) v. Wal-Mart Associates

**P(grant) = 0.004.**

## What I read
- Snapshot `2026-12-06.json`: paid petition from the California Court of Appeal, Second District (B323435); judgment April 22, 2026, California Supreme Court review denied July 8, 2026. Petition filed Oct 6; Wal-Mart **waived its right to respond** on Oct 26; distributed Dec 2 for the January 8, 2027 conference. No call for a response, no amici, no CVSG, no relist.
- `questions-presented.txt` and `petition.txt` (skimmed the structure and the statement). The appendix was provisioned but truncated; I did not rely on it beyond the petition's own description of the decision below as **unpublished**.
- `context.json`: band `baseline`, one distribution, `cert_anchor.rate` 0.052, `cert_amicus_line` (no-amicus arm) 0.027. `same-question.json` lists no similar petitions.

## Anchor and adjustments
The frozen anchor for the baseline band on a reached basis is about 5.2%; the no-amicus arm line is about 2.7%. The statpack's terminal baseline row (n=11,530) reads denied 97.3%, granted 0.8%, GVR 0.6%. I go well below all of these because this petition sits at the weak end of the band:

1. **Waiver with no call for a response.** The Court almost never grants without a response on file. The petition went to conference on the waiver, which means no Justice had asked for a response as of distribution. A request could still come before Jan 8, but none is on the record.
2. **Factbound, state-law-rooted questions.** Both QPs ask the Court to constitutionalize ordinary claims of instructional and evidentiary error in a California FEHA jury trial (cumulative-effect due process in a civil trial; a special verdict said to be narrower than state law). QP2 is in substance a state-law-error claim; the petition itself spends a section arguing it is not.
3. **No real split.** The petition points to "acknowledged disagreement" over aggregate civil review but builds mostly on Chambers, Bell, Logan and Oberg by analogy rather than on a square conflict among courts of last resort.
4. **Unpublished intermediate state appellate opinion**, review denied by the state supreme court without opinion; no amici; small-firm counsel without a Supreme Court practice.
5. No intervening decision that would support a GVR.

The residual 0.4% covers things I cannot see: a hold for some pending case I have not identified, or a late call for response.

## Other claims
- `relist-increment` 0.03: a further distribution would mostly come from a call for response (which forces redistribution) or a rescheduling; both are rare for a waived, factbound petition.
- `cvsg-increment` 0.002: no federal interest.
- `summary-disposition-route` 0.35 (conditional on grant): if anything happened here it would be about as likely to be a GVR as plenary review; near the prior-Term share of grants, with little case-specific information.
- `dissent-from-denial` 0.004 and the `order-writers` numbers are consistent with it: nothing here draws a separate writing.

## Where to discount me
I skimmed rather than fully read the 53-page petition and did not read the truncated appendix. I did no outside research on the asserted split. The corpus query returned generic recent denials, not useful comparators; MCP was not used.
