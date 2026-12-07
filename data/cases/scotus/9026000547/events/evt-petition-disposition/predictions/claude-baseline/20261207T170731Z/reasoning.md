# Reasoning — Bean v. Florida, No. 26-547 (cert, distribution moment, forward)

**P(any grant) = 0.52, predicted route GVR.** This is far above the frozen anchor (`cert_anchor.rate` 0.052 for the `baseline` band; the no-amicus line is 0.027), and the whole departure rests on one fact.

## What drove it

- **The petition is a hold candidate for a granted case.** QP2 asks the Court to hold the petition for *Kian v. Florida*, No. 25-6623 (whether the Sixth and Fourteenth Amendments require a 12-person jury for a serious felony) and then GVR. I confirmed by web search that certiorari in *Kian* was granted on 15 June 2026 and that it is set for argument on 13 January 2027 — public information predating my snapshot. Petitioner was tried by a six-person Florida jury and his conviction is on direct review (Griffith).
- **The docket shows the Court engaging.** Florida waived (9 Nov), the petition was distributed for the 4 Dec conference (one distribution), and on 23 Nov a response was requested (due 23 Dec). So the petition will not be decided on the first conference; it will be redistributed after the response.
- **QP1 (juror concealment under McDonough) is a poor plenary vehicle.** The decision below is a per curiam affirmance without opinion from an intermediate Florida court, fact-bound on a trial-court finding about the juror's intent. I put a plenary grant on QP1 at about 1–2%.

## Arithmetic

- P(*Kian* overrules or limits *Williams v. Florida* so that six-person felony juries are unconstitutional) ≈ 0.75. With *Williams* squarely controlling and no split, the likeliest reason to grant after years of denials (over Justice Gorsuch's dissents) is to reconsider it; *Ramos* is the template. No argument has occurred, so this is a judgment, not a read of the bench.
- P(this petition is GVR'd | *Kian* wins) ≈ 0.70. The discount is for preservation: by the petition's own account the jury-size claim was not raised at trial nor in the initial appellate brief; the First DCA denied leave to file a supplemental brief in a one-line order. After *Ramos* the Court GVR'd held petitions broadly, including unpreserved claims (leaving procedural bars to the state courts), which is why this stays high; but the response request may be aimed at exactly this, and Florida's response may argue the claim was neither pressed nor passed upon.
- Small additions/subtractions: ~1–2% plenary grant on QP1; a few percent chance the Court denies outright after the response rather than holding. Net ≈ 0.52.

## Uncertainty and where to discount me

- The number is essentially a bet on *Kian*'s merits outcome times the Court's hold practice. If *Kian* affirms, this petition is denied almost certainly. A reader with a different *Kian* prior should rescale directly.
- I cannot tell why the response was requested (QP1 interest by a single Justice, or the preservation question on QP2).
- The 0.52/`gvr` label is near a coin flip; `granted=1` follows the number.
- `record/same-question.json` listed no matching petitions; I did not rely on it. The web search surfaced another Florida jury-size petition (No. 26-5990) in which Florida filed a brief in opposition, consistent with a queue of *Kian* holds; I read only the snippet.
- No brief in opposition exists yet; only the petition and its QP section were provisioned and read. Base rates: statpack sal-v10 band table and the frozen `cert_anchor`.
- No forecast of this case by anyone else surfaced.
