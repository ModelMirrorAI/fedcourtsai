# Reasoning — P(grant) 0.004

**Inputs read.** Snapshot `2026-12-10.json`, `context.json` (forward mode, band `baseline`, one distribution, no CVSG, 0 amicus briefs), `questions-presented.txt`, the opening of `petition.txt`, `decision-below.txt` and `lower-court-docket.txt`. I checked that the staged decision below (4th Cir. No. 25-2149, unpublished per curiam, June 23, 2026) is the judgment the petition describes; it is. I skimmed rather than read in full the petition body and the appendix. No BIO exists: all appearing respondents waived.

**Anchor.** `cert_anchor.rate` for the `baseline` band is 5.2%; the frozen amicus-line reference for the no-amicus arm is 2.7%. The statpack's paid-segment cuts put a never-relisted petition at about 1.8% grant-or-GVR (n = 10,328 resolved) and a zero-amicus petition at 3.7% (n = 11,215 resolved).

**Adjustments, all downward.**
- The petitioner is pro se (paid, professionally printed, but self-represented). Paid pro se petitions are granted at a small fraction of the band rate.
- Every respondent that appeared waived response, and the Court has not called for one. The Court virtually never grants without a response, so a grant would first require a call for response, of which there is no sign a week after distribution.
- The decision below is a three-page unpublished per curiam dismissing an appeal for want of a final order — the order dismissed some defendants and compelled arbitration/stayed claims as to the employer, with no Rule 54(b) certification. That is an orthodox application of § 1291, Rule 54(b) and 9 U.S.C. § 16(b); QP 1 is fact-bound (it turns on the procedural history of a prior state-court action) and asserts no developed circuit split. QP 2 was not reached below. The case is also interlocutory: the petitioner can appeal after final judgment.
- `same-question.json` lists no similar pending or granted petition, so there is no hold candidate. I know of no pending case that would prompt a GVR.

Net: well under the never-relisted rate; I put it at 0.4%, with the residual being an unforeseen GVR.

**Other claims.** Relist-increment 0.02: a further distribution would require a call for response or a reschedule, both rare for a waived pro se petition. CVSG 0.001. Summary route given a grant 0.6: any grant here would most plausibly be a GVR, but the conditional is nearly unobservable. Dissent from denial 0.003, with per-Justice order-writer probabilities summing to roughly that.

**Retrieval.** One generic corpus query (denied SCOTUS priors) that added nothing case-specific; the statpack cuts did the work. No CourtListener or web lookups — the record left no question a lookup would change. I did not read Geneva Enterprises v. Chavez, the Fourth Circuit precedent cited below; my view that the dismissal is orthodox rests on the statutory text and the opinion's own description.

**Where to discount me.** I did not read the full petition, so a split I have not seen argued could exist; given the posture, I doubt it would matter.
