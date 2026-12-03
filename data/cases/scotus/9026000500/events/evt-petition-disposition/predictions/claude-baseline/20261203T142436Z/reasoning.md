# Reasoning — scotus/9026000500 (No. 26-500), evt-petition-disposition

**P(grant) = 0.007; predicted disposition: denied.**

## What I read
- Snapshot `record/snapshots/2026-12-03.json`: paid petition filed Oct 6, 2026; all respondents waived response Nov 16; distributed Nov 24 for the Conference of Dec 11, 2026. One distribution, no relist, no CVSG, no amicus, no call for a response.
- `questions-presented.txt`, `petition.txt` (through the introduction, statement and the reasons-for-granting headings), `decision-below.txt` (the Fourth Circuit's 7-page unpublished opinion, Harris, J., joined by Diaz, C.J., and Benjamin, J., which matches the judgment the petition describes: No. 25-2088, June 9, 2026), and `lower-court-docket.txt` (rehearing en banc denied July 8, 2026; no dissent readable). I only skimmed `appendix.txt`'s existence; I did not rely on it beyond the opinion below.
- `same-question.json`: empty list — no pending or granted petition on a similar question, so no hold theory.
- No brief in opposition exists (waiver), so there is nothing to weigh the petition against.

## Anchor
- `context.json`: band `baseline`, `cert_anchor.rate` 0.0518 (sal-v10, 10-Term lookback). The `cert_amicus_line` for the `none` arm is 0.0269 (n=10,350 resolved).
- The committed `metrics/statpack.md` band table is headed sal-v9 while my context is sal-v10 (flagged). The fallback the prompt prescribes — the private caption class's floor, `baseline`'s bracketed reached rate — is the same ~5% figure over 2017–2025, so the mismatch does not change the anchor.
- Statpack cuts: relist bucket 0 resolves granted 1.3% / GVR 0.5% (n=10,328); CA4 petitions overall granted 1.3% / GVR 1.5% (n=3,287).

## Why far below the anchor
The baseline "reached" rate pools every paid petition that starts in the band, including those that later draw a response request, relists, amici or a CVSG. This petition has features that put it at the bottom of that pool:
1. **Unpublished, non-precedential opinion below**, seven pages, unanimous, describing the district court rulings as thorough and finding "no errors".
2. **No circuit split asserted.** The reasons for granting are (A) the Fourth Circuit imposed a heightened burden, (B) the opinion is "out of step" with Title VII's purposes and a "national consensus", (C) the issue recurs. The cases cited are mostly Fourth Circuit cases; the petition argues misapplication of settled law (the knew-or-should-have-known standard), i.e. error correction on a summary-judgment record.
3. **Fact-bound QP**, framed around this record (alternative school, disciplinary referrals, reporting channels).
4. **Response waived and no Justice has yet called for one**; the petition went to conference on the waiver. Petitions decided on a waiver without a call for response are denied almost without exception.
5. No amicus support, no SG interest, no specialist Supreme Court counsel.

Counterweights I considered: the facts are sympathetic (the deposition testimony quoted about slurs is striking), and the Court has recently been willing to correct Title VII standards it thinks lower courts have encrusted (the petition cites Ames). That leaves a small tail for a call for response followed by a summary vacatur, which is where almost all of my 0.7% sits.

## Other claims
- `relist-increment` 0.04: essentially the chance a Justice calls for a response (which would force a later redistribution) plus a small chance of a reschedule.
- `cvsg-increment` 0.003: private-party Title VII fact dispute; the statpack shows CVSGs on ~1.3% of the paid segment and this is not that kind of case.
- `summary-disposition-route` 0.5 (conditional on grant): an error-correction petition from an unpublished opinion, if it succeeded, would as plausibly end in a summary vacatur/GVR as in argument. Weakly held.
- `dissent-from-denial` 0.01 and `order-writers`: small numbers throughout; slightly higher for Justices who more often write on employment-discrimination or summary-judgment denials. Weakly held.

## Retrieval and limits
Two `fedcourts query` calls returned generic recent granted/denied rows, not informative for this case; I leaned on the statpack and the provisioned documents. I did not use the CourtListener MCP server or the web. I have no knowledge of this case's outcome. Discount me on the exact tail size: the difference between 0.5% and 1.5% here is judgement, not data.
