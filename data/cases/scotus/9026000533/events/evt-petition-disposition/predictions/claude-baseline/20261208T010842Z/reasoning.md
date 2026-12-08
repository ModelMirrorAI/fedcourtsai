# Reasoning — scotus/9026000533 (No. 26-533), evt-petition-disposition

**P(grant) = 0.004; predicted disposition: denied.**

## What I read
- Snapshot `2026-12-08.json`: paid petition filed Oct 9, 2026, docketed Oct 21; all New Jersey respondents waived response Nov 9; distributed Dec 2 for the Jan 8, 2027 conference. No response requested, no amici, no CVSG. Forward mode, no cutoff.
- `questions-presented.txt`, `petition.txt` (structure, reasons for granting, the T.M. passage), and `appendix.txt` (the Third Circuit's opinion). No BIO exists (waiver). `same-question.json` lists no matching petitions.
- `context.json`: band `baseline`, `distribution_count` 1, `cert_anchor.rate` 0.0519, `cert_amicus_line.rate` 0.0269 (arm `none`, n=10,350 resolved).

## Anchor and adjustment
The band anchor is 5.2% (reached-rate for `baseline`), and the no-amicus line 2.7%. The statpack's relist-0 bucket of the paid scored segment shows granted 1.3% + GVR 0.5% (n=10,328 resolved). I go far below all of these because every case-specific feature points to the bottom of that population:

- **Self-represented petitioner.** The petitioner is counsel for themself and, as executor, for an estate. Paid pro se petitions are granted far more rarely than the paid segment as a whole.
- **Response waived, and the Court has not called for one.** The Court essentially never grants without a response; with distribution already made on the waiver, no Justice asked for one before distribution.
- **Decision below is a non-precedential per curiam**, submitted without argument, affirming a Rooker-Feldman dismissal of a complaint that by its own terms asked the federal court to review errors of named state judges. The Third Circuit applied its standard four-part Great Western test.
- **No split is claimed.** The questions are case-specific error correction (whether one plaintiff capacity was "separately adjudicated", whether the complaint pleaded an independent injury). The petition asks only for a "narrow GVR", not plenary review.
- **No GVR hook.** The petition cites T.M. v. University of Maryland Medical System Corp., 146 S. Ct. 1739 (2026), but only to distinguish it; it does not argue that an intervening decision changed the law after the Third Circuit ruled. I did not independently check T.M.'s decision date against the June 11, 2026 judgment; the petition's own framing is what I rest on.

The residual 0.4% covers things I cannot see: an unexpected call for a response followed by a GVR, or a hold for some pending Rooker-Feldman case I am unaware of (`same-question.json` shows none).

## Other claims
- `relist-increment` 0.02: a further distribution would require a call for response or a reschedule; both are rare on a waived pro se petition.
- `cvsg-increment` 0.001.
- `summary-disposition-route` 0.8 conditional on grant: the only plausible grant is a GVR.
- `dissent-from-denial` 0.003 and `order-writers` near zero per Justice: nothing here attracts a writing.
- `big_case_score` 0.03: stakes are confined to the parties.

## Where to discount me
I skimmed rather than fully read the petition body, and read only the opening of the Third Circuit opinion. I did not read T.M. itself. The corpus query I ran returned generic recent GVRs and did not inform the number.
