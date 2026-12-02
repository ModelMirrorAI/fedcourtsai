# Reasoning for my numbers

**P(relief granted in whole or part | decided) = 0.015; call: denied.**

## What I read
- Snapshot `2026-12-01.json`: application 26A762 (capital case) for a stay of execution pending appeal, submitted to Justice Thomas on 1 Dec 2026; Florida's response filed the same day. No call for a response, no referral yet, no amici (matches `context.json`: `response_requested: false`, `referred_to_court: false`, `amicus_briefs: 0`).
- `application.txt` (truncated at the cap; I read the application body, not the appendix): execution set for 6:00 p.m. on 1 Dec 2026. Applicant seeks a stay pending his Eleventh Circuit appeal from the S.D. Fla. order dismissing/denying a Rule 60(b)(6) motion and denying a stay under 28 U.S.C. § 2251(a)(3). Theory: his only litigating federal habeas lawyer simultaneously represented a codefendant with an adverse account (and had been his state collateral counsel), and replacement counsel appointed in 2013 never acted, so he never had conflict-free habeas review (Gonzalez v. Crosby, Christeson, Maples, Buck v. Davis).
- `application-response.txt` (complete): Florida argues dilatoriness (60(b) motion filed four days before the execution, on facts known since 2013), that the motion is a disguised successive petition, no COA issued, and the district court and Eleventh Circuit both denied stays. It also notes this is the applicant's second stay application here (26A753 / 26-6246 pending from the Florida Supreme Court).

## Base rates
- Statpack interim section, "Substantive applications by applicant class" (the pool an OT2026 application is scored against, finer reading, 10 prior Terms): whole pool **11.7% (156/1337)**. That is the yardstick, but the relevant cell is **private applicant × capital: 3.5% (10/288)**. I leaned on the cell, not the margin; it moved me from ~12% to low single digits.
- I adjust further down from 3.5%: that cell spans ten Terms and includes the handful of religious-adviser and similar grants; day-of-execution stay applications from Florida warrants on habeas/Rule 60(b) grounds have been denied essentially uniformly in recent Terms (my general knowledge, not a committed figure). Both lower courts refused a stay, no COA exists, the claim is 13 years stale on the State's account, and the Court's last-minute-stay doctrine (Bucklew, Hill, Gomez) cuts hard against it.
- What keeps it above ~0.5%: the abandonment narrative has real equitable pull (court-appointed replacement counsel who never appeared; § 2251(a)(3) expressly contemplates a stay on appointment of counsel), and the district court's alleged misstatement that divided loyalty was not alleged. That is a plausible dissent hook more than a five-vote stay.

## Other claims
- `referral-increment` 0.96: capital stay applications are almost always referred to the full Court; the residual is a Circuit-Justice-alone denial or a mootness/odd disposition.
- `response-requested-increment` 0.01: a response is already on file uninvited.
- `amicus-increment` 0.01: hours remain.
- `order-writers`: small numbers; Sotomayor and Jackson highest since they occasionally write or note dissents on execution-night denials.

## Retrieval and caveats
- One corpus lookup of the companion 26A753 (pending, response filed 30 Nov, not referred, no disposition) and no web or CourtListener retrieval. I did not look at the live docket for this case. The run time is close to the scheduled execution hour, so the order may already exist; I did not seek it.
- The application appendix (lower-court orders) was cut by the cap and I did not read it; my read of the district court's reasoning comes from the parties' characterisations.
