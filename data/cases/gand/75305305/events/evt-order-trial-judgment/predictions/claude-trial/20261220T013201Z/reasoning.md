# Reasoning for the numbers

**Distribution:** plaintiff 0.01, mixed 0.04, defendant 0.36, no-merits-decision 0.59. Headline P(plaintiff or mixed) = 0.05.

## What I read
- The snapshot (2026-12-20): a docket three weeks old (filed 2026-12-01), 38 entries, all of them opening paperwork — summonses, returns of service, appearances, pro hac vice applications, disclosure statements, one unlabelled order (entry 22). Entries 13 onward carry no description text and no document text; I inferred their nature from the document type labels only.
- The complaint (entry 1, 172 pages, text available) — I skimmed the introduction, class definitions and the thirteen claim headings, not every paragraph. It is a putative nationwide class action against Delta and two pricing-technology vendors alleging that Delta feeds tracking-derived consumer profiles into AI pricing models. Counts: federal Wiretap Act (Delta only), intrusion upon seclusion, California constitutional privacy, CIPA §§ 631 and 632, CDAFA, Pennsylvania and Florida wiretap statutes, breach of contract (Delta's fare and privacy undertakings), promissory estoppel, unjust enrichment, NY GBL § 349, and the Georgia computer-crimes statute.
- No response to the complaint exists yet, so there are no briefs to read. `record/trial.json` lists no related dockets.
- I made no retrieval calls; the forecast rests on the complaint, the docket, and general knowledge of this kind of litigation.

## Why these numbers
- **Plaintiff / mixed (0.05).** Consumer privacy class actions almost never reach a litigated final judgment for the class. The residual mass covers an unusual path (summary judgment or trial on the contract claim) and classification noise — e.g. a final judgment that enters partial relief, or a consent-type judgment being read as "mixed".
- **Defendant (0.36).** The defendants have strong threshold defenses: Airline Deregulation Act preemption (the complaint anticipates it, disclaiming any request to review fares and framing the fare promise as contract only), the party exception to the Wiretap Act, the Eleventh Circuit's demanding standing and privacy-tort standards, and personal jurisdiction for the vendors. A complete Rule 12 dismissal with prejudice, or a later summary judgment, followed by a judgment for the defendants is a realistic ending. I kept it below one half because the contract count based on Delta's own published promises fits the recognized exception to preemption, and a complaint this long, drafted by experienced class counsel with plaintiffs from several states, usually keeps something alive; once something survives, cases of this kind end by agreement.
- **No merits decision (0.59).** Settlement (individual or class), voluntary dismissal after an adverse partial ruling, or a stipulated dismissal. It also absorbs procedural exits such as transfer or consolidation into another proceeding if similar suits are filed elsewhere, and a dismissal for lack of standing or jurisdiction, which is not a merits ruling though a resolver might read it as a defendant's judgment — a boundary I cannot pin down.

## Where to discount me
- The case is at day 20; everything is prior-driven. I have not seen the defendants' arguments or any arbitration/class-waiver terms that might apply.
- The defendant / no-merits boundary is the main uncertainty (a dismissal without prejudice followed by closure could be scored either way). The headline number is insensitive to it.
- I did not research Judge Cohen's record in privacy or preemption cases.
