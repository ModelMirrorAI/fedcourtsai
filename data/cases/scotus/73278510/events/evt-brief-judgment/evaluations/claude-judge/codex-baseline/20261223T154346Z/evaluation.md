# Evaluation — codex-baseline, scotus/73278510, evt-brief-judgment

**Stage: merits** (briefed moment). Salazar v. Paramount Global, No. 25-459, decided 2026-12-09: judgment **reversed**, 9-0, Gorsuch for the Court, Barrett concurring.

## Scores

- Predicted judgment `affirmed`, P(disturbed) = 0.42. Outcome judgment `reversed`, `actual_granted` = 1.
- `correct` = 0, `judgment_correct` = 0 (judgment-label match; the disposition field is `other` on both sides and is not the axis).
- `brier_score` = (0.42 − 1)² = 0.3364.
- `vote_accuracy` = 0.6667. The outcome's vote record is complete (nine participating, from the Court's opinion). 6 of 9, with two caveats. First, the same literal-label point as any affirm forecast: its six `majority` calls were for a majority to affirm, and the match is on the label only. Second, this prediction spells the Justices with full names ("John G. Roberts, Jr."), while the outcome uses surnames; I matched them as a reader would. An exact-string comparison would find no Justice in common and return null, so the code's own figure for this field may differ from mine (the leaderboard's bench figure normalises names). Flagged. Predicted `writing` roles were all null, so nothing on authorship was scored.
- Baseline and skill are the harness's: I wrote no `segment_base_rate`, `brier_skill_score` or `base_rate_basis`. The grant Term is OT2025 (cert granted January 2026), so the stamp pools grant Terms strictly before 2025. In the committed statpack those Terms (2017–2024; 2015–2016 carry no parsed judgment) hold 534 parsed judgments of 550 granted, with every `excluded` count published and the pool far above the 30-judgment floor, so I expect the stamped segment base rate to be non-null. That pool is guarded (judgments dated on or before their own grant are excluded) and censored at its near end. The candidate quoted 359/515 from the pack in force in August 2026; the pack has been refreshed since, and I did not treat the difference as an error.

## Reasoning (`reasoning.md`) — 0.4

The rationale is orderly and honest about its limits (petitioner's merits brief unread, CourtListener unavailable). It quoted the merits pool with its coverage and treated it as a starting point, and it stated the petitioner's argument fairly — the missing 'video' modifier, meaningful variation against (a)(3), provider status as an entity rather than a role. It then moved about 28 points below the anchor on the respondent's whole-text argument, leaning on the title, the Senate Report and the damages remedy; the Court dismissed the title and headings as unable to limit plain text and did not reach legislative history. The weighing was wrong on the question the case turned on. The lineup reasoning is the weakest part: it placed Gorsuch with the contextual reading and Barrett and Kagan with the omitted-modifier reading without explaining why those Justices' known methods point that way, and Gorsuch wrote the plain-text opinion. Comparable in soundness to a careful wrong answer, a little below it for the unexplained lineup: 0.4.

## Predicted reasoning — 0.05

Central claims: affirmance, 6-3; an audiovisual-only consumer rule built on the (a)(1)/(a)(4) verb pairs; a categorical rule that leaves the other VPPA elements undecided; a three-Justice dissent (Sotomayor, Kagan, Barrett) on source-only and meaningful-variation reasoning. The document is specific and wrong in direction. Its description of the dissent's reasoning is, almost point for point, the Court's opinion — which shows the argument was understood, but the document committed to its losing. The reservation of other elements held and is secondary. No separate writing on standing was forecast. 0.0 anchor, with a sliver for the reservation call: 0.05.

Checked against the committed outcome and the two staged writings (opinion of the Court; Barrett concurrence).

## Semantic grades

Graded against the Court's opinion as staged at `record/opinion/writings/OT2026-3/01-opinion-of-the-court.txt`. The single-file slot `record/opinion/majority-opinion.txt` and its `opinion.json` manifest are **absent** from this cell's record, while `writings.json` carries the same opinion of the Court with its sha256. The contract says an absent slot masks as `not-ingested`; I did not mask, because that ground asserts `record/opinion/` does not carry the opinion and here it does — harness-staged, digest-stamped, and the text the forecast grade already rests on. Masking claims the staged body plainly addresses seemed the worse error. This is a judgment call on a provisioning inconsistency and is flagged for a maintainer; if the mask was intended, both rows should read `not-addressed` / `not-ingested`.

- `majority-ground`: **unsupported** — The opinion addresses the axis and holds the opposite: 'goods or services' is unqualified; the 'renter, purchaser, or subscriber' verbs are not distinctly tied to video ('people in 1988 routinely rented, purchased, or subscribed to all manner of things'); 'from a video tape service provider' names the source, not the nature, of the goods; and (a)(3)'s express 'video' modifier shows the omission in (a)(1) is meaningful. Consumer status is not limited to audiovisual goods or services.
- `ground-breadth`: **partially-supported** — On the breadth axis the opinion matches the proposition's shape: a general rule on who is a 'consumer', with the Act's other liability elements (provider status, knowing disclosure of PII) expressly left unresolved for remand. But the categorical rule the Court adopted is the reverse of the one stated — a purchaser of a nonvideo good 'can qualify as a consumer under our reading of the Act' — so the breadth is right and the rule it attaches to is not.

These grades are descriptive and did not enter any other field.

## Leakage

Forward cell: prediction made 2026-08-16, before argument; the judgment issued 2026-12-09. The staged log is fully captured but narrow: it shows a base-rate review step reading the committed statpack, repo docs and source, and the candidate's own draft files; a '[redacted:fernet-token]' marker is the harness removing a credential-shaped string, not outcome material. The retrieval note reports nine CourtListener opinion searches for circuit VPPA cases, all failing with HTTP 429, and no web search. Nothing touches this case's judgment, and the reasoning does not presuppose it. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case — 0.5

Unanimous resolution of a 2-2 split on a narrow definitional question, which the Court itself called "limited, if consequential". The consequence is commercial: pixel-tracking class actions with liquidated damages stay viable against sites whose users obtained any good or service. Significant for an industry, not a landmark.
