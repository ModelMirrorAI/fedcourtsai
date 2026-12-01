# Reasoning for the numbers

**Distribution:** no-merits-decision 0.55, defendant 0.18, plaintiff 0.15, mixed 0.12. Headline P(plaintiff or mixed) = 0.27.

## What I read

- The snapshot docket (`2026-12-01.json`) in full as a listing, and the text of: the Ninth Circuit opinion vacating the preliminary injunction (entry 114), the joint status report (115), the pretrial preparation order (107), the hearing minutes (139), the first amended complaint's caption and opening (122), and the openings and tables of contents of the motion to dismiss (129), opposition (134) and reply (135). I did not read those three briefs end to end.
- Entry 142 (filed 30 November 2026) has no docket text and no document text in the snapshot. I retrieved it through the CourtListener MCP server and read its opening and its last seven pages. It is the order on the motion to dismiss the amended complaint: granted as to the federal CFAA claim insofar as it rests on the desktop Comet browser and on employee use, denied as to the CFAA claim resting on Comet for iOS, denied as to the CDAFA claim and the tortious-interference claim, and the discovery stay vacated. It does not decide this event: the case stays open and `date_terminated` is null. I used it as forward signal, and it was the single most important input.

## Why these numbers

- **Settlement and other no-merits endings (0.55).** Most civil cases end this way, and this is a two-party commercial dispute where a business arrangement can resolve the whole thing. I held it below the usual share because both sides have litigated hard for a year (an expedited appeal, contested stay and discovery motions), both are well funded, and each wants a rule for agentic browsing, not just an end to this suit. That raises the chance the case goes to a ruling.
- **Plaintiff or mixed (0.27).** The motion-to-dismiss order leaves Amazon three live claims. The CDAFA claim survived whole, on a definition of access that reaches causing a computer to be accessed, and the judge who granted the preliminary injunction has twice read the facts in Amazon's favor. If the case reaches judgment, I think Amazon wins something more often than not. I split the mass between `plaintiff` and `mixed` because a judgment after trial with the CFAA claim largely gone could be read either way.
- **Defendant (0.18).** The Ninth Circuit's reasoning that the user, not Perplexity, does the accessing is a strong base for summary judgment, and the opinion said the CDAFA claim was unlikely to succeed for the same reason. The iOS configuration is reported as disabled, which weakens injunctive relief on the one surviving federal theory. If the federal claim falls at summary judgment the court could also decline supplemental jurisdiction over the state claims, which I would expect to be recorded as a dismissal, and I have put that small chance under `defendant`.

## Where to discount me

- The final disposition is probably a year or more away; trial is set for September 2027 and an appeal-driven delay is plausible. Uncertainty is wide.
- I have no information on settlement talks. The ADR certifications (entries 100, 101) show nothing about them.
- How a judgment after a partly dismissed complaint is labelled (`plaintiff` versus `mixed`) is a classification call I cannot predict well; the headline sum is firmer than the split.
- The Ninth Circuit opinion and everything after mid-2026 is outside what I knew before reading this record, so I rely on the docket text for it.
- No base rate was used; none is offered for this moment.
