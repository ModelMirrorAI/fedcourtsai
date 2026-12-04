# Reasoning — Philip Morris USA Inc. v. Fontaine, No. 26-235 (cert, distribution moment)

**P(grant) = 0.10; call: denied.**

## What I read
- Snapshot `2026-12-04.json`: petition filed Aug 20, 2026 from the Massachusetts SJC (SJC-13778, decided Apr 22, 2026); ten cert-stage amicus briefs in support (WLF, PLAC, NACS, Liggett, Chamber/ATRA, Manhattan Institute, FDCC, Nebraska and 6 other States, R.J. Reynolds, a manufacturers' coalition); BIO filed Nov 18 after two extensions (not waived); reply Dec 1; distributed once, for the Jan 8, 2027 conference. No CVSG, no relist.
- Provisioned documents: the questions presented, the BIO (in full), the cert reply (in full), and parts of the petition (truncated row; I read its QP and its Durnell/Altria argument, not the appendix). No decision-below file was staged; my picture of the SJC opinion comes from the parties' descriptions.
- `context.json`: band `baseline` (sal-v10), `cert_anchor.rate` 0.052, `cert_amicus_line` 0.163 (arm `some`, n=2318 resolved).

## Anchors
- Frozen band anchor: 5.2% (the reached rate for the baseline band, 10 prior Terms). This is what I am scored against.
- Amicus-line reference: 16.3% for baseline-band petitions that ended with one or more amicus briefs. The statpack amicus cut puts 2+ briefs at ~22.7% grant family (n=1459), but that is a marginal cut counted at disposition and mixes in CVSG and relisted petitions.
- The statpack's band table is headed sal-v9 while my context is sal-v10; I used the frozen `cert_anchor` rather than the table (flagged, info).

## Why above the band anchor
- Petitioner's counsel is Paul Clement; ten amici including a seven-State brief and the Chamber — unusual breadth for a state-court tort judgment.
- QP 2 asks to overrule Altria Group v. Good (2008), a 5–4 decision whose dissent (Thomas, joined by Roberts, Alito and Scalia) called the Cipollone framework unworkable. Three of those votes' natural heirs plus the Court's later express-preemption cases (Franklin; and, per the parties, Monsanto v. Durnell this year, which read FIFRA's clause to preempt a failure-to-warn claim and rejected a "high level of generality" characterisation) make the merits attractive to several Justices.
- Stakes: a jury punitive award of $1 billion (remitted roughly 95% at the plaintiff's own request, per the reply), and a recurring tobacco-litigation question.

## Why still well below the amicus line
- No split. The BIO says no court disagrees with the SJC's ruling, and the reply does not really contest that; the petition's pitch is conflict with Altria itself or, failing that, overruling it. The Court rarely grants to overrule a statutory precedent without lower-court conflict, and Congress amended the Labeling Act in 2009 without touching §1334(b) — a strong statutory stare decisis point.
- Vehicle. The BIO (David Frederick, who won Altria) says, quoting the SJC, that Philip Morris did not assert below that any claim was preempted — its objections were to four pages of rebuttal testimony about a removed voluntary Liggett warning and to two jury instructions; that the decedent never smoked Liggett brands; that the jury was told no extra warnings are required; and that the judgment rests on independent unchallenged grounds (warranty, negligent design/marketing, ch. 93A). The reply's answers (it preserved what it could short of asking a state court to overrule Altria; harmlessness can be left for remand) are serviceable but concede that the federal issue reaches the judgment only through an evidentiary ruling. That is an awkward posture for revisiting a precedent.
- History: tobacco defendants' well-lawyered, amicus-backed petitions from state-court verdicts (the Engle line) have been denied repeatedly.

Net: roughly double the band anchor, well short of the amicus line. I put ~0.09 on a plenary grant and ~0.01 on a GVR in light of Durnell (which, on the parties' citations, post-dates the SJC decision; but it construes a different statute and the petition does not ask for a GVR).

## Other claims
- relist-increment 0.24: a grant would almost certainly come after at least one relist; add the chance of a CVSG (redistribution later), a relist ending in denial with a Thomas writing, or a reschedule.
- cvsg-increment 0.07: federal labeling scheme and FDA/FTC interest make it conceivable, but private tort suits without a split seldom draw one.
- summary-disposition-route 0.10 (given grant): mostly the Durnell-GVR possibility.
- dissent-from-denial 0.10 (given denial): Justice Thomas wrote the Altria dissent and regularly writes on preemption; the vehicle problems cut against even that. `order-writers` puts most of the mass on Thomas accordingly.

## Where to discount me
- I did not read the SJC opinion itself or the amicus briefs, and read only part of the petition.
- I did not independently verify Durnell's holding; I rely on both parties' consistent descriptions of it.
- No web or CourtListener retrieval was made; the corpus query I ran returned generic recent grants and did not inform the number.
