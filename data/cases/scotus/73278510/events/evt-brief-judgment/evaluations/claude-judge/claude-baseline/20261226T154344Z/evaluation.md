# Evaluation: claude-baseline

## Stage and baseline

This is a **merits** cell (`stage: merits`, briefed moment). The outcome records judgment `reversed`, disturbed binary 1, decided 2026-12-09 by a unanimous Court (Gorsuch, J.; Barrett, J., concurring).

`segment_base_rate`, `brier_skill_score` and `base_rate_basis` are the harness's and are left null here. The stamped segment base rate is the statpack merits section's disturbed-over-parsed ratio pooled over grant Terms strictly before this case's grant Term (OT2025, from the event's `opened_at`). In the committed pack the strictly-prior Terms that carry parsed judgments (2017-2024) show 534 parsed of 550 granted, every row carries an `excluded` count, and the sample is far above the 30-parsed floor, so I expect no refusal. Two properties of that number: it is guarded (judgments dated on or before their own grant sit outside the cohort in `excluded`), and it is censored toward quicker dispositions in the nearest Term. The candidate quoted 359/515 from the pack in force when it ran in August; the committed pack has since been refreshed, and I did not treat the difference as an error.

## Scores

- **Judgment**: predicted `affirmed`, actual `reversed`. `correct` = 0, `judgment_correct` = 0.
- **Brier**: P(disturbed) = 0.45 against 1, so 0.3025.
- **Votes**: the outcome's vote record is complete (nine participating, all `majority`). Six of the nine predicted labels are `majority`, so `vote_accuracy` = 0.667. The match is on the label only: this candidate's six "majority" Justices were forecast as a majority to *affirm*, so the figure overstates how well the line-up was called.

## Reasoning quality (0.42)

This is the most thorough of the rationales and the most self-aware. It states the baseline with its censoring, explains each reason for departing from it, names what it did not read (petitioner's merits brief), discloses its two web searches, and flags that a "Gorsuch-led textualist coalition" was a live scenario and that "a 9-0 in either direction would not shock". The vehicle-choice analysis (why the grant direction carried little signal here) is thoughtful.

The outcome shows the central judgment was wrong. The candidate bet 25 points below the baseline mainly on an analogy to Duguid, Van Buren, Fischer and Dubin, and the Court did not treat this as that kind of case: it found the text plain, used (a)(3) against respondent, and answered the anomaly argument directly. Two of the four reasons for the departure (the amicus count and the identity of respondent's counsel) are weak correlates that should not move a forecast far. The reasoning identified the winning argument accurately and then underweighted it.

## Predicted reasoning (0.05)

The document is specific throughout and its central claims failed. I treated as central: the affirmance, the interlocking-definitions ground in the Duguid line, the categorical holding with the provider and PII questions reserved, the 6-3 line-up with authorship, and the February-June 2027 timing. The Court reversed 9-0 on plain meaning in December 2026, with Justice Gorsuch (forecast as a plain-meaning dissenter) writing for the Court. The document did name outright reversal on the Second Circuit's reading as the most likely alternative, and the reservation of the provider and PII questions held; that earns a token amount above zero. The only separate writing, Justice Barrett's standing concurrence, was not anticipated.

## Semantic grades

The majority opinion and Justice Barrett's concurrence are both staged under `record/opinion/`, so both declared `semantic-v1` claims were graded against the staged text; neither masks.

- `majority-ground`: **unsupported**. The opinion adopts the unqualified reading the proposition says the majority would reject, and cites none of the anti-literal-breadth cases.
- `ground-breadth`: **unsupported**. The rule is categorical but opposite in content, and the Court reversed and remanded rather than affirming outright. The reservation of other questions matches but is not the core.

## Leakage

Forward cell; the prediction predates the judgment by almost four months. Two web searches ran (Ninth Circuit VPPA law; the companion NBA v. Salazar petition), both disclosed, neither about this case's judgment. `influenced_prediction` = `not_applicable`.
