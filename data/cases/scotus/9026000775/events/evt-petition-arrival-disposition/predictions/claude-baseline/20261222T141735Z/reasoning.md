# Reasoning — Close v. City of Bellevue (No. 26-775), arrival moment

**P(grant) = 0.02; predicted disposition: denied.**

## What I read
- Snapshot `2026-12-22.json`: paid petition from the Eighth Circuit, filed Dec 17, 2026, docketed Dec 21; response due Jan 20, 2027. No distribution, no BIO, no amicus, no CVSG — the arrival state, as the moment defines it.
- `questions-presented.txt` and the front half of `petition.txt` (QPs, table of contents and authorities, statement). I did not read the argument section line by line; my characterisation of it rests on the headings and the authorities table.
- `decision-below.txt` (opening and due-process sections): published opinion by Judge Stras for a unanimous panel (Benton, Grasz, Stras) affirming a Rule 12 dismissal. It treats the substantive claim as "a police-officer permutation of DeShaney" and the procedural claim as controlled by Castle Rock. It matches the judgment the petition describes (June 24, 2026; 179 F.4th 1109).
- `lower-court-docket.txt`: en banc reading "not read"; the petition itself says rehearing en banc was denied July 20, 2026, with no dissent mentioned.
- `context.json`: band `baseline`, `cert_anchor.rate` 0.0518, amicus-line (`none` arm) 0.0269. `same-question.json`: empty list — no pending or granted petition on the same question, so no hold or companion signal.

## Anchor and adjustments
The caption is private v. municipality, so the class floor is `baseline`; the frozen anchor (reached rate, prior ten Terms) is about 5.2%. The no-amicus reference line is about 2.7%, a floor at arrival since briefs may still come. I go below the anchor, to 2%, for these reasons:

1. **No real split is claimed on the main question.** The petition's own heading for QP2 says the lower courts have "entrenched a categorical custody-only rule that only this Court can dislodge" — that is an argument that the circuits agree and are wrong, i.e. a request to revisit or extend DeShaney (1989) and work around Castle Rock (2005). The Court grants such requests rarely, and the present Court has shown no appetite for expanding substantive due process duties.
2. **QP1 is state-law-bound.** It asks whether the Eighth Circuit should have deferred to Iowa or certified the meaning of Iowa Code § 664A.6. Castle Rock itself declined to defer on a near-identical Colorado statute. Failure to certify is a discretionary, case-specific error claim.
3. **Posture.** Affirmance of a motion to dismiss plus denial of an untimely Rule 59(e) motion to amend — the amended allegations the petition leans on were never properly in the case, a vehicle problem respondents will press.
4. **Upward factors, modest.** Experienced Supreme Court counsel (Andrew Tutt, R. Stanton Jones), a published opinion, sympathetic and grave facts, and a footnote below questioning the state-created-danger doctrine, which some Justices have signalled interest in — but that doctrine is not what the QPs present. These keep me from going to 1%.

## Other claims
- `relist-increment` 0.97: the docket shows zero distributions; nearly every paid petition is distributed at least once, the residue being dismissal/withdrawal (e.g. settlement) before distribution.
- `cvsg-increment` 0.01: no federal interest in a municipal failure-to-protect suit.
- `summary-disposition-route` 0.20 (given a grant): no intervening decision to GVR on, and summary reversal of a faithful DeShaney/Castle Rock application is implausible; a grant here would most likely be plenary. The residual reflects that grants out of the baseline band are disproportionately GVRs in general.
- `dissent-from-denial` 0.03 (given denial): Justice Sotomayor or Justice Jackson could note something on domestic-violence non-enforcement, but writing is rare. `order-writers` is set consistently with that.

## Uncertainty and discounts
No BIO exists yet, so I have only the petitioner's side and the opinion below. I did not independently verify the cited circuit cases; my no-split reading is from the petition's own framing. Retrieval: statpack band table and one corpus query (uninformative, generic grants); no CourtListener or web lookups. I know nothing of this case's outcome.
