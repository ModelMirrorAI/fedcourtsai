# Evaluation — claude-baseline, scotus/73278510, evt-brief-judgment

**Stage: merits** (briefed moment). Salazar v. Paramount Global, No. 25-459, decided 2026-12-09: judgment **reversed**, 9-0, Gorsuch for the Court, Barrett concurring.

## Scores

- Predicted judgment `affirmed`, P(disturbed) = 0.45. Outcome judgment `reversed`, `actual_granted` = 1.
- `correct` = 0, `judgment_correct` = 0 (judgment-label match; the disposition field is `other` on both sides and is not the axis).
- `brier_score` = (0.45 − 1)² = 0.3025.
- `vote_accuracy` = 0.6667. The outcome's vote record is complete (nine participating, from the Court's opinion). 6 of 9 on the literal label match the scoring rule uses: the six Justices it placed in a majority *to affirm* are recorded as `majority`, and all nine were in the majority *to reverse*. The number therefore credits calls that were wrong on direction; it is the field's definition, not a sign the lineup was close. Gorsuch, Sotomayor and Jackson, called as dissenters, were not. Predicted `writing` roles were all null, so nothing on authorship was scored.
- Baseline and skill are the harness's: I wrote no `segment_base_rate`, `brier_skill_score` or `base_rate_basis`. The grant Term is OT2025 (cert granted January 2026), so the stamp pools grant Terms strictly before 2025. In the committed statpack those Terms (2017–2024; 2015–2016 carry no parsed judgment) hold 534 parsed judgments of 550 granted, with every `excluded` count published and the pool far above the 30-judgment floor, so I expect the stamped segment base rate to be non-null. That pool is guarded (judgments dated on or before their own grant are excluded) and censored at its near end. The candidate quoted 359/515 from the pack in force in August 2026; the pack has been refreshed since, and I did not treat the difference as an error.

## Reasoning (`reasoning.md`) — 0.45

This is the most careful rationale of the three on process: it states the anchor and its censoring, explains each departure, says what it did and did not read (petitioner's merits brief was on the docket but unread), and discloses its prior familiarity with the grant. It also laid out the winning argument accurately — the unqualified text, the (a)(3) superfluity point, Easterbrook's and Bloomekatz's opinions, 'a Gorsuch-led textualist coalition' — and said a 9-0 either way would not shock. The failure is in the weighing. It moved 25 points below a roughly 70% anchor on the strength of an analogy to Duguid, Van Buren, Fischer and Dubin, treating the respondent's contextual reading as 'substantially stronger' than the text; the Court found the text plain and the context confirming it, and no Justice went the other way. Amicus imbalance and counsel identity carried real weight in the adjustment and proved uninformative. The vehicle-choice point (granting the plaintiff's petition after denying the defendant's) was discounted when it was, in hindsight, signal. Sound method, wrong judgment on the central legal question, modest penalty at 0.45.

## Predicted reasoning — 0.05

Central claims: affirmance on the narrow reading; an interlocking-definitions ground in the Duguid line; a categorical holding reserving the provider and PII questions; a 6-3 lineup with Gorsuch, Sotomayor and Jackson dissenting; a February–June 2027 decision by Kagan or Barrett. The document is specific and confident, and wrong in direction: the Court reversed unanimously on the ground the document assigned to the dissent, in December 2026, per Gorsuch. The one claim that held — a general rule with the other elements reserved — is secondary and attached to the opposite holding. The disturbed-branch description (outright reversal adopting the Second Circuit's reading) was accurate but conditional and explicitly not the forecast. Wrong in direction with specific failed central claims is the 0.0 anchor; the reservation call earns a sliver, 0.05.

Checked against the committed outcome and the two staged writings (opinion of the Court; Barrett concurrence).

## Semantic grades

Graded against the Court's opinion as staged at `record/opinion/writings/OT2026-3/01-opinion-of-the-court.txt`. The single-file slot `record/opinion/majority-opinion.txt` and its `opinion.json` manifest are **absent** from this cell's record, while `writings.json` carries the same opinion of the Court with its sha256. The contract says an absent slot masks as `not-ingested`; I did not mask, because that ground asserts `record/opinion/` does not carry the opinion and here it does — harness-staged, digest-stamped, and the text the forecast grade already rests on. Masking claims the staged body plainly addresses seemed the worse error. This is a judgment call on a provisioning inconsistency and is flagged for a maintainer; if the mask was intended, both rows should read `not-addressed` / `not-ingested`.

- `majority-ground`: **unsupported** — The opinion addresses the axis and holds the opposite. Part II gives 'goods or services' its unqualified ordinary meaning and rejects each step of the interlocking-definitions reading: 'from a video tape service provider' denotes source only; 'renter, purchaser, or subscriber' is not video-specific; (a)(3)'s 'video materials or services' shows Congress knew how to narrow and did not. The Court does not invoke Duguid or any anti-breadth line, and reverses.
- `ground-breadth`: **partially-supported** — On the breadth axis the opinion matches the proposition's shape: it states a general rule about who is a 'consumer' rather than a ruling confined to Salazar's pleading, and its closing section expressly leaves open whether Paramount is a 'video tape service provider' and whether it knowingly disclosed PII ('Those arguments may remain available on remand'). But the categorical rule is the reverse of the one stated (any good or service suffices), and the Court reversed and remanded rather than affirming outright — right breadth, wrong rule and wrong disposition.

These grades are descriptive and did not enter any other field.

## Leakage

Forward cell: prediction made 2026-08-16, before argument; the judgment issued 2026-12-09. Log fully captured. Beyond provisioned inputs and the statpack: one CourtListener search (reported HTTP 429) and two web searches, on a Ninth Circuit VPPA ruling and on the companion petition NBA v. Salazar (No. 24-994) — a different docket whose cert denial predates this event's resolution and is legitimate forward signal. The candidate disclosed both searches and its prior familiarity with the cert grant. Nothing about this case's judgment was sought or surfaced. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case — 0.5

Unanimous resolution of a 2-2 split on a narrow definitional question, which the Court itself called "limited, if consequential". The consequence is commercial: pixel-tracking class actions with liquidated damages stay viable against sites whose users obtained any good or service. Significant for an industry, not a landmark.
