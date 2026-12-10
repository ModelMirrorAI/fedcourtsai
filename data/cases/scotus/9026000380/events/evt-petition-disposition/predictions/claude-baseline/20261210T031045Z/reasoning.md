# Reasoning: P(any grant) = 0.86

**Inputs read.** Snapshot `2026-12-10.json`; `context.json` (forward mode, band `federal`, distribution_count 1, cert_anchor 0.731, amicus line 0.836 on the `some` arm, n=61); `questions-presented.txt`; `petition.txt` (reasons for granting and vehicle section); `brief-in-opposition.txt` (summary, split section, hold request); `cert-reply.txt`; the header and dissent references of `decision-below.txt` (checked: it is the Fourth Circuit's published July 23, 2026 opinion in No. 25-1560, Harris and Benjamin in the majority, Wilkinson dissenting, matching the petition); `lower-court-docket.txt` (no en banc petition found). `same-question.json` lists no matches.

**Anchor.** The frozen band anchor is 73.1% (federal petitioner, pooled prior Terms); the statpack `federal` band reads granted 52.5% + GVR 20.8% over 221 resolved. The amicus-adjusted reference line is 83.6%; this docket has two cert-stage amicus briefs (Iowa and 21 other States; Senator Schmitt).

**Adjustments up.**
- A Solicitor General petition on a recurring jurisdictional question under the INA, with a divided published panel opinion and a Wilkinson dissent.
- A conflict that both sides of the litigation have described as real: the Third Circuit in *Khalil* held § 1252(b)(9) channels these claims to a petition for review; the Fourth Circuit here, and the Second Circuit in *Mahdawi*/*Öztürk*, held it does not. The reply quotes the *Khalil* cert petition (No. 26-530), filed by overlapping counsel, calling it a "direct conflict" and a "clear circuit split". I confirmed on the Court's docket page that *Khalil* is fully briefed and distributed for the same Jan. 8, 2027 conference, and that the government's response there supports a grant. With the government asking for review on both sides of the split, a grant of at least one of the two is very likely.
- The Court is already engaged with §§ 1252(b)(9) and (g) this Term in *DHS v. D.V.D.*, No. 26-426.

**Adjustments down.**
- The BIO's request to hold for *D.V.D.* is plausible. A hold defers the outcome to mid-2027 and resolves as GVR (a grant for scoring) or denial depending on *D.V.D.*; I put a hold at roughly 15-20% and its grant-family resolution at somewhat better than even.
- The Court could grant only *Khalil* and hold *Suri*; if the government then lost in *Khalil*, *Suri* would be denied. Against that, the government petition is the more natural lead vehicle and the petition itself flags mootness risk in both cases as a reason to take both.
- Vehicle wrinkles the BIO presses: no split on § 1252(g) alone, the Second Circuit sitting en banc in *Mahdawi* on Dec. 16, 2026, the interlocutory/bail posture, and the possibility that removal proceedings moot the detention claim.
- A straight denial I put near 7-8%.

Net: 0.86, a little above the amicus line and well above the band anchor.

**Other claims.** `relist-increment` 0.80: grants ordinarily follow at least one relist, and a hold also produces a later redistribution; the residual is a first-conference grant or denial. `cvsg-increment` 0.01: the United States is the petitioner. `summary-disposition-route` 0.13 conditional on grant: essentially the hold-then-GVR path. `dissent-from-denial` 0.25 conditional on denial: a denial of an SG petition on an acknowledged conflict in this subject area would plausibly draw a noted dissent, but most denials draw none. `order-writers` values are small and track that conditional.

**Discounts.** I did not read the full 86-page opinion below or the BIO's merits section closely; my read of the split's cleanness rests on the parties' characterisations and the petition's quotations. A web search surfaced a third-party forecast page about *Khalil* (see `flags.json`); I did not open it and did not use it.
