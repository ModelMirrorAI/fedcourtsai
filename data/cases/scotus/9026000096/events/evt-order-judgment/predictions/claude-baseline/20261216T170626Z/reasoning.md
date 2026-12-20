# Reasoning

**Call:** P(judgment below disturbed) = 0.75; judgment `reversed`; 5-4.

## What I worked from
- Snapshot `2026-12-16.json`: paid petition by the Solicitor General, docketed 21 July 2026, distributed for the 4 and 11 December conferences, granted 16 December 2026 and consolidated with No. 26-109 (Simplot's petition; `record/related/26-109.json`, relation `Vide`). One hour of argument. The grant is not limited to a reworded question.
- `questions-presented.txt`, `petition.txt` (argument section; the appendix is truncated), `brief-in-opposition.txt` (introduction and argument), `cert-reply.txt` (skimmed), `decision-below.txt` and `lower-court-docket.txt`.
- This is a `moment: grant` cell in forward mode. No merits briefs were provisioned and I retrieved none. The forecast rests on cert-stage papers and the en banc writings.
- A caveat on `decision-below.txt`: the staged text is the 21 April 2026 order denying rehearing with its dissents and statements, not the 22 August 2025 panel opinion (153 F.4th 748). I know the panel majority's reasoning only through the dissents' description, the panel judges' statement and the parties' briefs.

## Base rate
Statpack "The merits docket (granted cases)": the grant Term is OT2026, so the pool is grant Terms 2016-2025. The table shows 2017-2025: 395 disturbed of 560 parsed, 70.5%. It publishes an `excluded` count, so the rate is quotable. OT2025 is thin (26 parsed of 53 granted), mostly pendency. I ignored the cert salience band, as the stage rules require.

## Adjustments
Up from 70.5%:
- The United States is the petitioner and there is no circuit split. A grant on those terms usually means at least four Justices think the decision below is wrong, since importance alone carried it.
- The Ninth Circuit is the court below, and seven judges dissented from the denial of rehearing en banc (Collins; Tung joined by Callahan, Bennett, R. Nelson, Bumatay and VanDyke), with a panel dissent by Bumatay. Their harmonization argument is the kind this Court's majority tends to accept: FLPMA covers the land by its plain definition, and its two express exceptions do not apply.
- The Court granted over a vehicle objection (interlocutory posture, three unreviewed alternative grounds), which suggests interest in the legal rule.

Down:
- The Tribes' text is strong. "Only" is hard to read around, FLPMA section 701(f) says the Act repeals nothing by implication, and Congress expressly repealed 251 laws but not the 1900 Act. Later Congresses amended section 5 by express additions (1904, 1926, 1932), which supports reading it as a continuing limit.
- Indian-law cases split this Court unusually. Gorsuch very likely votes for the Tribes and has carried Barrett (Ysleta del Sur) or Roberts (San Carlos Apache) in statutory tribal cases. With Sotomayor, Kagan and Jackson, the Tribes need only one more vote.
- A DIG or other non-disturbing exit is a small but real risk given the alternative grounds: about 3%.

Net: 0.75. That is P(affirmed) about 0.22 and P(DIG or equally divided) about 0.03.

## Votes
I used the statpack's per-Justice section only for general shape (OT2024 and OT2025, e.g. Roberts with the judgment 52 of 54 in OT2025). The lineup is my judgement from Indian-law alignments: Arizona v. Navajo Nation (2023) was 5-4 with Gorsuch and the three Democratic appointees in dissent, and I expect the same split. The 5-4 call is low confidence. Kagan could join a textual harmonization opinion, and Barrett could go the other way.

## Authorship
Assuming an April sitting, I cannot use assignment patterns yet. I weighted Kavanaugh (Navajo Nation, Castro-Huerta), Thomas (Cowpasture, public lands) and Barrett slightly above their historical shares, and gave Gorsuch 0.12 for the affirmance scenario where he would likely write. Gorsuch's separate-writing probability is high because he would write the dissent if the Court reverses.

## Retrieval
One corpus query (broad granted priors in the 2020s). It returned currently pending granted cases, including this one and its companion, and added nothing to the forecast. No CourtListener or web lookups. I did not read precedents afresh, so my descriptions of Navajo Nation, Ysleta and San Carlos Apache are from memory. Discount accordingly.
