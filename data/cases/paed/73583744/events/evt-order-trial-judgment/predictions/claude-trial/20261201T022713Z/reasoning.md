# Reasoning for my numbers

## The event appears already decided in the provisioned snapshot

This is a `forward` cell, but the snapshot (2026-11-08) itself carries what reads as the final disposition: entry 6 (memorandum, 2026-08-07) and entry 7 (order, 2026-08-07) grant in forma pauperis status, dismiss the complaint with prejudice on § 1915 screening, and direct the clerk to close the case. Entry 9 (2026-09-09) is a notice of appeal, and `record/trial.json` lists a Third Circuit appeal docket. I have flagged this in `flags.json` (`data-quality`, `warning`). I read entries 6 and 7 in full before recognising them as the outcome, so I cannot un-see them; the evaluation should discount this cell accordingly.

## What I would have forecast from the pre-decision record alone

Setting the order aside and reasoning from entries 1–5 plus general law:

- The complaint (entry 1, text read in full) is a short pro se pleading asserting an ADA claim against a company whose product is delivered online, built on account-access loss, billing disputes and unanswered support requests. It seeks injunctive and declaratory relief. It pleads no physical location and no facts tying the conduct to disability.
- The Third Circuit requires a physical place (or nexus to one) for Title III. That is close to dispositive for a web-only service in this circuit.
- The plaintiff filed without paying the fee (entry 4), then moved for fee-waiver status (entry 5), which triggers mandatory screening by the court for failure to state a claim. Pro se screening dismissals are the modal ending for a complaint like this.
- The same judge has multiple other cases from this plaintiff, and would be expected to treat the same theory consistently.

So even blind to the order, P(judgment for plaintiff or mixed) is around 1–2%. I state 0.02: a self-represented plaintiff winning a final judgment on this complaint would need the dismissal avoided or reversed, an amended pleading on a different theory, and a win on it. The residual also covers how a resolver might label something unexpected.

## The split between `defendant` and `no-merits-decision`

Headline aside, the uncertain part is labelling. A with-prejudice dismissal for failure to state a claim is a merits adjudication in the defendant's favor, so I put most mass on `defendant` (0.72). I leave 0.26 on `no-merits-decision` because (a) a resolver could read a sua sponte screening dismissal, entered before the defendant appeared, as a closure without a merits judgment; and (b) on the pre-decision record alone, endings such as dismissal for failure to pay/prosecute, dismissal without prejudice, or voluntary dismissal were real possibilities. Blind to the order I would have put `no-merits-decision` somewhat higher (around 0.35–0.40); the stated numbers are a compromise I cannot fully separate from having read the order.

## What I read and did not read

- Read: complaint (entry 1), memorandum (entry 6), order (entry 7), and entry 8 (an order that bears a different case caption but lists this docket among cases for an address change). Entries 5, 9 and the appellate docketing notice have no text in the snapshot.
- No retrieval beyond the provisioned inputs; none was needed and I did not look at the appeal docket.
- No base rates used.

## Where to discount me

The headline number is contaminated by the already-entered order. It would have been nearly the same without it, but that is my own assertion.
