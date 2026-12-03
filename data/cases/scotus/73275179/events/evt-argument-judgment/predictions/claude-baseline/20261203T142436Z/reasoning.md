# Reasoning — scotus/73275179 (No. 25-238, Khaya v. Cook County), evt-argument-judgment

**Call:** P(judgment below disturbed) = 0.88; judgment `reversed`; 6–3.

## What I worked from

Forward cell, `moment: argued`. I read the snapshot (`2026-12-03.json`), the questions presented, the staged argument transcript and `argument-features.json`, and the related docket `25-566` (relation `Vide`, the consolidated Connecticut case, Grant v. Higgins, from the Second Circuit). The transcript is the evidence this forecast rests on. I did **not** read the merits briefs or the United States' amicus brief closely; I relied on how their positions were presented at argument (the United States argued in support of petitioners, and my forecast goes the same way it urges). `decision-below.txt` was not staged, and `lower-court-docket.txt` reports no opinion on CourtListener, so my account of the Seventh Circuit's reasoning (it followed its earlier Bevis decision) comes from general knowledge and the argument, not the opinion text.

**Transcript limit.** The staged transcript is truncated at the cap: it ends mid-question in Justice Jackson's seriatim turn with respondents' counsel (about page 135 of 162). I did not see the last part of the respondents' argument or the rebuttal. Nothing I read addressed mootness; whether the cut portion did, I do not know.

## Base rate

Statpack "merits docket" section (publishes an `excluded` count, so quotable). Certiorari was granted 30 June 2026, grant Term OT2025; the pool is grant Terms 2015–2024, of which the table carries 2017–2024: 376 disturbed of 534 parsed = **70.4%**. That is the bar. The band in `context.json` (`high`) is a cert construct and I ignored it.

## Adjustment from the argument

Up to about 0.88, for these reasons (a question is not a vote; I say how hard I lean on each):

- **Thomas, Alito, Gorsuch, Kavanaugh** — strong lean to petitioners. Thomas pressed respondents for any 18th/19th-century ban on possessing a firearm in the home and got none. Alito walked respondents' counsel through a feature-by-feature comparison with a 9mm handgun and called the wounding evidence disputed. Gorsuch offered petitioners a workable alternative to head-counting (lineal descendant, useful for both self-defense and militia) and pushed respondents into conceding the Colt revolver might have been bannable under their test. Kavanaugh repeatedly framed the case as controlled by Heller's handgun/machine-gun line and noted Heller rejected the same "especially dangerous" argument. I treat these four as near-certain votes to disturb.
- **Barrett** — the pivotal read. She told petitioners she doubts the common-use test and that they have a line-drawing problem, but told respondents she does not see how their test gets around Heller, and proposed a how/why analysis under which the absence of American possession bans would make a flat ban go too far while leaving heavy regulation open. I read that as a likely vote to reverse on a narrower rationale (roughly 80%).
- **Roberts** — openly unsure what "common use" means and skeptical of a pure numbers test, and he asked about the single-shooter mass-casualty problem. But he showed no sign of accepting the "unusually dangerous" test, and his questions to respondents were neutral. I put him at roughly 75–80% to join a reversal, likely one that does not rest on counting.
- **Sotomayor, Jackson** — clearly for respondents. **Kagan** — also for respondents on the test, though she floated sending Connecticut "back to the drawing board" to regulate short of a ban, which I read as testing a fallback, not a vote.
- `argument-features.json` (coverage: 348 of 349 Justice turns attributed, 3 of 3 segments; note the transcript is truncated) matches this: Alito, Gorsuch and Kavanaugh spent most of their words on respondents' counsel; Kagan, Jackson and Barrett on the petitioners' side. Counts are not votes; I use them only as a check on where questioning fell.

Five votes to disturb need only one of Roberts/Barrett beyond the four; I put a merits win for petitioners near 0.9. Both were unhappy with the petitioners' *test*, not evidently with their *result*.

## Mootness / procedural exit

Petitioner Viramontes was dismissed under Rule 46.2 on 23 Nov 2026 and Cook County suggested mootness; the Court deferred it to argument, citing Acheson Hotels. I fetched the suggestion and petitioners' response from the Court's docket: the County argues the remaining petitioners lack standing (it also asked for a DIG in the alternative, and conceded the question can be decided in No. 25-566 regardless); petitioners answer with declarations that petitioner Khaya wants an AK-type rifle the ordinance bans and that association members want AR-15s. That response looks adequate to me, and the Court has recaptioned the case under Khaya. If the Court nonetheless found this docket moot, the Acheson route is a Munsingwear vacatur, which still counts as disturbed; the undisturbed exits are a DIG of this docket alone or a dismissal without vacatur. I give those about 3–4%, and that is most of the gap between my merits read and 0.88 along with a small chance of outright affirmance (~8%).

## Judgment label

`reversed` over `vacated`: Heller and Bruen decided the constitutional question outright, and the question presented is a pure question of law. A vacate-and-remand under a newly announced test is the main alternative (perhaps 25% of the disturbed mass), more likely if Barrett or Roberts writes.

## Votes and authorship

6–3 on ideological lines is the modal lineup; statpack per-Justice tables (OT2024, OT2025 are decision Terms, and OT2025 is not strictly before the grant Term, so I do not lean on them) add little for a case this polarised. Least certain votes: Roberts, Barrett, then Kagan (a narrow opinion could conceivably pick her up in part, unlikely).

Author: I have no information on December-sitting assignments. I spread the majority among Kavanaugh (long-standing position on this exact question, and his framing at argument was the simplest path), Roberts (may keep a landmark and write narrowly), Barrett (her how/why framing could be the controlling rationale), Gorsuch and Thomas. These are weakly held.

## Where to discount me

- Truncated transcript; briefs not read closely; decision below not staged.
- The Court's Wolford decision was referred to at argument and I do not know its content beyond those references.
- I may be over-reading Barrett and Roberts: both attacked the petitioners' test hard, and a 5–4 affirmance is not impossible.
- No outcome information about this case surfaced; no third-party forecast was sought or seen.
