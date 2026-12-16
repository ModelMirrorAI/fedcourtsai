# Reasoning

**P(relief granted in whole or part) = 0.01.**

## What I read
- Snapshot `2026-12-05.json`: a single entry, the stay application submitted to Justice Thomas on December 4, 2026. Applicant is pro se; the docket is linked to No. 26-5900.
- `record/documents/application.txt` (87 pages, OCR-derived, not truncated): I read the application body and skimmed the appendix. It asks to stay enforcement of a prospective filing injunction (a vexatious-litigant order) entered by the Middle District of Florida on September 24, 2024 and affirmed by the Eleventh Circuit in an unpublished opinion on March 26, 2026, pending disposition of the applicant's certiorari petition. The Eleventh Circuit denied rehearing, denied a stay of the mandate, issued the mandate in July 2026, denied a motion to recall it, and took no action on a later stay motion because the case was closed.
- `record/context.json`: forward mode, `band: null` (normal for an interim cell), no response requested, not referred, zero amicus briefs.
- Corpus lookup of the linked petition No. 26-5900: an IFP-numbered petition, both respondents shown with counsel, distributed once for the January 8, 2027 conference, no response requested. The application itself says both the federal and Disney respondents waived a response.

## Anchor
The statpack's interim section, applicant-class table, gives the pool an OT2026 application is scored against (ten prior Terms, finer reading): 156/1337 = 11.7%, which clears the 50-resolved floor. That is the yardstick. For context I leaned on the `private` row: 7.0% (63/906) for unmarked (non-capital) private applicants, 6.1% (73/1194) overall. I leaned on the private/unmarked cell rather than the margin, since the margin is lifted by federal and state applicants.

## Adjustment
I go well below the 7% private cell because this application sits at the bottom of that population:
- A pro se applicant under a vexatious-litigant injunction, which both courts below found warranted by a long filing history that includes multiple prior petitions and applications in this Court (the application itself disputes the tally but concedes at least twelve earlier proceedings here).
- The decision below is unpublished and fact-bound. The claimed split (Ninth and Second Circuit standards for pre-filing orders versus the Eleventh's) is asserted, not developed, and the standards are broadly similar.
- The respondents waived a response to the underlying petition, and the Court has not asked for one.
- The mandate issued five months before the application, and the harm asserted is the inability to file a Rule 60 motion against a 2013-era judgment. That is neither urgent nor irreparable.
- The private-applicant grants that make up the 7% are overwhelmingly counseled, high-stakes matters. Pro se civil stay applications of this kind are essentially never granted.

I did not go below 0.01 only because of generic uncertainty; my real belief is somewhat under that.

## Other claims
- `response-requested-increment` 0.01: nothing here would prompt a call for a response.
- `referral-increment` 0.25: this is my least certain number. Justice Thomas will not refer it himself. A referral would come only if the applicant renews the application to another Justice, which is common among persistent pro se filers and which this applicant has the experience to do. Against that, the cert petition goes to conference on January 8, 2027 and its denial would likely end things first. The statpack's referred count (885 of 1,635 substantive applications) is high but is driven by capital cases and counseled emergency matters, and it is right-censored, so I read it as shape only.
- `amicus-increment` 0.01.
- `order-writers`: near zero for every Justice.

## Caveats
- The text is OCR-derived. One date reads oddly (a lower-court motion dated December 8, 2026 in an application filed December 4; another line gives December 3). I treat it as an OCR or drafting slip. Nothing in my forecast depends on it.
- I made no CourtListener or web lookups. The case is clear enough on the provisioned record that further retrieval would not move the number.
- I have no knowledge of this application's outcome.
