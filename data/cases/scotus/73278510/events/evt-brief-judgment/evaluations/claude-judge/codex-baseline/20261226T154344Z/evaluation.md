# Evaluation: codex-baseline

## Stage and baseline

This is a **merits** cell (`stage: merits`, briefed moment). The outcome records judgment `reversed`, disturbed binary 1, decided 2026-12-09 by a unanimous Court (Gorsuch, J.; Barrett, J., concurring).

`segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. The stamped segment base rate is the statpack merits section's disturbed-over-parsed ratio pooled over grant Terms strictly before this case's grant Term (OT2025, from the event's `opened_at`). In the committed pack the strictly-prior Terms that carry parsed judgments (2017-2024) show 534 parsed of 550 granted, every row carries an `excluded` count, and the sample is far above the 30-parsed floor, so I expect no refusal. Two properties of that number: it is guarded (judgments dated on or before their own grant sit outside the cohort in `excluded`), and it is censored toward quicker dispositions in the nearest Term. The candidate quoted 359/515 from the pack in force when it ran in August; the committed pack has since been refreshed, and I did not treat the difference as an error.

## Scores

- **Judgment**: predicted `affirmed`, actual `reversed`. `correct` = 0, `judgment_correct` = 0.
- **Brier**: P(disturbed) = 0.42 against 1, so 0.3364.
- **Votes**: the outcome's vote record is complete (nine participating, all `majority`). Six of the nine predicted labels are `majority`, so `vote_accuracy` = 0.667. Two caveats. The match is on the label only: this candidate's six "majority" Justices were forecast as a majority to *affirm*, so the figure overstates how well the line-up was called. And the candidate spells Justices with full names ("John G. Roberts, Jr."), which I read as the same Justices the outcome names by surname; a literal string comparison would find no overlap (see `flags.json`).

## Reasoning quality (0.38)

The rationale is careful and well organised. It starts from the registered merits baseline with its coverage stated, sets out respondent's whole-text argument, and gives a fair account of petitioner's answer, including the omitted "video" modifier and the contrast with the PII definition, which is exactly what the Court relied on. It is also candid that petitioner's merits brief was not provisioned and that retrieval failed.

What the outcome shows it got wrong is the weighting. It moved 28 points below a roughly 70% baseline on the strength of structural and purposive considerations (title, Senate Report, remedy severity, the (a)(1)/(a)(4) parallel) that the Court unanimously rejected or ignored, and it described the reversal route as needing "a coalition led by Justice Barrett". A granted petition on a clean split with a plain-text argument that had already persuaded two circuits was a weak place for so large a downward departure. The predicted line-up (Barrett dissenting with Sotomayor and Kagan; Jackson with the conservatives) was reasoned from interpretive method but had little support in the record.

## Predicted reasoning (0.05)

The document is specific, and its central claims failed. I treated as central: the affirmance, the audiovisual-only ground built on the (a)(1)/(a)(4) parallel, the categorical rule with other elements reserved, the 6-3 line-up, and the forecast of the dissent's reasoning. The Court reversed, held the opposite on the ground, and was unanimous. The document's description of the "dissent" is an accurate preview of the opinion of the Court, which shows a good grasp of the argument but a wrong call on who would win it. The one thing that held is the reservation of the other VPPA elements, which earns a token amount above zero.

## Semantic grades

The majority opinion and Justice Barrett's concurrence are both staged under `record/opinion/`, so both declared `semantic-v1` claims were graded against the staged text; neither masks.

- `majority-ground`: **unsupported**. The majority gives "goods or services" its unqualified ordinary meaning and uses (a)(3) as a contrast; the proposition forecast the video-only reading.
- `ground-breadth`: **unsupported**. The opinion states a categorical rule of the opposite content. The clause about leaving other liability elements unresolved matches, but it is not the proposition's core.

## Leakage

Forward cell; the prediction predates the judgment by almost four months. The captured log shows only local reads and failed CourtListener searches. Nothing surfaced this case's disposition. `influenced_prediction` = `not_applicable`.
