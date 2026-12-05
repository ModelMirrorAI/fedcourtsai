# Reasoning

**Number: P(judgment disturbed) = 0.70; judgment `reversed`.**

## What I worked from
Forward cell, `moment: argued`. I read the snapshot (`2026-12-01.json`), the questions presented, the whole argument transcript (`argument-transcript.txt`), `argument-features.json`, `lower-court-docket.txt`, and the opening and table of contents of the United States' merits amicus brief. I did not read the parties' merits briefs, the petition, the BIO or the decision below in full; I relied on how the advocates and the Justices characterized them at argument. That is a real limit on the doctrinal detail in my forecast.

## Anchor
Grant date is 18 May 2026, so the grant Term is OT2025. The statpack merits section publishes an `excluded` column, so it is quotable. Pooling grant Terms strictly before 2025 within the ten-Term window (the table shows 2017-2024): disturbed 376 of 534 parsed = 70.4% (coverage: 534 parsed of 550 granted in those Terms). That is the bar.

## Adjustment from the argument
The United States filed as amicus supporting respondents (affirmance), reversing its earlier position, as its counsel acknowledged at argument. That normally pulls toward affirmance, but the bench did not appear to follow it.

My read of leans (a question is not a vote; I treat these as tilts):
- **Sotomayor, Kagan, Jackson**: firmly for petitioners. Kagan walked respondents through Cannon, Bell, the ratification and Jackson as four independent reasons they lose, and called the government's Title VII distinction of Jackson after-the-fact.
- **Kavanaugh**: tilts to petitioners. He pressed respondents on the logical difficulty of allowing retaliation claims as sex discrimination but not direct discrimination, noted that eight circuits already allow these suits without visible problems or university amici, and said a ruling for petitioners would be cabined by Jackson. He did raise damages and domino effects with petitioners.
- **Barrett**: tilts to petitioners. She told respondents Jackson is very good precedent for the other side and that, unless the Stoneridge line applies, they have a pretty tough case; her follow-ups probed whether real-world costs exist and the answer was a small number of cases.
- **Thomas, Gorsuch**: for respondents (no employee focus in the text; caution about extending implied rights; Spending Clause clear notice).
- **Alito**: sceptical of why Congress would exempt school employees from Title VII's process, but he also acknowledged petitioners' helpful precedents and asked whether the Court could reverse and leave preclusion open. Likely dissent, not certain.
- **Roberts**: his one substantive question to petitioners was sceptical (Title VII extended three months earlier); to the government he pressed the Spending Clause, which is a respondent-side ground. I call him in the majority only because he usually is and because a narrow precedent-based reversal is the kind of opinion he joins; this is close to a coin flip.

`argument-features.json` (coverage: 172 of 173 Justice turns attributed, 4 of 4 segments) shows more questioning while respondents' side had the lectern (104 turns, 3,934 words, across two advocates) than petitioners' (68 turns, 2,272 words). That is consistent with my reading but two advocates argued on that side, so I give it little independent weight.

Five apparent votes to reverse would put me above the base rate, but two of the five are inferred from questions, the government opposes, and the Court's recent implied-right cases cut the other way. So I stay at the anchor, 0.70, rather than moving above it. If Kavanaugh or Barrett goes the other way the case is an affirmance, likely 5-4 or 6-3.

## Label choice
`reversed` rather than `vacated`: the Eleventh Circuit held no cause of action exists, and a contrary holding reverses that outright even though other issues go back on remand. A `vacated` label is possible if the Court only corrects the framework.

## Votes and authorship
Per-Justice votes follow the leans above. I used no per-Justice statpack rate to set them; the OT2024 and earlier per-Justice tables are the only ones strictly before the grant Term and I did not lean on them. Authorship numbers are judgment: I have no information on this sitting's assignments. If the majority excludes the Chief Justice, Sotomayor would assign, which is why Kavanaugh, Barrett and Kagan carry most of the mass.

## Data note
`lower-court-docket.txt` reads the en banc petition's disposition as "granted", while the Supreme Court docket and the QP (citing a dissent from denial of rehearing en banc) say rehearing was denied on 8 April 2025. I followed the Supreme Court docket. Flagged as info.

## Outcome knowledge
I have no knowledge of the outcome; the case was argued five days before this run and nothing I retrieved reported a decision.
