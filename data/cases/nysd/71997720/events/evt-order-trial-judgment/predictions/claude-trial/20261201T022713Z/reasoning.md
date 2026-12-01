# Reasoning for my numbers

**Distribution:** no-merits-decision 0.66, defendant 0.14, plaintiff 0.10, mixed 0.10. Headline P(plaintiff or mixed) = 0.20; call = 0.

## What I read
- The provisioned snapshot (2026-11-28): the full docket listing, the scheduling order (Dkt. 66), the count headings of the First Amended Complaint (Dkt. 44), and the docket text of the motion-to-dismiss briefing (Dkt. 57–59, 68) and the supplemental-authority notices. I did not read the briefs in full; this event is the final disposition and does not turn on their detail.
- Entries 95–104 (Nov. 20–25, 2026) have empty descriptions in the snapshot. Their document labels (sealing motions, letters, a proposed stipulation and order, an order) read as the continuing discovery dispute and a stipulated protocol, not a dismissal; the docket shows no termination date. One MCP call to check their text returned empty descriptions too. I treat the case as open and pending.

## Why these numbers
- The case is about a year old, in early fact discovery, with summary judgment not scheduled until late 2027. Nothing has been decided on the merits. The pending motion to dismiss leaves Count I untouched, so a defendant win at the pleading stage is not on the table.
- Most civil cases, and most copyright cases between commercial parties, end by settlement or stipulated dismissal. AI/publisher disputes have a ready-made settlement form: a licence. The defendant runs a publisher revenue-share programme and the plaintiff has licensed content to other AI companies. That pushes mass onto `no-merits-decision`.
- Against that: this plaintiff has shown in its litigation against other AI developers that it will litigate for years rather than settle quickly, and it has institutional reasons to want precedent. The defendant is also defending several parallel publisher suits (the related Tribune case before the same judge, and a Dow Jones case before another), which makes a one-off settlement harder and a merits ruling on fair use more likely than in an ordinary case. So I hold merits outcomes at a combined 0.34, well above a generic civil base rate.
- Within merits outcomes I split roughly evenly. The verbatim/near-verbatim output theory in a retrieval-based product is a comparatively strong infringement claim, which favours the plaintiff or a mixed result; but the trademark counts are weak, fair use is unsettled, and a defendant can win outright on summary judgment or at trial. A multi-count, multi-plaintiff case that reaches judgment often yields a split, hence real weight on `mixed`.
- A consent judgment or settlement with an agreed injunction counts as `no-merits-decision` under the contract, which further favours that label.

## Where to discount me
- The horizon is long (likely 2028 or later); the legal landscape on AI fair use will move, possibly through Second Circuit or Supreme Court rulings, and I cannot foresee which way.
- I have no visibility into settlement talks; several recent entries are sealed or textless.
- No base rate was used beyond general knowledge that most civil cases settle.
