# Evaluation — gemini-baseline, scotus/73278510, evt-brief-judgment

**Stage: merits** (briefed moment). Salazar v. Paramount Global, No. 25-459, decided 2026-12-09: judgment **reversed**, 9-0, Gorsuch for the Court, Barrett concurring.

## Scores

- Predicted judgment `reversed`, P(disturbed) = 0.85. Outcome judgment `reversed`, `actual_granted` = 1.
- `correct` = 1, `judgment_correct` = 1 (judgment-label match; the disposition field is `other` on both sides and is not the axis).
- `brier_score` = (0.85 − 1)² = 0.0225.
- `vote_accuracy` = 0.7778. The outcome's vote record is complete (nine participating, from the Court's opinion). 7 of 9: Roberts and Kavanaugh were called as dissenters and joined the Court. Predicted `writing` roles were all null, so nothing on authorship was scored.
- Baseline and skill are the harness's: I wrote no `segment_base_rate`, `brier_skill_score` or `base_rate_basis`. The grant Term is OT2025 (cert granted January 2026), so the stamp pools grant Terms strictly before 2025. In the committed statpack those Terms (2017–2024; 2015–2016 carry no parsed judgment) hold 534 parsed judgments of 550 granted, with every `excluded` count published and the pool far above the 30-judgment floor, so I expect the stamped segment base rate to be non-null. That pool is guarded (judgments dated on or before their own grant are excluded) and censored at its near end. The candidate quoted 359/515 from the pack in force in August 2026; the pack has been refreshed since, and I did not treat the difference as an error.

## Reasoning (`reasoning.md`) — 0.7

The rationale is short but it put its weight on exactly what decided the case: the unqualified phrase 'goods or services' and the contrast with the video-limited PII definition in §2710(a)(3). It anchored on the statpack's merits pool and moved up for a stated, case-specific reason, and the 0.85 was well placed against a unanimous reversal. It named the strongest counter (respondent's interlocking-definitions structure) and said why it expected text to prevail. What holds it below the top: the analysis is thin — it does not engage the Duguid-style anti-breadth line the respondent pressed, the amicus imbalance, or the statutory-damages concern, and it worked from the opening pages of the briefs by its own account. It also mislabels the Sixth Circuit's reading as 'purposive' when that court's argument was structural, and its expectation of a Roberts/Kavanaugh dissent had no stated basis beyond a general impression.

## Predicted reasoning — 0.75

Central claims, in the document's order of weight: reversal; a plain-text ground; the meaningful-variation contrast with the PII definition; a categorical consumer rule; a 7-2 or 6-3 lineup with Roberts and Kavanaugh in dissent. The first four are specific and were borne out closely — the Court's opinion runs on the very contrast the document named and states the rule generally. A competent reader of the pre-decision record could have called affirmance (the other two candidates did), so this was discriminating content. The lineup failed: the Court was unanimous, and the one separate writing (Barrett on Article III standing) was not foreseen. Disposition and ground right with the lineup wrong sits between 0.5 and 0.75; the specificity of the ground call puts it at 0.75.

Checked against the committed outcome and the two staged writings (opinion of the Court; Barrett concurrence).

## Semantic grades

Graded against the Court's opinion as staged at `record/opinion/writings/OT2026-3/01-opinion-of-the-court.txt`. The single-file slot `record/opinion/majority-opinion.txt` and its `opinion.json` manifest are **absent** from this cell's record, while `writings.json` carries the same opinion of the Court with its sha256. The contract says an absent slot masks as `not-ingested`; I did not mask, because that ground asserts `record/opinion/` does not carry the opinion and here it does — harness-staged, digest-stamped, and the text the forecast grade already rests on. Masking claims the staged body plainly addresses seemed the worse error. This is a judgment call on a provisioning inconsistency and is flagged for a maintainer; if the mask was intended, both rows should read `not-addressed` / `not-ingested`.

- `majority-ground`: **supported** — Opinion of the Court, Part II: 'goods or services' takes its ordinary, unqualified meaning ('we would have to pencil the word "video" into the statute ourselves'), and Congress's use of 'video materials or services' in §2710(a)(3) but not in (a)(1) shows it 'knew exactly how to narrow the law's attention to video goods or services when it wished'; the Court applies the presumption that different terms in the same setting convey different directions (citing Stanley v. City of Sanford). That is the proposition's ground and its canon.
- `ground-breadth`: **supported** — The Court adopts the rule that obtaining any good or service from a provider suffices ('an individual who buys nonvideo goods or services can qualify as a consumer under our reading'), rejects Paramount's title/headings and anomaly arguments for a video limitation, and states the rule generally rather than tying it to Salazar's newsletter. The closing caveat ('All we resolve today is a limited, if consequential, dispute about who can qualify as a consumer') reserves other elements but does not narrow the consumer rule itself.

These grades are descriptive and did not enter any other field.

## Leakage

Forward cell: prediction made 2026-08-16, before argument; the judgment issued 2026-12-09. Log result capture is 0.0 (every call unobserved), so graded on queries: provisioned record files, the committed statpack, and one CourtListener search ('Salazar Paramount') that the candidate reports failed with HTTP 429. No query reaches for this case's disposition and none could have found one; reasoning does not presuppose the result. `influenced_prediction` = `not_applicable`, `leakage_suspected` = false.

## Big case — 0.5

Unanimous resolution of a 2-2 split on a narrow definitional question, which the Court itself called "limited, if consequential". The consequence is commercial: pixel-tracking class actions with liquidated damages stay viable against sites whose users obtained any good or service. Significant for an industry, not a landmark.
