# Reasoning — scotus/9026000142, evt-order-judgment (merits, moment: grant)

**Number: P(judgment below disturbed) = 0.84; judgment `reversed`; 6–3.**

## What I worked from
Forward cell. Snapshot `2026-12-16.json` (petition filed 28 Jul 2026, BIO 30 Oct, reply 16 Nov, distributed for 4 Dec and 11 Dec conferences, "Petition GRANTED" 16 Dec 2026). Provisioned documents read: `questions-presented.txt`, `petition.txt` (body; appendix only via the petition's own description), `brief-in-opposition.txt` (Westfall sections and introduction), `cert-reply.txt` (opening and section A), `lower-court-docket.txt`. I did not read `decision-below.txt` in full; my account of the panel opinion and the en banc writings rests on the parties' descriptions, which agree on the essentials (three independent grounds; Menashi dissent joined by Livingston and Park). No merits briefs exist yet and none were on disk. The related docket 26-141 (Trump's own petition, row `vided-party` in `related.json`) showed two distributions and no disposition in its staged snapshot; I do not know whether it was granted, held or denied, and my forecast does not depend on it. Two web searches confirmed only that the grant was reported on 16 Dec; I saw no forecast of the outcome.

## Anchor
Statpack "The merits docket (granted cases)" publishes an `excluded` count, so it is quotable. Grant Term is OT2026; the pool is grant Terms 2017–2025 (the pack holds nothing for 2016): disturbed 395 of parsed 560 = 70.5%. Coverage caveat: OT2025 is 26 parsed of 53 granted, so the nearest Term is censored toward quick dispositions.

## Adjustments (up to 0.84)
- **Petitioner is the United States, by the Solicitor General**, on a question with no circuit split. A grant in that posture is close to error-correction: at least four Justices think the Second Circuit's reading is wrong or that the stakes for the presidency require review, and it is hard to see the grant as a vote to affirm.
- **The textual argument is strong for this Court.** "At any time before trial" sits in the removal clause of § 2679(d)(2); Lamagno read removal and substitution as discrete; § 2679(d)(3) has its own express "before trial" limit; respondent nearly concedes no limit applies to cases commenced in federal court. Three Second Circuit judges dissented from en banc denial on this point.
- **Institutional framing** (a sitting President facing ~$83M personal liability for statements the Attorney General certifies as official) pulls the six-Justice majority of Trump v. United States toward the government, and the statutory route lets them avoid the immunity-waiver question.

## What holds me below 0.9
- The panel gave **two fallback grounds** (district-court deadline/waiver after the government itself withdrew certification in 2023; equitable untimeliness after verdict). The government must defeat all three; a Justice like Barrett or Roberts could find the forfeiture ground adequate. The government's argument that Garland could not withdraw at all was arguably not raised below.
- The government's flip-flop and the consequence (erasing a jury verdict, since the FTCA bars defamation claims) are unattractive facts; a DIG or narrow affirmance is possible (I put affirmance ~0.13, DIG ~0.03).
- Label uncertainty: "reversed" vs "vacated" is close to a coin-flip weighted toward reversed (statpack parsed slice: 252 reversed vs 131 vacated). Both are disturbed, so it does not move the probability.

## Votes and authorship
Per-Justice votes section: pooling Terms before OT2026 (OT2025: e.g. Barrett disturb 33 of 53, Kavanaugh 32 of 52, Jackson 26 of 52, Kagan 28 of 52) shows little per-Justice spread on the disturb axis, so the lineup rests on the case, not the table: ideological split on presidential-accountability cases, tempered by a real chance Kagan joins a narrow textual holding (I'd give her ~35% to be in the majority). Majority-author numbers lean modestly off a flat ~1/9 prior toward Roberts (presidency cases) and away from the three likely dissenters; without sitting assignments this is weakly informed. Separate-writer numbers are raised for the likely dissenters and for Thomas/Gorsuch/Barrett concurrences.

## Where to discount me
I have not read the merits briefs (none exist), and my read of the opinion below is second-hand from the cert papers. The semantic claims assume the Court resolves the fallback grounds rather than remanding them; that is the weakest part of the forecast.
