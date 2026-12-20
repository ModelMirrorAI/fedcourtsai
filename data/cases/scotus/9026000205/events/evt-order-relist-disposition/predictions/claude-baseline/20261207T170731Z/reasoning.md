# Reasoning

**Number: P(grant-side outcome) = 0.25.** On a direct appeal the grant side is probable jurisdiction noted / jurisdiction postponed (or a vacate-and-remand); a summary affirmance resolves as `denied`.

**Inputs read.** Snapshot `2026-12-07.json`; `context.json` (band `high`, distribution_count 3, `cert_anchor.rate` 0.349, amicus line 0.350 on the `some` arm with 3 briefs); the questions presented; the jurisdictional statement's proceedings-below and reasons sections; the federal appellees' motion to affirm (opening and statement) and the appellants' opposition (opening pages). I skimmed rather than fully read the intervenors' motion. `same-question.json` lists no matching petitions. No related dockets staged.

**Anchor.** The frozen band anchor is 0.349. The statpack relist cut pooled over buckets 1+ (resolved n = 2530 + 498 + 485): bucket 2 is granted 28.5% + gvr 13.1% (n 498), bucket 3+ is granted 23.1% + gvr 14.0% (n 485). Those are cert-petition populations; this is a mandatory appeal, which is a different animal, so I treat them as loose shape.

**Adjustments down.**
- The Solicitor General, as appellee, moved to affirm, and a separate set of intervenors did as well. The government defending a dismissal on threshold grounds is a strong predictor of summary affirmance.
- The judgment rests on two independent grounds (no causation/redressability; untimely under the four-year § 1658(a) period). A summary affirmance affirms only the judgment, so the Court can dispose of the appeal without endorsing the more contestable pleading-stage standing reasoning.
- Remedy is practically awkward: the appellants want corrected 2020 apportionment figures late in the decade, after several elections. That makes the case an unattractive vehicle for the underlying imputation question, which the Court addressed in Utah v. Evans.
- On a direct appeal, repeated distributions are consistent with a Justice writing or noting a dissent from summary affirmance, not only with a pending decision to hear the case. Much of the relist signal that drives the cert anchor up comes from GVR holds and plenary grants that have less purchase here.

**Adjustments up.**
- The court below was divided, with a pointed dissent by Judge Merryday on both grounds.
- Three amicus briefs support the appellants, including one from Florida and Texas.
- The limitations question (§ 1658(a) versus § 2401(a) for suits against the United States) is a real legal question, and summary affirmance carries precedential weight on a statute that channels all such suits to this Court, which may make some Justices reluctant to affirm without argument.
- Several Justices have a record of scepticism toward census imputation and sampling.

**Other claims.** `relist-increment` 0.55: the docket count is 3, and a writing in progress tends to produce more distributions, but a decision could also come from the 12/11 conference. `cvsg-increment` 0.01: the United States is a party. `summary-disposition-route` 0.15 conditional on a grant-side outcome. `dissent-from-denial` 0.55 conditional on affirmance: the relists make a noted or written dissent more likely than not, though I am unsure whether a bare "would note probable jurisdiction" notation will be captured. `order-writers` numbers are small and concentrated on Thomas, Alito and Gorsuch.

**Uncertainty and discounts.** I have no committed base rate for relisted direct appeals; the 0.25 is judgement between the cert-population anchor and my read that summary affirmance is the default here. I may be reading the 11/13 to 12/4 gap wrongly (the docket shows no entry explaining why the 11/20 conference was skipped). The corpus query I ran returned generic granted priors and did not inform the number. No outcome information about this case surfaced.
