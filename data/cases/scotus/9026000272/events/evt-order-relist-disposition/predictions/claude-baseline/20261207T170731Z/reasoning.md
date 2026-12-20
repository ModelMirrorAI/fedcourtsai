# Why 0.91

**Inputs read.** The snapshot `2026-12-07.json`, `context.json`, the questions presented, the reply brief in full opening and the petition and brief in opposition by targeted search, the opening of `decision-below.txt` (it is the judgment the petition describes: D.C. Cir. No. 25-5087, decided June 1, 2026, Wilkins announcing the judgment, Rogers concurring in part, Walker dissenting), and `lower-court-docket.txt` (no rehearing petition found). `same-question.json` lists no similar petitions, so nothing rests on it.

**Anchor.** `context.json` freezes band `federal` under sal-v10 with `cert_anchor.rate` 0.731 (reached rate, ten prior Terms). The amicus line for the `some` arm (two cert-stage amicus briefs: West Virginia and 21 other States; the Flynn group) is 0.836 on 61 resolved petitions. The statpack relist cut, pooling buckets 1 and up (n = 2530 + 498 + 485 resolved), gives a grant family of roughly 21% for the whole paid segment; that is a cross-check of shape only, since it is dominated by private petitioners and is not conditioned on a federal petitioner.

**Adjustments up.**
- The Solicitor General is the petitioner and a court of appeals has held a nationwide military personnel policy likely unconstitutional. That is close to the strongest cert profile there is.
- The Court already stayed a universal injunction against the same policy in Shilling (2025), which implies a majority saw a fair prospect of review and reversal. The reply leans on this.
- The decision below rests on an animus finding under rational-basis review, by a fractured panel with a dissent, in tension with Trump v. Hawaii, Skrmetti and the 2026 B.P.J. decision as the government reads them.
- A relist after the first conference is this Court's routine step before a grant.

**Adjustments down.**
- Vehicle: the case is an appeal from a preliminary injunction, limited by the panel to current servicemembers, and the brief in opposition says a trial is set for January 2027 and a final judgment would moot the appeal. This is the one real path to a denial, or to a hold.
- The relist could also mean a Justice is writing respecting a denial. I think that is the minority reading for a federal-petitioner case of this kind.

I land at 0.91 for any grant (plenary, summary reversal or GVR), above both frozen reference rates because of the Shilling stay and the relist.

**Other claims.**
- `relist-increment` 0.32: a plain grant after December 11 ends distributions; a summary reversal or a separate writing would produce more.
- `cvsg-increment` 0.01: the government is the petitioner.
- `summary-disposition-route` 0.20 conditional on a grant: the petition does not appear to ask for summary reversal (no hit when I searched its text for it), and the importance of the question favors argument, but this Court has summarily corrected lower courts it thinks defied its interim orders.
- `dissent-from-denial` 0.75 conditional on denial: a denial after a relist of a government petition on this subject would likely draw a noted dissent.
- `order-writers`: highest for Sotomayor and Jackson (a dissent from a summary reversal), then Alito and Thomas (a dissent from denial); all small because the modal outcome is an unsigned grant with no writing.

**Where to discount me.** I did not read the brief in opposition or petition end to end, so my read of the vehicle dispute comes from the reply and from searching those texts. I did not check the live docket beyond the snapshot. I carry no knowledge of this petition's outcome. The corpus queries returned nothing I relied on.
