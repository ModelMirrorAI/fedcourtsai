# Reasoning — 26A808, Huffman v. Straley (stay application, arrival moment)

**P(relief granted in whole or in part | not mooted) = 0.01.**

## What the record shows
- Snapshot `2026-12-01.json` holds one entry: the application for a stay, submitted to Justice Kagan on 30 Nov 2026. No response requested, no referral, no amicus entries (context: all zero/false).
- `application.txt` (32 pages, OCR-derived; I rely on it for the argument only, not for any figure). The applicant is self-represented. She asks the Court to stay and "rewind" King County (Washington) Superior Court parenting-plan orders, to halt enforcement of Washington and North Carolina orders and a 3 Dec 2026 North Carolina proceeding, to return her child to her care, to order the father to pay support arrears and litigation costs, and to direct that her contempt motions be heard. The order below is the Washington Supreme Court's 4 Nov 2026 denial of a motion to modify a commissioner's ruling that dismissed her mandamus petition and denied a stay. The legal theory is a state-created-danger / access-to-courts reading of the Fourteenth Amendment around *DeShaney*.

## Anchor and adjustment
- Scored anchor: the statpack interim section's finer pool for an OT2026 application, 156/1337 = 11.7% over the ten prior application-Terms (the bottom-right cell of the applicant-class table; pool clears the floor of 50).
- Applicant-class context: `private`, not capital: 63/906 = 7.0%. The caption rule reads this applicant as private, and I agree. I leaned on this cell, not the margin.
- I go far below that cell because the private-unmarked cell mixes counselled, institutionally significant applications with pro se ones, and this one has every feature of the near-zero subgroup: self-represented; a domestic-relations custody dispute, which the Court almost never touches on an emergency basis; relief that mostly is not a stay at all (money awards, custody transfer, orders reaching a North Carolina court not party to the judgment below); a judgment below that is a discretionary denial of mandamus with no federal question squarely decided; no circuit or state-court split shown; and a real prospect that four Justices would vote for certiorari is absent. The 3 Dec date the application named for administrative relief has already passed relative to the run date without anything in my record showing action, though my baseline stops at the submission entry so I draw nothing from that.
- I keep 1% rather than lower only for model humility and the rare odd partial order.

## Ladder claims
- Response requested: 0.02. A single Justice denying outright without a response is the ordinary path for this kind of filing.
- Referral: 0.30. The route to a referral here is not the Circuit Justice referring it on her own but the applicant renewing to a second Justice after denial, which is then customarily referred to the Court and denied. This applicant is persistent (she describes an earlier version filed in October and a state docket of 950+ entries), which raises the chance of a renewal; many pro se applicants still do not renew, and the Clerk must accept the refiling. The pack's 884 "referred" of 1,632 substantive is terminal and includes capital and high-profile cases, so I treat it as shape only.
- Amicus: 0.01.
- Order writers: effectively nil for every Justice.

## Retrieval and limits
- One corpus query (`fedcourts query --court scotus --disposition denied`) returned generic cert denials, not informative for this application; it did not move the number. No CourtListener or web lookups. I did not fetch the live docket.
- Where to discount me: the referral number is judgment, with no conditioned table behind it.
