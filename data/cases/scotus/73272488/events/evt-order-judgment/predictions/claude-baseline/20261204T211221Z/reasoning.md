# Reasoning: scotus/73272488, evt-order-judgment (merits, moment: grant)

**Number.** P(judgment below disturbed) = 0.77; predicted judgment `vacated`.

**What I worked from.** Forward cell. Snapshot `2026-12-04.json` (grant entered Dec 4, 2026 after a called-for response, three extensions, and two post-BIO distributions). Provisioned documents read: `questions-presented.txt`, `brief-in-opposition.txt` (in full), `cert-reply.txt` (most of it), and the preservation section of `decision-below.txt` (United States v. Abrams, 165 F.4th 784 (3d Cir. 2026); I checked it is the judgment the petition describes). I read the petition only through its QP and the BIO/reply's characterization; `petition.txt` is truncated at the cap. No merits briefs exist yet and none were on disk. I retrieved nothing outside the provisioned record beyond one corpus query and the statpack.

**Anchor.** Statpack "The merits docket (granted cases)" section, which publishes an `excluded` count. Grant Term is OT2026 (grant order dated 2026-12-04). Pool of grant Terms 2016-2025 (table shows 2017-2025; no 2016 row): disturbed 395 / parsed 560 = 70.5%, well above the 30-judgment floor. Coverage: OT2025 is 26 parsed of 53 granted, so the nearest Term is censored toward quicker dispositions. I did not use the cert salience band.

**Adjustments up.**
- The Third Circuit sits on the minority side of an acknowledged 7-4 split and said so; the government's BIO did not dispute the split and opposed only on vehicle grounds plus a merits defense. The Court granted over that opposition after itself calling for a response, which usually signals interest in correcting the minority rule.
- Text: Rule 29 has no specificity requirement where Civil Rule 50(a)(2) does; Rule 51(b) is satisfied by informing the court of the action sought; Holguin-Hernandez (unanimous, 2020) rejected a similar demand for extra formality. Two amicus briefs (NACDL, former judges) supported cert.

**Adjustments down.**
- Several Justices are receptive to strict preservation (Puckett; the Oldham concurrence in Kieffer the BIO features). The government's "beagles in a truffle field" framing has real appeal, and the Third Circuit's opinion is careful.
- Vehicle: petitioner never renewed the motion after putting on a defense, and the Third Circuit found "no error" at Olano prong one on the fraud counts. Those give the Court routes to affirm on an alternative ground or DIG. The reply's answer (government waived non-renewal below; plain error mattered on the section 1028A argument) looked adequate, and the Court granted with those objections in front of it, so I weigh this modestly (roughly 5% DIG, 18% affirm in total).

Net: about six or seven points above the base rate.

**Judgment label.** `vacated` vs `reversed` is close to a coin flip; I chose `vacated` because the expected holding corrects only the standard of review and leaves application to the court of appeals, the pattern in Holguin-Hernandez. Both score the same on the disturbed axis.

**Votes.** Per-Justice statpack section, Terms before OT2026: with-judgment rates in OT2025 range from 68.5% (Jackson) to 96.3% (Roberts). For a criminal-defendant-side procedural reversal, the Justices least often with such judgments are Alito and Thomas, but for each I still think "with the judgment" is more likely than not once the affirmance scenarios (where they would also be in the majority) are counted, so I list all nine as `majority`. Read the unanimous list as the modal call per Justice, not as high confidence in 9-0; my honest expectation is one or two dissents about 45% of the time.

**Authorship.** No sitting information yet; I stayed near a flat prior, tilted toward Jackson, Sotomayor, Kagan and Gorsuch for a defendant-side criminal procedure opinion and away from Alito and Thomas, who are more likely to be writing separately.

**Where to discount me.** No merits briefing, no argument; the government may brief the case differently on the merits than in its BIO; my reading of the split's depth rests on the parties' and the Third Circuit's descriptions, not independent verification.
